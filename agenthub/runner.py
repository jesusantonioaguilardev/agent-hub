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
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROBLOX = os.path.join(ROOT, "roblox")
PROFILE_NOTE = ("\n\nFirst read AGENTS.md (your expert brief) and the files in docs/roblox-knowledge/ "
                "that match this task. Follow them.")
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


def _check_profile(profile):
    if profile not in (None, "roblox"):
        sys.exit(f"Perfil desconocido / Unknown profile: {profile} (disponible / available: roblox)")


def _ship_checker(dest):
    """Standalone copy of the Roblox checker so `python tools/check.py .` works inside any project."""
    tools = os.path.join(dest, "tools")
    os.makedirs(tools, exist_ok=True)
    shutil.copy2(os.path.join(ROOT, "agenthub", "roblox_lint.py"), os.path.join(tools, "check.py"))


def _inject_profile(work, profile):
    """Give the agent its expert brief inside the COPY (never in your original folder)."""
    if profile != "roblox":
        return
    agents = os.path.join(work, "AGENTS.md")
    if not os.path.exists(agents):
        shutil.copy2(os.path.join(ROBLOX, "profile", "AGENTS.md"), agents)
    kn = os.path.join(work, "docs", "roblox-knowledge")
    if not os.path.isdir(kn):
        shutil.copytree(os.path.join(ROBLOX, "knowledge"), kn)
    _ship_checker(work)


def _make_copy(origin, profile=None):
    origin = os.path.abspath(origin)
    if not os.path.isdir(origin):
        sys.exit(f"No existe la carpeta / Folder not found: {origin}")
    name = f"{os.path.basename(origin) or 'raiz'}-{time.strftime('%H%M%S')}-{os.getpid() % 1000}"
    work = os.path.join(WORK, name)
    shutil.copytree(origin, work, ignore=shutil.ignore_patterns(*SKIP_DIRS))
    _inject_profile(work, profile)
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
def run_codex(folder, task, unsafe=False, model=None, profile=None):
    _check_profile(profile)
    work = _make_copy(folder, profile)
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
    prompt = task + ("\n\nWork only inside the current folder; do not touch anything outside it. Finish with a 3-line summary."
                     + (PROFILE_NOTE if profile else ""))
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


def run_opencode(folder, task, model=None, profile=None):
    _check_profile(profile)
    env, models = _opencode_env()
    model = model or os.environ.get("AGENT_HUB_OPENCODE_MODEL")
    if not model:
        free = [m for m in models if m.endswith("-free")]
        pick = [m for m in free if "deepseek" in m] or free
        if not pick:
            sys.exit("No encontré un modelo gratis; usa --model proveedor/modelo (opencode models)")
        model = pick[0]
    print(f"Modelo / Model: {model}")
    work = _make_copy(folder, profile)
    os.makedirs(WORK, exist_ok=True)
    task_file = work + ".task.md"  # outside the copy; avoids shell-quoting problems
    with open(task_file, "w", encoding="utf-8") as f:
        f.write(task + "\n\nWork only inside the current folder. Finish with a 3-line summary."
                + (PROFILE_NOTE if profile else "") + "\n")
    # -f takes a list, so it must come last or it swallows the message
    env["PWD"] = work  # some tools trust $PWD over the real working directory
    _stream(["opencode", "run", "Do the task described in the attached file.",
             "--dir", work, "-m", model, "--title", " ".join(task.split())[:140], "-f", task_file],
            work, env=env)
    _report(work)


# ------------------------------------------------------------------- Ollama
def run_ollama(task, file=None, model=None, profile=None):
    _check_profile(profile)
    model = model or os.environ.get("AGENT_HUB_OLLAMA_MODEL") or "gemma3:4b"
    prompt = task
    if file:
        with open(file, encoding="utf-8") as f:
            prompt += "\n\n--- DATA ---\n" + f.read()
    rid = f"ollama-{int(time.time() * 1000)}"
    base = dict(agent="ollama", id=rid, title=task, cwd=os.getcwd(), model=model, started=time.time())
    _event(**base, updated=time.time(), status="working", fresh=0, output=0)
    payload = {"model": model, "prompt": prompt, "stream": False}
    if profile == "roblox":
        with open(os.path.join(ROBLOX, "profile", "ollama-system.md"), encoding="utf-8") as f:
            payload["system"] = f.read()
    body = json.dumps(payload).encode()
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
def apply_changes(work, assume_yes=False, force=False):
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
    # Conflict: the ORIGINAL file changed since the copy was made (another agent or you edited it).
    conflicts = []
    for p in todo:
        dst = os.path.join(origin, p)
        if os.path.exists(dst):
            try:
                with open(dst, "rb") as fh:
                    cur = hashlib.sha1(fh.read()).hexdigest()
            except OSError:
                cur = None
            if cur != base.get(p) and cur != now[p]:  # origin changed meanwhile (equal to ours = already applied)
                conflicts.append(p)
    print(f"Se copiarán a / Will be copied to: {origin}")
    for p in todo:
        mark = "!" if p in conflicts else ("~" if p in base else "+")
        print(f"  {mark} {p}" + ("   <- CONFLICTO: el original cambió / original changed" if p in conflicts else ""))
    for p in gone:
        print("  - (no se borra / not deleted) " + p)
    if conflicts and not force:
        print("\nNo se aplicó nada por los conflictos. Revisa a mano o repite con --force para sobrescribir.\n"
              "Nothing applied because of conflicts. Merge by hand or re-run with --force to overwrite.")
        return
    if not assume_yes and input("¿Aplicar? / Apply? [s/N] ").strip().lower() not in ("s", "si", "sí", "y", "yes"):
        print("Cancelado / Cancelled.")
        return
    for p in todo:
        dst = os.path.join(origin, p)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(work, p), dst)
    print("Listo / Done.")


# ------------------------------------------------------------ roblox: new game
def roblox_new(dest, name=None):
    dest = os.path.abspath(dest)
    if os.path.exists(dest) and os.listdir(dest):
        sys.exit(f"La carpeta ya existe y no está vacía / Folder exists and is not empty: {dest}")
    name = name or os.path.basename(dest) or "MyGame"
    safe = "".join(ch for ch in name if ch.isalnum() or ch in "-_ ") or "MyGame"
    shutil.copytree(os.path.join(ROBLOX, "templates", "game"), dest, dirs_exist_ok=True)
    shutil.copy2(os.path.join(ROBLOX, "profile", "AGENTS.md"), os.path.join(dest, "AGENTS.md"))
    shutil.copytree(os.path.join(ROBLOX, "knowledge"), os.path.join(dest, "docs", "roblox-knowledge"), dirs_exist_ok=True)
    shutil.copytree(os.path.join(ROBLOX, "tasks"), os.path.join(dest, "tasks"), dirs_exist_ok=True)
    _ship_checker(dest)
    for rel, old, new in (("default.project.json", '"MyGame"', json.dumps(safe)),
                          (os.path.join("src", "shared", "Config.luau"), 'GAME_NAME = "MyGame"', f'GAME_NAME = {json.dumps(safe)}'),
                          ("README.md", "# MyGame", f"# {safe}")):
        p = os.path.join(dest, rel)
        with open(p, encoding="utf-8") as f:
            text = f.read()
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text.replace(old, new, 1))
    print(f"Juego creado / Game created: {dest}")
    print("Siguiente / Next:")
    print(f"  1. Llena docs/GDD.md (o pídele a Claude que lo haga)")
    print(f"  2. python hub.py roblox check \"{dest}\"")
    print(f"  3. Abre README.md para conectar Rojo y Studio / see README.md to connect Rojo and Studio")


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
    print("\nRoblox (opcional / optional):")
    for name in ("rojo", "rokit", "stylua", "selene", "luau-lsp"):
        print(f"  {'✓' if shutil.which(name) else '✗'} {name}")
    local = os.environ.get("LOCALAPPDATA")
    mcp = os.path.join(local, "Roblox", "mcp.bat") if local else "/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"
    print(f"  {'✓' if os.path.exists(mcp) else '✗'} Studio MCP ({mcp})")
