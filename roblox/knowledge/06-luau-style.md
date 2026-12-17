# 06 · Luau style and idioms

## Header and types
```lua
--!strict
export type PlayerData = {
	version: number,
	coins: number,
	inventory: { [string]: number },
}
```
- Annotate function parameters and returns of anything exported. Use `?` for optional (`string?`), unions (`"A" | "B"`), `unknown` for untrusted input then narrow with `typeof`.
- Prefer `typeof(x)` over `type(x)` for Roblox types.
- Generic functions: `function map<T, U>(list: { T }, fn: (T) -> U): { U }`.
- Don't fight the type checker with `any` everywhere; use `::` casts sparingly and only after a real check (`assert(inst:IsA("Part"))`).

## Idioms
- Services at top: `local Players = game:GetService("Players")`.
- `task.wait()`, `task.spawn(fn, ...)`, `task.defer(fn, ...)`, `task.delay(seconds, fn, ...)`, `task.cancel(thread)`.
- `Instance.new("Part")` -> configure -> `part.Parent = workspace` (last).
- Events: `local conn = signal:Connect(fn)`; keep `conn` if you must `Disconnect()`. `:Once(fn)` for one-shot where supported; `:Wait()` yields until the next fire.
- Waiting for children: `parent:WaitForChild("Name", timeout)` returns nil on timeout; `FindFirstChild` never yields. Don't `WaitForChild` on the server for things that may never exist without a timeout.
- Iteration: `for i, v in ipairs(array)` for arrays, `for k, v in pairs(dict)` for dictionaries (generalized iteration `for k, v in t do` also works).
- Strings: `("%d coins"):format(n)` or `string.format`; `table.concat` for building; `#str` is bytes (careful with UTF-8: use `utf8.len`).
- Tables: `table.clone` (shallow), `table.freeze` for constants (`Config`), `table.find`, `table.unpack`. Deep copy needs your own function.
- Math: `math.clamp`, `math.floor`, `math.random` (use `Random.new()` for seeds/reproducibility), `Vector3`/`CFrame` math for 3D.
- `os.clock()` for durations/benchmarks, `os.time()`/`DateTime.now()` for wall-clock, `workspace:GetServerTimeNow()` to align client/server time.
- Errors: `pcall(fn, ...)` returns `(success, result|error)`; `error("msg", 2)`; `assert(cond, "msg")`. Use `xpcall` with `debug.traceback` for logs.

## Naming and layout
- Pick one convention per project and keep it. This template uses `camelCase` for functions and variables (`DataService.getData`), `PascalCase` for modules and types, `UPPER_SNAKE` for constants.
- File names match the module (`DataService.luau`). One `return` of the module table at the end.
- Tabs, 100-120 col; format with **StyLua**, lint with **Selene** (`std = "roblox"`), type-check/IDE with **luau-lsp**.

## OOP pattern (when you need instances)
```lua
--!strict
local Enemy = {}
Enemy.__index = Enemy

export type Enemy = typeof(setmetatable({} :: { health: number }, Enemy))

function Enemy.new(health: number): Enemy
	return setmetatable({ health = health }, Enemy)
end

function Enemy.takeDamage(self: Enemy, amount: number)
	self.health = math.max(0, self.health - amount)
end

return Enemy
```
Prefer plain functions + data tables; use metatables only where state + behavior really belong together.

## Pitfalls
- `#` on tables with holes is unreliable. Don't mix array and dictionary parts.
- Table keys that are numbers vs strings: `t[1]` and `t["1"]` differ; DataStores convert numeric dictionary keys to strings.
- Closures in loops capture per-iteration variables (fine in Luau), but connections created in loops must be cleaned up.
- `Humanoid.Died` can fire more than once if you reconnect; guard with a flag.
- Yielding inside `Touched`/event handlers is allowed but each firing spawns a new thread: add debounces.
