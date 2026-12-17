# AGENTS.md

You are working on **Agent Hub** (a Python tool, standard library only). Read `CLAUDE.md` first: it explains the repo, the layout, the rules and the known pitfalls. Summary:

- Code and technical comments in English; human-facing messages bilingual (Spanish first).
- Do not add dependencies. Python 3.8+. Must work on Windows, macOS and Linux (use `os.path`, no shell-only tricks).
- Never write personal data, paths of a specific machine, keys or business details into this repo (it is public).
- Run before you finish: `python hub.py doctor`, `python hub.py roblox new <tmp> && python hub.py roblox check <tmp>` (must be 0 errors).
- The files under `roblox/templates/game/` are **Luau for Roblox**: follow `roblox/profile/AGENTS.md` and `roblox/knowledge/` when editing them.
