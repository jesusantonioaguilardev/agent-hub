# 08 · Review checklist (use before reporting "done" and when reviewing another agent's work)

Run `python tools/check.py .` inside the game folder first (or `python hub.py roblox check <folder>` from Agent Hub): fast heuristics, costs no tokens. Then walk this list. Mark each item PASS / FAIL / N-A with a file:line for every FAIL.

## Security (blockers)
- [ ] Every `OnServerEvent`/`OnServerInvoke` validates types, ranges, lengths, NaN/inf, existence, permission, and is rate limited.
- [ ] No price/damage/reward/amount/result is taken from the client; ids only, data looked up server-side.
- [ ] No secrets, webhooks, admin lists or server logic in `ReplicatedStorage`, `StarterPlayer*`, `StarterGui`, `Workspace`.
- [ ] No `InvokeClient` for anything important; no `loadstring`, `getfenv`, `setfenv`, `require(assetId)` of unknown code.
- [ ] Server-side distance/state checks on actions that depend on position, cooldown, round state.
- [ ] Purchases: `ProcessReceipt` grants+saves before `PurchaseGranted`, idempotent on `PurchaseId`.
- [ ] Player text shown to others is filtered server-side.

## Data (blockers)
- [ ] All DataStore calls in `pcall` with retry; `UpdateAsync` for read-modify-write.
- [ ] Failed load never leads to saving defaults over real data.
- [ ] Saves on `PlayerRemoving` and `BindToClose`; autosave staggered; request budget respected.
- [ ] Data is serializable (no Instances, mixed tables, non-string dictionary keys); versioned + reconciled.

## Correctness
- [ ] Handles player leaving mid-operation, character respawn, `Humanoid` death, nil results from `FindFirstChild`/`WaitForChild` timeouts.
- [ ] No race on join: data loaded before gameplay uses it; client waits for what it needs.
- [ ] Connections and instances cleaned up; no leaks across rounds/respawns.
- [ ] No deprecated APIs (`wait`, `spawn`, `delay`, `:connect`), `Parent` set last, `--!strict` present, types on exports.
- [ ] No `-- VERIFY:` left on an API call without being checked against docs or the Studio MCP.

## Performance
- [ ] No per-frame loops over many instances; no `while true` without yield; events preferred.
- [ ] Spawned things pooled or cleaned; decoration non-collidable/anchored; payloads small.

## UX
- [ ] Works on phone portrait/landscape, keyboard+mouse, gamepad (as relevant); loading/empty/error states exist.
- [ ] Clear feedback on actions (sound/animation/text); nothing silent on failure.

## Project hygiene
- [ ] Only the allowed files were edited; names/structure match the project; `stylua`/`selene` clean if available.
- [ ] Report lists changed files, Studio test steps, assumptions, unverified items, risks.

## Verdict format
`APPROVE` / `CHANGES REQUESTED` + numbered findings sorted by severity (blocker, major, minor), each with file:line, what is wrong, and the smallest fix. Do not approve with unchecked blockers. Say what you could not verify.
