"""Run several agents at the same time from a task file, each in its own copy.

tasks.json = list of {"agent": "codex|opencode|ollama", "task": "...", "name": "optional",
                      "model": "optional", "unsafe": true (codex only, optional)}
Nothing is applied automatically: you get one work copy per task, a check report, and the
order/commands to apply them.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time

from . import roblox_lint
from .collectors import HUB_DIR

HUB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hub.py")
WORK_RE = re.compile(r"Work copy: (.+)$", re.M)


def _run_one(idx, spec, folder, profile, logdir, results):
    agent = spec["agent"]
    name = spec.get("name") or f"{idx}-{agent}"
    cmd = [sys.executable, HUB, "run", agent]
    if agent == "ollama":
        cmd += [spec["task"]]
    else:
        cmd += [folder, spec["task"]]
    if spec.get("model"):
        cmd += ["--model", spec["model"]]
    if agent == "codex" and spec.get("unsafe"):
        cmd += ["--unsafe"]
    if profile:
        cmd += ["--profile", profile]
    log = os.path.join(logdir, f"{name}.log")
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as fh:
        p = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    text = open(log, encoding="utf-8", errors="replace").read()
    m = WORK_RE.search(text)
    results[idx] = dict(name=name, agent=agent, code=p.returncode, secs=round(time.time() - t0),
                        log=log, work=m.group(1).strip() if m else None, text=text)
    print(f"  ✓ {name} ({agent}) terminó en {results[idx]['secs']} s / finished", flush=True)


def _changed_files(work):
    try:
        meta = json.load(open(work + ".json", encoding="utf-8"))
    except OSError:
        return []
    base = meta["baseline"]
    files = []
    for dirpath, dirs, fs in os.walk(work):
        for f in fs:
            rel = os.path.relpath(os.path.join(dirpath, f), work)
            files.append(rel)
    import hashlib
    out = []
    for rel in files:
        try:
            h = hashlib.sha1(open(os.path.join(work, rel), "rb").read()).hexdigest()
        except OSError:
            continue
        if base.get(rel) != h:
            out.append(rel)
    return sorted(out)


def run_team(folder, tasks_file, profile=None, max_parallel=4):
    with open(tasks_file, encoding="utf-8") as f:
        specs = json.load(f)
    if not isinstance(specs, list) or not specs:
        sys.exit("tasks.json debe ser una lista de tareas / must be a non-empty list")
    for s in specs:
        if s.get("agent") not in ("codex", "opencode", "ollama") or not s.get("task"):
            sys.exit(f"Tarea inválida / invalid task (needs agent and task): {s}")
    logdir = os.path.join(HUB_DIR, "team-" + time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(logdir, exist_ok=True)
    print(f"Equipo / Team: {len(specs)} tareas, logs en / logs in {logdir}")
    results, threads, sem = {}, [], threading.Semaphore(max_parallel)

    def worker(i, spec):
        with sem:
            print(f"  → {spec.get('name') or i}-{spec['agent']} empezó / started", flush=True)
            _run_one(i, spec, folder, profile, logdir, results)

    for i, spec in enumerate(specs, 1):
        t = threading.Thread(target=worker, args=(i, spec), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    print("\n=== Resumen / Summary ===")
    touched = {}
    for i in sorted(results):
        r = results[i]
        status = "OK" if r["code"] == 0 else f"ERROR({r['code']})"
        print(f"\n[{r['name']}] {r['agent']} · {status} · {r['secs']} s · log: {r['log']}")
        if r["work"]:
            files = _changed_files(r["work"])
            for f in files:
                touched.setdefault(f, []).append(r["name"])
            print(f"  copia / copy: {r['work']}")
            print(f"  archivos / files: {', '.join(files) if files else '(ninguno / none)'}")
            if profile == "roblox" and files:
                findings = [f for f in roblox_lint.check_folder(r["work"])
                            if f["severity"] != "info" and f["file"] in {x.replace('\\', '/') for x in files}]
                print(f"  revisor Roblox / lint: {len(findings)} hallazgo(s) en sus archivos")
                for f in findings[:8]:
                    print(f"    {f['severity']:5} {f['file']}:{f['line']} [{f['rule']}] {f['message']}")
        else:
            last = [l for l in r["text"].strip().splitlines() if l.strip()][-3:]
            print("  (sin copia; salida de texto) " + " | ".join(l.strip()[:120] for l in last))
    clashes = {f: who for f, who in touched.items() if len(who) > 1}
    if clashes:
        print("\n⚠ Archivos tocados por más de una tarea (habrá conflicto al aplicar) / files touched by several tasks:")
        for f, who in clashes.items():
            print(f"  {f}: {', '.join(who)}")
    print("\nRevisa cada copia y aplica de una en una / Review each copy and apply one at a time:")
    for i in sorted(results):
        if results[i]["work"]:
            print(f'  python hub.py apply "{results[i]["work"]}"')
