# Connect the agents to Roblox Studio (MCP)

Roblox Studio has a **built-in MCP server**. Once an AI client connects, it can read and write scripts in your open place, run Luau, start a playtest, read the output, take screenshots, simulate keyboard/mouse/character movement, search and insert assets, and open/save places. This is what lets an agent *verify* its own work instead of guessing.

Source of truth: https://create.roblox.com/docs/studio/mcp (Roblox updates it; check it if something here differs).

## Enable it in Studio
1. Install the latest Roblox Studio.
2. In Studio open **Assistant** -> **... -> Manage MCP Servers** -> turn on **Enable Studio as MCP server**.
3. The settings panel shows *quick connect* for supported clients (the docs list Claude Code, Codex CLI, Claude Desktop, Cursor, Gemini CLI, VS Code and others) plus manual instructions. A green indicator shows how many clients are connected.

## Manual configuration (from the Roblox docs)
**Windows** (the file `%LOCALAPPDATA%\Roblox\mcp.bat` is installed with Studio):
```json
{
  "mcpServers": {
    "Roblox_Studio": {
      "command": "cmd.exe",
      "args": ["/c", "%LOCALAPPDATA%\\Roblox\\mcp.bat"]
    }
  }
}
```
**macOS:**
```json
{
  "mcpServers": {
    "Roblox_Studio": {
      "command": "/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"
    }
  }
}
```
For command-line clients the same command is `cmd.exe /c %LOCALAPPDATA%\Roblox\mcp.bat` (Windows) or the `StudioMCP` path (macOS). Add it with your client's own "add MCP server" command or config file.

## What the tools cover (names as of the Roblox docs)
- **Scripts:** `script_read`, `multi_edit`, `script_search`, `script_grep`
- **Data model:** `search_game_tree`, `inspect_instance`, `subagent` (explore / playtest)
- **Run code:** `execute_luau` (Edit, Client or Server data model)
- **Playtest:** `start_stop_play`, `get_studio_state`, `get_console_output`, `screen_capture`, `character_navigation`, `user_keyboard_input`, `user_mouse_input`
- **Assets:** `search_asset`, `insert_asset`, `generate_mesh`, `generate_material`, `generate_animation`, `generate_procedural_model`, `generate_avatar`, `upload_image`
- **Docs:** `http_get` (allowed Roblox docs URLs), `skill`
- **Places:** `list_place`, `open_place`, `save_place` (never publishes), `close_place`, `list_roblox_studios`

## Safety (read this)
- The docs warn that **an MCP client can read and modify your open places**. Connect only clients you trust and that you run yourself.
- `save_place` never publishes; publishing stays a human action.
- Work in a copy/branch of the place (or Team Create history) so you can roll back.
- Changes made inside Studio through MCP are **not** in your Rojo files. Keep the Rojo project as the source of truth: have agents write code to files, and use MCP to *test*.

## Recommended use in this team
| Who | Uses Studio MCP for |
|---|---|
| Claude (coordinator) | Playtesting and verifying agent work, reading console output, screenshots for UI review, checking API names with `http_get`/`skill` |
| Codex | Optional: connect it to run `execute_luau` checks while building systems |
| OpenCode / Ollama | Not connected (cheaper models; no direct place access) |

Only one Studio instance can hold a given place; every tool call takes a `studio_id` (use `list_roblox_studios`).
