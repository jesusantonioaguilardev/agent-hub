# 02 · Remotes and anti-exploit

Exploiters can fire any RemoteEvent you expose, with any arguments, at any rate, at any time. Design as if every remote is a public API.

## The server handler checklist
For each `OnServerEvent` / `OnServerInvoke`:
1. **Rate limit** per player per remote (e.g. 5-10/s for actions, 1/s for heavy ones). Drop or kick on abuse.
2. **Validate argument types and shape**: `typeof(x) == "string"`, `typeof(x) == "number"` *and* `x == x` (not NaN) *and* finite, `typeof(x) == "Instance"` and `x:IsDescendantOf(...)`, tables: check fields and size.
3. **Validate ranges and lengths**: clamp or reject. Strings: max length, no control characters.
4. **Validate permission and state**: is the player alive, in the right round, near the object (server distance check), has the item/currency, is the cooldown over?
5. **Compute the result on the server.** Take only *intent* (item id, target) from the client; look up price/damage/reward server-side.
6. **Never trust**: client-sent positions as truth, `Humanoid` health set by client, "I killed X", "I bought Y for N", timestamps.
7. Handler must not yield for long or throw on bad input: wrap risky parts in `pcall`, return early on invalid input.

```lua
--!strict
-- Server: buy an item. Client sends only the item id.
local Items = require(ReplicatedStorage.Shared.Data.Items)

buyRemote.OnServerEvent:Connect(function(player: Player, itemId: unknown)
	if not RemoteGuard.allow(player, "Buy", 3) then return end
	if typeof(itemId) ~= "string" or #itemId > 32 then return end
	local item = Items[itemId]
	if not item then return end
	if not DataService.trySpend(player, item.price) then return end -- server decides
	InventoryService.grant(player, itemId)
end)
```

## RemoteFunction caution
Never `InvokeClient` from the server for anything important: a malicious client can never return, or error, and the server thread hangs. Prefer `RemoteEvent` + reply event with a timeout. `InvokeServer` from the client is fine if the handler is fast and validated.

## Direct detection beats remotes
Prefer server-side detection (`Touched`, `ProximityPrompt.Triggered`, server raycasts) over the client telling the server "I touched it". `ProximityPrompt.Triggered` gives you the player on the server.

## Common exploit patterns to defend
- **Remote spam** -> rate limit.
- **Negative / huge / NaN numbers** (negative price = free money) -> validate ranges.
- **Teleport / speed / fly** -> don't trust client positions for gameplay decisions; sanity-check distance travelled for critical actions; server-side movement validation only where cheating hurts.
- **Replay of purchase / reward** -> idempotency keys, server cooldowns.
- **Instance arguments from client** (e.g. sends a part to "damage") -> check class, ownership and distance server-side.
- **Client-side anti-cheat** is unreliable: assume it can be removed. Server checks are what count.

## Network ownership
Physics objects near a player are simulated by that client by default. For important objects (projectiles, pickups, vehicles that affect scoring) call `part:SetNetworkOwner(nil)` (server owns) or validate results.

## Secrets
Never put keys, webhook URLs or admin ids in client-visible containers. `HttpService` requests are server-only and must be enabled in Game Settings; do not forward raw client input to external services.

## Logging
Log rejected requests server-side with the player UserId, remote name and a short reason; repeated offenders can be kicked. Don't spam output.
