# 09 · Game design for Roblox (what makes experiences work)

Use this when writing the GDD (`docs/GDD.md`) or judging design tasks. Roblox discovery rewards **retention and fun in the first minutes**, not feature count.

## First 60 seconds
- Player must understand *what to do* within ~10 seconds and get a first reward within ~30-60 seconds (a coin, a level-up sound, a visible progress bar).
- No walls of text. Show, don't tell; tutorials are 2-3 steps and skippable.
- Spawn the player already inside the fun (no long lobby queue without something to do).

## Core loop
Write it as one sentence: **"Do X to get Y so you can Z"** (e.g. *collect coins -> buy pets -> collect faster*). Everything else must feed the loop. Keep the loop short (30-90 s per iteration) and satisfying; add a mid loop (session goals) and a long loop (collection, ranks, unlocks).

## Retention levers (use a few well, not all)
Daily rewards/streaks (careful: don't punish absence harshly), session goals, collections/pets/cosmetics, leaderboards (with a fair board for new players), social features (co-op bonuses, trading only if you can moderate and secure it), limited-time events, clear progression with visible next unlock.

## Economy
- One or two currencies at most at launch. Define **sources and sinks** in a table; inflation kills games.
- Prices follow a curve (each tier ~1.3-2x the previous); show the time-to-next-unlock target (e.g. first unlock <2 min, second <10 min).
- Keep all numbers in data tables so balancing needs no code changes. Log economy events (server-side) so you can tune.

## Difficulty and fairness
Early difficulty low, ramp gradually; death/fail has a small cost and quick retry. Avoid mechanics that frustrate on mobile (precision jumps with touch controls).

## Multiplayer
Design for 1 player still being fun *and* for crowds. Cap server size sensibly for your world/perf. Provide a reason to cooperate; avoid griefing vectors (blocking spawns, stealing kills).

## Scope
Ship a **vertical slice** first: one map, one core loop, save/load, one monetization item, mobile-ready UI. Then expand based on playtest and analytics. A small polished game beats a large broken one.

## Analytics and testing
Playtest with real players early (friends, private servers). Track funnel: join -> first reward -> 5 min -> return next day. Use Roblox's Creator Dashboard analytics and custom events (`AnalyticsService` if available; verify API).

## Design output format (for agents)
When asked to design: core loop sentence, target audience/age, session length, progression table, economy sources/sinks, monetization items (with odds disclosure if random), risks, and an ordered list of *vertical-slice tasks* each small enough for one agent.
