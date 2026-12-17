"""Collectors: read what each AI agent tool already writes to disk (read-only).

Every collector returns a list of session dicts:
  agent, id, title, cwd, model, status (working|idle|done),
  fresh (input tokens not served from cache), cached, output, reasoning,
  started, updated (epoch seconds)
Nothing here modifies or deletes anything.
"""
import glob
import json
import os
import sqlite3
import time
import urllib.request

HOME = os.path.expanduser("~")
HUB_DIR = os.environ.get("AGENT_HUB_HOME", os.path.join(HOME, ".agent-hub"))
EVENTS_FILE = os.path.join(HUB_DIR, "events.jsonl")
WORKING_SECS = 90  # a session touched in the last N seconds counts as "working"

_cache = {}  # (path, mtime, size) -> parsed result, so big logs are parsed once


def _text_of(content):
    """Plain text from a message 'content' (string or list of blocks)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        for b in content:
            if isinstance(b, dict) and isinstance(b.get("text"), str):
                return b["text"]
    return ""


def _is_real_prompt(text):
    t = text.strip()
    return bool(t) and not t.startswith("<") and not t.startswith("Caveat:")


def _clip(text, n=140):
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _iso_to_epoch(s):
    try:
        from datetime import datetime
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0


def _status(mtime, now, done=False):
    if done:
        return "done"
    return "working" if now - mtime < WORKING_SECS else "idle"


# ---------------------------------------------------------------- Claude Code
def collect_claude(since, now):
    out = []
    root = os.path.join(HOME, ".claude", "projects")
    for path in glob.glob(os.path.join(root, "*", "*.jsonl")):
        try:
            st = os.stat(path)
        except OSError:
            continue
        if st.st_mtime < since:
            continue
        key = (path, st.st_mtime, st.st_size)
        if key not in _cache:
            _cache[key] = _parse_claude(path)
        s = _cache[key]
        if not s:
            continue
        s = dict(s, status=_status(st.st_mtime, now), updated=st.st_mtime)
        out.append(s)
    return out


def _parse_claude(path):
    usage_by_msg, title, cwd, model, started = {}, "", "", "", 0
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not started and d.get("timestamp"):
                    started = _iso_to_epoch(d["timestamp"])
                if not cwd and d.get("cwd"):
                    cwd = d["cwd"]
                m = d.get("message") or {}
                if d.get("type") == "user" and not title:
                    t = _text_of(m.get("content"))
                    if _is_real_prompt(t):
                        title = _clip(t)
                elif d.get("type") == "assistant" and isinstance(m.get("usage"), dict):
                    usage_by_msg[m.get("id") or d.get("uuid")] = m["usage"]
                    model = m.get("model") or model
    except OSError:
        return None
    if not usage_by_msg:
        return None
    fresh = cached = output = 0
    for u in usage_by_msg.values():
        fresh += (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
        cached += u.get("cache_read_input_tokens") or 0
        output += u.get("output_tokens") or 0
    return dict(agent="claude", id=os.path.basename(path)[:-6], title=title or "(sin título)",
                cwd=cwd, model=model, fresh=fresh, cached=cached, output=output,
                reasoning=0, started=started)


# ---------------------------------------------------------------------- Codex
def collect_codex(since, now):
    out = []
    root = os.path.join(os.environ.get("CODEX_HOME", os.path.join(HOME, ".codex")), "sessions")
    for path in glob.glob(os.path.join(root, "*", "*", "*", "*.jsonl")):
        try:
            st = os.stat(path)
        except OSError:
            continue
        if st.st_mtime < since:
            continue
        key = (path, st.st_mtime, st.st_size)
        if key not in _cache:
            _cache[key] = _parse_codex(path)
        s = _cache[key]
        if not s:
            continue
        out.append(dict({k: v for k, v in s.items() if k != "_done"},
                        status=_status(st.st_mtime, now, s.get("_done", False)),
                        updated=st.st_mtime))
    return out


def _parse_codex(path):
    total, title, cwd, model, started, sid, done = None, "", "", "", 0, "", False
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                p = d.get("payload") or {}
                t = d.get("type")
                if t == "session_meta":
                    cwd, sid = p.get("cwd", ""), p.get("id", "")
                    started = _iso_to_epoch(p.get("timestamp", ""))
                elif t == "turn_context" and p.get("model"):
                    model = p["model"]
                elif t == "response_item" and p.get("type") == "message" and p.get("role") == "user" and not title:
                    txt = _text_of(p.get("content"))
                    if _is_real_prompt(txt):
                        title = _clip(txt)
                elif t == "event_msg":
                    pt = p.get("type")
                    if pt == "token_count" and p.get("info"):
                        total = p["info"].get("total_token_usage") or total
                    elif pt == "task_started":
                        done = False
                    elif pt == "task_complete":
                        done = True
    except OSError:
        return None
    if not total:
        return None
    inp, cached = total.get("input_tokens", 0), total.get("cached_input_tokens", 0)
    return dict(agent="codex", id=sid or os.path.basename(path), title=title or "(sin título)",
                cwd=cwd, model=model, fresh=max(inp - cached, 0), cached=cached,
                output=total.get("output_tokens", 0), reasoning=total.get("reasoning_output_tokens", 0),
                started=started, _done=done)


# ------------------------------------------------------------------- OpenCode
def _opencode_dbs():
    cands = []
    for p in os.environ.get("AGENT_HUB_OPENCODE_DB", "").split(os.pathsep):
        if p:
            cands.append(p)
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        cands.append(os.path.join(xdg, "opencode", "opencode.db"))
    cands.append(os.path.join(HOME, ".local", "share", "opencode", "opencode.db"))
    cands.append(os.path.join(HUB_DIR, "opencode-data", "opencode", "opencode.db"))
    seen, res = set(), []
    for c in cands:
        r = os.path.realpath(c)
        if r not in seen and os.path.exists(r):
            seen.add(r)
            res.append(r)
    return res


def collect_opencode(since, now):
    out = []
    for db in _opencode_dbs():
        try:
            con = sqlite3.connect("file:" + db.replace("\\", "/") + "?mode=ro", uri=True, timeout=2)
            rows = con.execute(
                "select id,title,directory,model,tokens_input,tokens_output,tokens_reasoning,"
                "tokens_cache_read,time_created,time_updated from session "
                "where parent_id is null").fetchall()
            con.close()
        except sqlite3.Error:
            continue  # database from a different OpenCode version: skip quietly
        for (sid, title, dirn, model, tin, tout, treas, tcache, tc, tu) in rows:
            tu = (tu or 0) / (1000 if (tu or 0) > 1e11 else 1)
            tc = (tc or 0) / (1000 if (tc or 0) > 1e11 else 1)
            if tu < since:
                continue
            if isinstance(model, str) and model.startswith("{"):
                try:
                    m = json.loads(model)
                    model = m.get("modelID") or m.get("id") or model
                except ValueError:
                    pass
            out.append(dict(agent="opencode", id=sid, title=_clip(title or "(sin título)"), cwd=dirn or "",
                            model=str(model or ""), fresh=tin or 0, cached=tcache or 0, output=tout or 0,
                            reasoning=treas or 0, started=tc, updated=tu, status=_status(tu, now)))
    return out


# ---------------------------------------------------- Generic events (Ollama…)
def collect_events(since, now):
    """Tools with no log of their own (Ollama, dsh, anything) append JSON lines to
    ~/.agent-hub/events.jsonl. Later lines with the same id replace earlier ones."""
    latest = {}
    try:
        with open(EVENTS_FILE, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("id"):
                    latest[d["id"]] = d
    except OSError:
        return []
    out = []
    for d in latest.values():
        upd = d.get("updated") or d.get("started") or 0
        if upd < since:
            continue
        st = d.get("status", "done")
        if st == "working" and now - upd > 600:  # crashed run: don't show as working forever
            st = "idle"
        out.append(dict(agent=d.get("agent", "otro"), id=d["id"], title=_clip(d.get("title", "")),
                        cwd=d.get("cwd", ""), model=d.get("model", ""), fresh=d.get("fresh", 0),
                        cached=d.get("cached", 0), output=d.get("output", 0), reasoning=0,
                        started=d.get("started", upd), updated=upd, status=st))
    return out


def ollama_loaded():
    """Models currently loaded in memory by Ollama (empty list if it is not running)."""
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=0.8) as r:
            return [m.get("name", "") for m in json.loads(r.read()).get("models", [])]
    except Exception:
        return None


def collect_all(hours=24):
    now = time.time()
    since = now - hours * 3600
    sessions = []
    for fn in (collect_claude, collect_codex, collect_opencode, collect_events):
        try:
            sessions.extend(fn(since, now))
        except Exception:  # one broken source must never take the dashboard down
            continue
    sessions.sort(key=lambda s: s["updated"], reverse=True)
    return sessions
