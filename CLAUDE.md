# CLAUDE.md — Agent Hub (read this first)

Este archivo es para **otro Claude** (o cualquier agente) que entre a este repo sin contexto. Aquí está qué es, cómo está armado, qué hacer y qué NO hacer. / This file is for another Claude with no context.

## Qué es
Agent Hub une varias herramientas de IA para programar (**Claude Code, Codex CLI, OpenCode, Ollama**) para que trabajen **a la vez** y se vea **cuántos tokens gasta cada una y en qué trabaja**. Esta versión está **enfocada en desarrollar juegos de Roblox** (Luau + Rojo), pero el núcleo sirve para cualquier proyecto.

El humano le dice a Claude (el coordinador) qué quiere. Claude diseña, reparte tareas, revisa y integra. Los demás agentes hacen el trabajo pesado o barato.

## Mapa del repo
```
hub.py                      CLI: serve | doctor | run | team | apply | roblox new/check
agenthub/collectors.py      lee tokens y sesiones de cada herramienta (solo lectura)
agenthub/server.py          servidor local del panel (127.0.0.1:8787) + dashboard.html
agenthub/runner.py          corre una tarea en una COPIA de la carpeta; apply; roblox new
agenthub/team.py            varias tareas a la vez desde tasks.json
agenthub/roblox_lint.py     revisor heurístico de Luau/Roblox (0 tokens)
roblox/profile/             AGENTS.md (cerebro experto) + ollama-system.md
roblox/knowledge/           01..09: arquitectura, seguridad de remotes, datos, rendimiento, UI, estilo, reglas Roblox, checklist de revisión, diseño de juegos
roblox/templates/game/      proyecto Rojo listo (DataService, RemoteGuard, ShopService, HUD...)
roblox/tasks/               TEMPLATE.md (formato de tarea) + ejemplo-tasks.json
docs/ROBLOX-FLUJO.md        el flujo completo de equipo
docs/MCP-STUDIO.md          conectar Roblox Studio por MCP
```

## Qué hacer cuando el humano quiere un juego
1. `python hub.py doctor` — qué agentes hay.
2. `python hub.py roblox new <carpeta> --name <Nombre>` — crea el proyecto (trae AGENTS.md, CLAUDE.md, docs/, knowledge, tasks/).
3. Llena `docs/GDD.md` con el humano (frase del loop central, progresión, economía, monetización). Pregunta lo que falte; no inventes el juego por él.
4. Escribe contratos en `docs/CONTRATOS.md` y `src/shared/Types.luau` **antes** de repartir.
5. Parte el trabajo en tareas chicas, **una tarea = un agente = sus propios archivos** (`docs/TAREAS.md`, formato en `roblox/tasks/TEMPLATE.md`).
6. Reparte: `python hub.py team <carpeta> tasks.json --profile roblox` (o `run codex|opencode|ollama ... --profile roblox`). Enséñale al humano el panel: `python hub.py serve`.
7. **Revisa antes de aplicar**: `python hub.py roblox check <copia>` + `roblox/knowledge/08-review-checklist.md` + lee el diff. Verifica toda API que no conozcas.
8. `python hub.py apply <copia>` de una en una. Si avisa conflicto, no uses `--force` sin mezclar a mano.
9. Prueba en Studio (Rojo) o por MCP si está conectado (`docs/MCP-STUDIO.md`). Actualiza `docs/TAREAS.md` y `docs/DECISIONES.md`.

## Quién hace qué
- **Tú (Claude):** diseño, contratos, desglose, revisión, integración, playtest por MCP.
- **Codex:** sistemas de varios archivos, auditorías de seguridad, refactors.
- **OpenCode (modelos gratis):** datos, UI, contenido, segunda opinión.
- **Ollama (modelos chicos locales):** nombres, diálogos, textos, tablas de datos. Nunca código de remotes/compras/DataStore.

## Reglas que no se rompen
- **Copias siempre.** Los agentes nunca editan la carpeta original. El humano (o tú) decide con `apply`.
- **El servidor manda en Roblox.** Todo remote se valida y se limita en el servidor; nada de precios/daño/resultados desde el cliente. Detalle en `roblox/knowledge/02-remotes-security.md`.
- **No inventes APIs de Roblox.** Verifica en https://create.roblox.com/docs o con el MCP de Studio. Un `-- VERIFY:` sin resolver no se aprueba.
- **No afirmes que algo funciona si no se corrió.** El código de la plantilla y de los agentes NO se ha probado en Studio salvo que tú lo hagas por MCP.
- **Secretos y datos privados:** nunca a los agentes. No incluyas datos personales ni de negocio en este repo (es público).
- **Publicar el juego lo hace el humano**, no los agentes.
- **Codex `--unsafe`** quita todas sus protecciones; solo en copias, solo porque en Windows no tiene sandbox. Los modelos gratis de OpenCode pueden guardar lo que reciben.

## Cosas raras ya descubiertas (no las redescubras)
- Codex se equivoca con acentos en Windows (leyó mal la codificación y reportó "errores" falsos). **Verifica sus hallazgos** contra el archivo real.
- OpenCode: su base de datos normal puede venir de una versión más nueva y romper `opencode run` ("has no session table"). El runner usa `~/.agent-hub/opencode-data` en ese caso. Además hay que pasarle `--dir` y `PWD`, y `stdin` cerrado, o se queda esperando / escribe en la carpeta equivocada. El mensaje va antes de `-f` (que traga argumentos).
- `ollama run` por tubería se atora y daña acentos: se usa su API local.
- El panel lee: `~/.claude/projects`, `~/.codex/sessions`, la base SQLite de OpenCode (variable `AGENT_HUB_OPENCODE_DB` si está en otra ruta) y `~/.agent-hub/events.jsonl`.
- DeepSeek Harness (`dsh`) se detecta pero su uso aún no se lee.

## Probar que nada se rompió
```bash
python hub.py doctor
python hub.py roblox new /tmp/x --name X && python hub.py roblox check /tmp/x   # debe dar 0 errores
python hub.py serve --no-open                                                    # abre http://127.0.0.1:8787
```
Solo usa la biblioteca estándar de Python (3.8+). No agregues dependencias sin motivo.

## Estilo
Código y comentarios técnicos en inglés; textos para el humano en español (con inglés corto cuando ayuda). Sin tecnicismos al explicarle al fundador. Commits en español.
