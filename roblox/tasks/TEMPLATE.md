# Task brief template

Copy this, fill every section, and pass it as the task text (`python hub.py run codex <folder> "$(cat brief.md)"` or a `task` entry in `tasks.json`). A good brief is specific enough that the agent never has to guess.

```
TASK: <one sentence: what exists when this is done>

CONTEXT (read first, nothing else):
- AGENTS.md, docs/CONTRATOS.md, <files the agent must read>

YOU MAY CREATE/EDIT ONLY:
- <path/one.luau>
- <path/two.luau>
(everything else is read-only; if you need another change, say so in your report)

INTERFACE (implement exactly this):
- <Module>.<function>(<args>): <return>
- Remote "<Name>": payload <shape>, server validates <rules>, rate limit <n>/s
- Data fields: <fields in PlayerData>

ACCEPTANCE CRITERIA:
- [ ] <observable behavior 1>
- [ ] <observable behavior 2>
- [ ] Passes `python tools/check.py .`

SECURITY NOTES:
- <what must be validated / what the client must never decide>

OUT OF SCOPE:
- <what not to build>

REPORT (end of your answer): files changed, how to test in Studio (steps), assumptions, unverified items, risks.
```

## Sizing rules
- One module (or one module + its data table) per task. If it needs more than ~300 lines or touches the same file as another task, split it or serialize it.
- Put cross-module APIs in `docs/CONTRATOS.md` first; never let two agents invent the same interface.
- Review-only tasks (audit, "find exploits in X") should say "do NOT modify code; write findings to `REPORTE.md`".
