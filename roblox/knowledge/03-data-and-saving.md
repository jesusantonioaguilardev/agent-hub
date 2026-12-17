# 03 · Data and saving

## Rules
1. **All DataStore calls can fail** (throttling, outages, Studio API access off). Wrap in `pcall`, retry a few times with growing `task.wait`, and surface failure.
2. **If loading fails, do not overwrite the player's real data later.** Mark the session "unsafe to save" (or kick with a friendly message in a live server) so default data is never saved over a real save.
3. Use **`UpdateAsync`** for read-modify-write (it retries on conflicts). `SetAsync` overwrites blindly: avoid for player data. Use `IncrementAsync` for pure counters.
4. **Save on `Players.PlayerRemoving` and `game:BindToClose`**, plus a periodic autosave (every ~60-120 s, staggered per player). In `BindToClose` save all players in parallel (`task.spawn` + wait for completion) because the server only gets a few seconds to shut down.
5. **Throttle awareness**: DataStore requests have per-minute budgets that scale with player count. Don't save on every coin pickup; batch in memory, save periodically.
6. Keep the data table small and serializable: numbers, strings, booleans, arrays/dictionaries of them. **No Instances, no functions, no `Vector3`/`CFrame` directly (store components), no mixed array/dictionary tables, no non-string keys in dictionaries.** A single key can hold about 4 MB; stay well below.
7. **Version and migrate**: `data.version = N`; on load, run migrations, then `reconcile` with the default template so new fields appear for old players.
8. **Session locking**: two servers can load the same player at once (rejoin quickly, teleports) and overwrite each other. For serious games use a session-locking library (e.g. **ProfileStore**, successor of ProfileService; verify the current version and API before using) or implement a lock field with `UpdateAsync`. The template `DataService` is a simple safe baseline *without* session locking and says so.
9. Keys: `"Player_" .. userId` (UserId, never the username; names can change). Key names have a length limit (about 50 chars).
10. **Studio testing** needs the place published and "Enable Studio Access to API Services" on, otherwise calls error. In Studio failures: play with temporary data and do not save.

## Purchases (Developer Products / Game Passes)
- `MarketplaceService.ProcessReceipt` must be set once, on the server. It must **grant the item, persist it, and only then return `Enum.ProductPurchaseDecision.PurchaseGranted`**. If anything fails, return `NotProcessedYet` so Roblox retries.
- **Idempotency**: record `receiptInfo.PurchaseId` in the player's data; if seen, return `PurchaseGranted` without granting again.
- `MarketplaceService:UserOwnsGamePassAsync` (pcall it) on join; cache the result; also listen to `PromptGamePassPurchaseFinished` to update.
- Prices and product ids live on the server. The client only calls `PromptProductPurchase`; the server decides what the purchase grants.

## Leaderboards
`OrderedDataStore` for global ranks (numbers only), updated sparingly (e.g. on save), read with `GetSortedAsync` and cached.

## Pattern: load
```lua
local ok, data = retry(function() return store:GetAsync(key) end)
if not ok then -- failed: do NOT use defaults silently as saveable
	markUnsafe(player)
	return
end
data = reconcile(data or {}, defaultData())
```
