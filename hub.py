#!/usr/bin/env python3
"""Agent Hub: one dashboard + one command to run several AI coding agents side by side."""
import argparse
import sys

from agenthub import runner, server

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(prog="hub.py", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve", help="open the dashboard / abrir el panel")
    s.add_argument("--port", type=int, default=8787)
    s.add_argument("--no-open", action="store_true")

    sub.add_parser("doctor", help="which agents are installed / qué agentes hay instalados")

    r = sub.add_parser("run", help="send a task to an agent / mandar una tarea")
    rs = r.add_subparsers(dest="agent", required=True)
    c = rs.add_parser("codex")
    c.add_argument("folder"); c.add_argument("task")
    c.add_argument("--model"); c.add_argument("--unsafe", action="store_true",
                                              help="remove Codex's own sandbox (copy only)")
    o = rs.add_parser("opencode")
    o.add_argument("folder"); o.add_argument("task"); o.add_argument("--model")
    l = rs.add_parser("ollama")
    l.add_argument("task"); l.add_argument("--file"); l.add_argument("--model")

    a = sub.add_parser("apply", help="copy a work copy's changes back / aplicar cambios a la carpeta original")
    a.add_argument("workdir"); a.add_argument("-y", "--yes", action="store_true")

    args = ap.parse_args()
    if args.cmd == "serve":
        server.serve(args.port, not args.no_open)
    elif args.cmd == "doctor":
        runner.doctor()
    elif args.cmd == "apply":
        runner.apply_changes(args.workdir, args.yes)
    elif args.agent == "codex":
        runner.run_codex(args.folder, args.task, args.unsafe, args.model)
    elif args.agent == "opencode":
        runner.run_opencode(args.folder, args.task, args.model)
    else:
        runner.run_ollama(args.task, args.file, args.model)


if __name__ == "__main__":
    main()
