# Agent Hub

**ES** · Un panel local para ver, en vivo, **cuántos tokens gasta cada agente de IA y en qué está trabajando** (Claude Code, Codex, OpenCode, Ollama…), más un comando para **repartirles tareas** sin que se pisen entre sí.

**EN** · A local dashboard that shows, live, **how many tokens each AI coding agent has spent and what it is working on** (Claude Code, Codex, OpenCode, Ollama…), plus one command to **hand tasks to them** without them stepping on each other.

- Sin dependencias: solo Python 3.8+ (librería estándar). / No dependencies: just Python 3.8+ (standard library).
- Todo corre en tu compu; el panel solo escucha en `127.0.0.1`. / Everything stays on your machine; the dashboard only listens on `127.0.0.1`.
- Se conecta solo: lee los archivos que cada herramienta ya guarda. No hay que configurar nada. / It connects by itself: it reads the files each tool already writes. Nothing to configure.

> Estado / Status: v0.1, probado solo en Windows 11 con Claude Code 2.1, Codex CLI 0.178, OpenCode 1.19 y Ollama 0.40. Mac/Linux deberían funcionar pero **no están probados**. / Tested only on Windows 11 with the versions above. Mac/Linux should work but are **untested**.

## Inicio rápido / Quick start

```bash
git clone https://github.com/jesusantonioaguilardev/agent-hub.git
cd agent-hub
python hub.py doctor     # qué agentes tienes instalados / which agents you have
python hub.py serve      # abre el panel en http://127.0.0.1:8787
```

## Qué muestra / What it shows

| Agente / Agent | De dónde lee / Where it reads from | Tokens |
|---|---|---|
| Claude Code | `~/.claude/projects/*/*.jsonl` | sí / yes |
| Codex CLI | `~/.codex/sessions/**/*.jsonl` | sí / yes |
| OpenCode | su base de datos SQLite (solo lectura) / its SQLite DB (read-only) | sí / yes |
| Ollama | `~/.agent-hub/events.jsonl`, escrito por `hub.py run ollama` / written by `hub.py run ollama` | sí / yes |
| Otros / Others | cualquier herramienta que añada líneas a `events.jsonl` / anything that appends to `events.jsonl` | sí / yes |

- **Entrada / Input** = tokens nuevos que se mandaron (incluye escribir en caché). **Salida / Output** = lo que respondió el modelo. **Caché / Cache** = tokens reutilizados, mucho más baratos. El total "gastado" es entrada + salida.
- "Trabajando / Working" = sesión con actividad en los últimos 90 s (o una tarea de Ollama en curso).
- Los números son los que reporta cada herramienta, no un cobro. El costo en dinero depende de tu plan. / Numbers are what each tool reports, not a bill.

## Repartir tareas / Handing out tasks

Cada tarea corre en una **copia** de tu carpeta. La original no se toca hasta que tú lo decides.
Each task runs in a **copy** of your folder. The original is untouched until you decide.

```bash
python hub.py run codex    ./mi-proyecto "Revisa los enlaces rotos"
python hub.py run opencode ./mi-proyecto "Agrega una sección de preguntas frecuentes"
python hub.py run ollama   "Dame 3 slogans para una cafetería"        # texto, sin editar archivos

python hub.py apply ~/.agent-hub/work/mi-proyecto-153012              # copia los cambios al original (pregunta antes)
```

Puedes lanzar varios a la vez en terminales distintas y verlos juntos en el panel. / Run several at once in different terminals and watch them together.

Variables opcionales / Optional variables: `AGENT_HUB_OPENCODE_MODEL`, `AGENT_HUB_OLLAMA_MODEL` (por defecto `gemma3:4b`), `AGENT_HUB_HOME` (por defecto `~/.agent-hub`), `AGENT_HUB_OPENCODE_DB`.

## Seguridad / Safety — léelo / please read

- **`--unsafe` en Codex** quita *todas* sus protecciones. Solo existe porque en Windows su sandbox no está disponible. Corre únicamente dentro de la copia, pero Codex **no está limitado a nivel de sistema** a esa carpeta: solo se le pide por instrucción. No lo uses con carpetas que tengan llaves o datos sensibles. / `--unsafe` removes all of Codex's protections; it is confined to the copy only by instruction, not by the OS.
- **Modelos gratis de OpenCode**: el proveedor puede guardar lo que les mandas. No les mandes llaves ni datos de clientes. / Free hosted models may retain what you send.
- **Los agentes se equivocan.** Revisa lo que cambiaron antes de `apply`. / Agents make mistakes. Review before `apply`.
- El panel muestra tus prompts. Por eso rechaza cualquier petición que no sea a `localhost`. Si lo expones a la red, quedan visibles. / The dashboard shows your prompts and rejects non-localhost requests. Don't expose it to a network.
- La carpeta de datos normal de OpenCode a veces la escribe una versión más nueva y rompe `opencode run`. Entonces Agent Hub usa una propia en `~/.agent-hub/opencode-data` y no toca la tuya. / If OpenCode's normal database is from a newer version, Agent Hub falls back to its own and never touches yours.

## Conectar otra herramienta / Add another tool

Añade una línea JSON a `~/.agent-hub/events.jsonl` (las líneas con el mismo `id` reemplazan a las anteriores):

```json
{"agent":"mi-agente","id":"tarea-1","title":"Lo que hace","model":"x","status":"working","fresh":120,"output":40,"started":1760000000,"updated":1760000005}
```

`status` puede ser `working`, `idle` o `done`. El panel lo recoge solo. / The dashboard picks it up automatically.

## Límites conocidos / Known limits

- DeepSeek Harness (`dsh`) aparece como instalado, pero aún no se lee su uso. / `dsh` is detected but its usage is not read yet.
- Solo lee sesiones recientes (selector de 1 h a 30 días). / Only recent sessions (1 h to 30 days).
- Los formatos de archivo de cada herramienta pueden cambiar entre versiones. Si algo deja de aparecer, abre un issue. / Tool file formats can change between versions.

## Licencia / License

MIT
