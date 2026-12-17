# MyGame (Roblox + Rojo)

Created with Agent Hub. The code lives on disk and Rojo syncs it into Roblox Studio.

## Open it in Studio
1. Install the toolchain once: [Rokit](https://github.com/rojo-rbx/rokit), then in this folder
   `rokit add rojo-rbx/rojo`, `rokit add JohnnyMorganz/stylua`, `rokit add Kampfkarren/selene`, `rokit add JohnnyMorganz/luau-lsp`
   (check each project's page for current install steps).
2. Install the **Rojo plugin** in Roblox Studio.
3. `rojo serve` in this folder, then in Studio: Plugins -> Rojo -> Connect.
4. For saving to work in Studio: publish the place once and enable *Game Settings -> Security -> Enable Studio Access to API Services*.
5. Tag any Part with `Coin` (Tag Editor) to make a pickup. Press Play.

## Working with AI agents
Read `AGENTS.md` (the rules every agent follows) and `CLAUDE.md` (coordinator notes). Tasks, design and decisions live in `docs/`.
Quality gates: `python tools/check.py .` (bundled Roblox checker, needs only Python), `stylua src`, `selene src`.

## Status
The template code has **not been run in Studio**. Test it before building on it.
