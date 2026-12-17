# Roblox workflow with several agents

How to build a Roblox game with Claude + Codex + OpenCode + Ollama working at the same time without breaking each other's work.

## The team
| Agent | Role | Best at | Never give it |
|---|---|---|---|
| **Claude** (coordinator) | Design, task breakdown, contracts, review, integration, Studio playtests | Judgment, spotting hallucinated APIs, whole-project view | Bulk repetitive writing (wasteful) |
| **Codex** | Systems engineer | Multi-file systems (data, combat, inventory, anti-exploit), refactors, security audits | Vague tasks, design decisions |
| **OpenCode** (free models) | Feature/content engineer | Data modules, UI controllers, second-opinion reviews, repetitive scripts | Security-critical code without review |
| **Ollama** (local, small) | Writer/intern | Names, dialogue, quest text, shop copy, plain data tables | Any code touching remotes, purchases or DataStore |

Small local models are weak: use them for text/data only.

## The loop
1. **Idea -> GDD.** Fill `docs/GDD.md` (core loop sentence, progression, economy, monetization). Keep a *vertical slice* in mind (`roblox/knowledge/09-game-design.md`).
2. **Contracts.** Before any parallel work, write module APIs, remote payloads and data fields in `docs/CONTRATOS.md` and `src/shared/Types.luau`.
3. **Task board.** Cut work into tasks in `docs/TAREAS.md`, **one task = one agent = its own files**. No two tasks edit the same file at the same time.
4. **Briefs.** Write each task with `roblox/tasks/TEMPLATE.md` (files allowed, interface, acceptance criteria, security notes, out of scope).
5. **Run in parallel.**
   ```bash
   python hub.py roblox new ./MiJuego --name MiJuego
   python hub.py team ./MiJuego tasks.json --profile roblox     # many agents at once
   python hub.py serve                                           # watch tokens/progress live
   ```
   Or one at a time: `python hub.py run codex ./MiJuego "<brief>" --profile roblox`.
   `--profile roblox` puts the expert brief (`AGENTS.md`) and the knowledge pack (`docs/roblox-knowledge/`) into the agent's *copy*, and gives Ollama an expert system prompt.
6. **Automatic checks (free).** `python hub.py roblox check <copy>`: deprecated APIs, unvalidated remotes, unprotected DataStore calls, secrets, `while true` without yield, server/client API misuse.
7. **Human-grade review.** Walk `docs/roblox-knowledge/08-review-checklist.md`. Verify any API an agent used that you don't recognize (docs or Studio MCP). Agents over-claim and invent methods.
8. **Integrate one at a time.** `python hub.py apply <copy>`. If the original changed since the copy was made you get a **conflict warning** and nothing is applied (use `--force` only after merging by hand).
9. **Playtest.** Rojo -> Studio, press Play (multiple players via *Test -> Clients and Servers*); or let Claude do it through the Studio MCP (`docs/MCP-STUDIO.md`). Fix, update `docs/TAREAS.md` and `docs/DECISIONES.md`, repeat.

## Why copies?
Each agent edits its own copy under `~/.agent-hub/work/`, so a bad run never damages your project, parallel agents never overwrite each other, and you decide what lands.

## Rules that keep the team sane
- Interfaces first, code second. Changing a contract is the coordinator's job.
- Small tasks (one module). Big ambiguous tasks produce big confident mistakes.
- Always review security-sensitive code (remotes, data, purchases) yourself, even from a good agent.
- Don't give agents secrets, real user data, or access outside their copy. `codex --unsafe` is only for copies and only because Windows lacks its sandbox.
- Free hosted models may retain prompts: don't send private game plans you need to keep secret, or any credentials.
- The human owner publishes the place. Agents never publish.

## Where each agent finds its instructions
- Claude Code reads `CLAUDE.md` (which imports `AGENTS.md`).
- Codex and OpenCode read `AGENTS.md` in the folder they run in (also repeated in the prompt by `--profile roblox`).
- Ollama gets `roblox/profile/ollama-system.md` as its system prompt.

## Known limits
- Template code and agent output are **not run in Studio** unless you (or Claude through MCP) run them.
- The checker is heuristic: it finds common mistakes, not all bugs.
- Rojo/Selene/StyLua aren't bundled; see the game's README to install them.
