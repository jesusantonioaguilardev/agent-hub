# 01 · Architecture

## Client / server split
| Concern | Where it lives | Why |
|---|---|---|
| Currency, inventory, XP, stats, cooldowns, damage, spawning, purchases | Server | Exploiters control the client |
| Input, camera, UI, animations, local effects, prediction | Client | Latency and feel |
| Constants, types, pure helpers, remote names | `ReplicatedStorage.Shared` | Both sides need them |
| Secrets, admin lists, loot tables with hidden odds, anti-exploit | `ServerScriptService` / `ServerStorage` | Never replicated to clients |

Rule of thumb: if a player gaining an unfair advantage from changing it would hurt the game, it is server-side.

## Module shape
```lua
--!strict
local Service = {}

local started = false
function Service.start()
	if started then return end
	started = true
	-- connect events here
end

return Service
```
- `Main.server.luau` requires services and calls `start()` in a fixed order (data first).
- Avoid circular `require`s. Depend downward: Main -> Services -> Shared. Services talk through function calls or `BindableEvent`s, not by reaching into each other's state.
- Single source of truth per piece of state; expose getters/setters, not tables to mutate.

## Replicating state to clients
- Small per-player values: `leaderstats` (Folder of IntValue/StringValue in the Player) or **Attributes** on the Player/Instance (`SetAttribute` on the server; clients read and listen with `GetAttributeChangedSignal`).
- Larger or event-like data: a `RemoteEvent` from server to client (`FireClient`), sending only what the client needs.
- World objects (doors, pickups, enemies): create/modify them on the server; they replicate automatically.

## Tags and attributes instead of hard-coded paths
`CollectionService:GetTagged("Coin")` + `GetInstanceAddedSignal` lets designers add content in Studio with no code change. Put tunable values (damage, speed, price) in attributes or a shared config module.

## Game loop pattern
Round-based or wave-based games: a single server "GameState" module owning states (`Lobby -> Intermission -> Playing -> Ended`), transitions through one function, and broadcasting state through an Attribute on a shared object. Clients only render it.

## Scaling content
Data-driven: items, enemies, quests, shop products in plain tables/modules (`Shared/Data/Items.luau`) keyed by id. Code reads the table; adding content = adding a row. Validate ids on the server (the client sends an id, never the data).

## Places and teleporting
Multiple places in one experience: `TeleportService`. Pass minimal data through teleport data and re-validate on arrival (teleport data from the client can be forged).
