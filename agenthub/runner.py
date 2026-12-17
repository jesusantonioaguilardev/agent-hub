"""Run a task with an agent inside a COPY of a folder, then show what changed.

The original folder is never touched by `run`. `apply` copies the changed files back,
only when you ask for it.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

from .collectors import EVENTS_FILE, HUB_DIR

WORK = os.path.join(HUB_DIR, "work")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".next", "dist", "build"}


# ------------------------------------------------------------------ helpers
def _snapshot(folder):
    snap = {}
    for dirpath, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            p = os.path.join(dirpath, name)
            try:
                with open(p, "rb") as f:
                    snap[os.path.relpath(p, folder)] = hashlib.sha1(f.read()).hexdigest()
            except OSError:
                pass
    return snap


def _make_copy(origin):
    origin = os.path.abspath(origin)
    if not os.path.isdir(origin):
        sys.exit(f"No existe la carpeta / Folder not found: {origin}")
    name = f"{os.path.basename(origin) or 'raiz'}-{time.strftime('%H%M%S')}"
    work = os.path.join(WORK, name)
    shutil.copytree(origin, work, ignore=shutil.ignore_patterns(*SKIP_DIRS))
    with open(work + ".json", "w", encoding="utf-8") as f:
        json.dump({"origin": origin, "baseline": _snapshot(work)}, f)
    return work


def _report(work):
    with open(work + ".json", encoding="utf-8") as f:
        base = json.load(f)["baseline"]
    now = _snapshot(work)
    added = sorted(set(now) - set(base))
    deleted = sorted(set(base) - set(now))
    changed = sorted(p for p in now if p in base and now[p] != base[p])
    print("\n--- Resultado / Result ---")
    print(f"Copia de trabajo / Work copy: {work}")
    for label, items, sign in (("nuevos / new", added, "+"), ("modificados / modified", changed, "~"),
                               ("borrados / deleted", deleted, "-")):
        for p in items:
            print(f"  {sign} {p}")
    if not (added or changed or deleted):
        print("  (sin cambios en archivos / no file changes)")
    else:
        print(f"\nRevisa los cambios y, si sirven:  python hub.py apply \"{work}\"")


def _event(**kw):
    os.makedirs(HUB_DIR, exist_ok=True)
    with open(EVENTS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")


def _stream(cmd, cwd, stdin_text=None, env=None):
    exe = shutil.which(cmd[0])
    if not exe:
        sys.exit(f"'{cmd[0]}' no está instalado / is not installed. Run: python hub.py doctor")
    p = subprocess.Popen([exe] + cmd[1:], cwd=cwd, env=env, text=True, encoding="utf-8", errors="replace",
                         stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if stdin_text is not None:
        p.stdin.write(stdin_text)
        p.stdin.close()
    tail = []
    for line in p.stdout:
        tail.append(line.rstrip())
        print(line.rstrip(), flush=True)
    return p.wait(), tail


# -------------------------------------------------------------------- Codex
def run_codex(folder, task, unsafe=False, model=None):
    work = _make_copy(folder)
    cmd = ["codex", "exec", "--skip-git-repo-check"]
    if model:
        cmd += ["-m", model]
    if unsafe:
        # Codex has no working sandbox on some systems (e.g. Windows). This removes ALL its
        # protections, so it only ever runs inside the throwaway copy and only if you ask.
        cmd += ["--dangerously-bypass-approvals-and-sandbox"]
    else:
        cmd += ["-s", "workspace-write", "-c", "approval_policy=never"]
    cmd += ["-"]  # task comes through stdin: no quoting problems
    prompt = task + "\n\nWork only inside the current folder; do not touch anything outside it. Finish with a 3-line summary."
    code, tail = _stream(cmd, work, stdin_text=prompt)
    if code != 0 or any("blocked by policy" in l or "approval request failed" in l for l in tail):
        print("\n[!] Codex no pudo escribir. Si estás en Windows prueba con --unsafe (solo en la copia).\n"
              "    Codex could not write. On Windows try --unsafe (it only runs inside the copy).")
    _report(work)


# ----------------------------------------------------------------- OpenCode
def _opencode_env():
    env = dict(os.environ)
    exe = shutil.which("opencode")
    if not exe:
        sys.exit("'opencode' no está instalado / is not installed. Run: python hub.py doctor")
    r = subprocess.run([exe, "models"], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=60, env=env)
    out = (r.stdout or "") + (r.stderr or "")
    if "no session table" in out or r.returncode != 0:
        # Its normal database was written by a different OpenCode version. Use a separate one.
        env["XDG_DATA_HOME"] = os.path.join(HUB_DIR, "opencode-data")
        os.makedirs(env["XDG_DATA_HOME"], exist_ok=True)
        r = subprocess.run([exe, "models"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60, env=env)
        out = r.stdout or ""
    models = [l.strip() for l in out.splitlines() if "/" in l and " " not in l.strip()]
    return env, models


def run_opencode(folder, task, model=None):
    env, models = _opencode_env()
    model = model or os.environ.get("AGENT_HUB_OPENCODE_MODEL")
    if not model:
        free = [m for m in models if m.endswith("-free")]
        pick = [m for m in free if "deepseek" in m] or free
        if not pick:
            sys.exit("No encontré un modelo gratis; usa --model proveedor/modelo (opencode models)")
        model = pick[0]
    print(f"Modelo / Model: {model}")
    work = _make_copy(folder)
    os.makedirs(WORK, exist_ok=True)
    task_file = work + ".task.md"  # outside the copy; avoids shell-quoting problems
    with open(task_file, "w", encoding="utf-8") as f:
        f.write(task + "\n\nWork only inside the current folder. Finish with a 3-line summary.\n")
    # -f takes a list, so it must come last or it swallows the message
    env["PWD"] = work  # some tools trust $PWD over the real working directory
    _stream(["opencode", "run", "Do the task described in the attached file.",
             "--dir", work, "-m", model, "--title", " ".join(task.split())[:140], "-f", task_file],
            work, env=env)
    _report(work)


# ------------------------------------------------------------------- Ollama
def run_ollama(task, file=None, model=None):
    model = model or os.environ.get("AGENT_HUB_OLLAMA_MODEL") or "gemma3:4b"
    prompt = task
    if file:
        with open(file, encoding="utf-8") as f:
            prompt += "\n\n--- DATA ---\n" + f.read()
    rid = f"ollama-{int(time.time() * 1000)}"
    base = dict(agent="ollama", id=rid, title=task, cwd=os.getcwd(), model=model, started=time.time())
    _event(**base, updated=time.time(), status="working", fresh=0, output=0)
    body = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", body, {"Content-Type": "application/json"})
    try:
        resp = json.loads(urllib.request.urlopen(req, timeout=600).read())
    except Exception as e:
        _event(**base, updated=time.time(), status="idle", fresh=0, output=0)
        sys.exit(f"Ollama no respondió / did not answer: {e}")
    _event(**base, updated=time.time(), status="done", fresh=resp.get("prompt_eval_count", 0),
           output=resp.get("eval_count", 0))
    sys.stdout.buffer.write((resp.get("response", "") + "\n").encode("utf-8"))


# -------------------------------------------------------------------- apply
def apply_changes(work, assume_yes=False):
    work = os.path.abspath(work)
    with open(work + ".json", encoding="utf-8") as f:
        meta = json.load(f)
    origin, base = meta["origin"], meta["baseline"]
    now = _snapshot(work)
    todo = [p for p in now if base.get(p) != now[p]]
    gone = [p for p in base if p not in now]
    if not todo and not gone:
        print("Nada que aplicar / Nothing to apply.")
        return
    print(f"Se copiarán a / Will be copied to: {origin}")
    for p in todo:
        print(("  ~ " if p in base else "  + ") + p)
    for p in gone:
        print("  - (no se borra / not deleted) " + p)
    if not assume_yes and input("¿Aplicar? / Apply? [s/N] ").strip().lower() not in ("s", "si", "sí", "y", "yes"):
        print("Cancelado / Cancelled.")
        return
    for p in todo:
        dst = os.path.join(origin, p)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(work, p), dst)
    print("Listo / Done.")


# ------------------------------------------------------------------- doctor
def doctor():
    tools = [("claude", ["--version"]), ("codex", ["--version"]), ("opencode", ["--version"]),
             ("ollama", ["--version"]), ("dsh", ["--version"])]
    for name, args in tools:
        exe = shutil.which(name)
        if not exe:
            print(f"  ✗ {name:9} no instalado / not installed")
            continue
        try:
            v = subprocess.run([exe] + args, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=15).stdout.strip().splitlines()
            v = v[0] if v else ""
        except Exception:
            v = "?"
        print(f"  ✓ {name:9} {v}")
