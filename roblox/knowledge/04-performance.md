# 04 · Performance

Target devices include low-end phones. Frame time and memory matter more than on PC.

## Code
- **Events over polling.** Prefer `Changed`/`GetPropertyChangedSignal`/custom signals to loops. If you must loop, use one shared loop (`RunService.Heartbeat`) for many objects, not one loop per object.
- `Heartbeat` for game logic, `RenderStepped` (client only) for camera/visual work that must run before render; keep it tiny.
- **No unbounded loops**: every `while` yields (`task.wait`). Never `while true do` without a yield.
- Cache lookups (`local part = model.Part`) outside hot paths; avoid `FindFirstChild`/`GetChildren`/`GetDescendants` every frame.
- Use `workspace:Raycast` with reusable `RaycastParams`; avoid `Region3`/`GetPartBoundsInBox` spam (use `OverlapParams`, limit frequency).
- Batch property changes before parenting; `Model:PivotTo` instead of moving parts individually; `table.create`, `table.insert` vs `#t+1` are fine either way, but avoid building huge strings in loops (use `table.concat`).
- Use `task.defer`/`task.spawn` for fire-and-forget work, never block a remote handler.
- Clean up everything you create: `Destroy()` instances, `Disconnect()` connections, clear table entries (memory leaks are the #1 long-session problem).
- Object **pooling** for frequently spawned things (projectiles, hit effects): reuse instead of `Clone`/`Destroy` each time.
- Avoid `Debris:AddItem` for huge counts; prefer your own timed cleanup or pooling.

## World
- **StreamingEnabled** for big maps: don't assume far-away instances exist on the client; use `WaitForChild` with timeouts, `ModelStreamingMode`, and persistent models only where needed.
- Part count and triangle count: merge static decor, use `MeshPart`s, set `CanCollide`/`CanTouch`/`CanQuery` to false on decoration, `Anchored = true` for static parts, `CastShadow = false` on tiny parts.
- Many moving unanchored parts = physics cost. Anchor and tween where you can. Keep `Massless`/small collision on accessories.
- Particles/lights: cap counts, short lifetimes; avoid many shadow-casting lights.
- Large text/UI trees: avoid creating hundreds of UI instances at once; reuse list items (virtualize long lists).

## Network
- `RemoteEvent` traffic: send small payloads, batch updates, don't fire every frame. Prefer attributes for slowly changing values.
- Don't replicate things the client doesn't need.

## Measuring
- Studio: MicroProfiler (`Ctrl+F6`), Script Performance window, Developer Console (`F9`) memory tab, `Stats`.
- Test with the **Device Emulator** and low graphics quality. Report numbers, not feelings.
