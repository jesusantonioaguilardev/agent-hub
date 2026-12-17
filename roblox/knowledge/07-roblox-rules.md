# 07 · Roblox platform rules that affect design

Policies change. Treat this as a reminder to **check the current Roblox Community Standards, Creator Terms and Monetization policies** (https://create.roblox.com/docs, https://en.help.roblox.com) before shipping, not as legal advice.

## Safety and moderation
- **Filter all player-generated text shown to other players** using `TextService:FilterStringAsync(text, fromUserId)` then `GetChatForUserAsync` / `GetNonChatStringForBroadcastAsync` as appropriate. Do it on the server. Handle filter failure (`pcall`): show nothing rather than raw text.
- Don't collect or ask for personal information (real names, contact details, locations). Don't build features that encourage players to share it or to move chat off-platform.
- Users are often children: keep content, language, humor, themes, and monetization **age-appropriate**; no gore or sexual content; no realistic weapons glorification; no harassment features.
- Provide reporting-friendly design: don't hide player names to evade moderation.

## Monetization
- **Paid random items** (loot boxes, gacha, paid spins): Roblox requires **disclosing the odds** to players before purchase. Real-money gambling-like mechanics (e.g. paying for chances to win items that can be cashed out) are against policy. When in doubt, make purchases deterministic.
- Developer Products = consumables (can be bought repeatedly), Game Passes = one-time permanent perks, Subscriptions = recurring. Choose the right one; handle receipts correctly (see 03).
- Don't mislead players about what a purchase gives; show clear prices and results; give a reasonable free path so the game is fun without paying ("pay to skip" is fine, "pay to win" hurts retention and ratings).
- Selling/trading items for real-world money outside the platform is not allowed.

## Assets and IP
- Use your own assets, Roblox-provided ones, or Creator Store assets whose license allows use. **Check free models for hidden scripts** (backdoors, `require(assetId)` of unknown modules, `getfenv`, `loadstring` with remote code). Review every script you did not write.
- Don't copy logos, characters, music or maps from other games/brands. Audio has copyright rules; use licensed audio.
- Don't `require` marketplace ModuleScripts by asset id you don't control.

## Privacy and data
- Store only what you need, keyed by `UserId`. Don't log personal data. Respect deletion/privacy requests as the platform requires.

## Technical platform limits worth remembering (verify current values)
- DataStore: per-key size (~4 MB), per-minute request budgets, key name length. Studio needs API access enabled and a published place.
- `HttpService` is server-only, must be enabled, rate-limited (hundreds of requests/min), and cannot call Roblox's own web APIs directly.
- Remote event payloads are size-limited; don't send huge tables.
- Experience must be published and public/private/friends access set correctly before players can join; Studio saves are not publishes.

## When rules and design conflict
Choose the compliant option, note the trade-off in `docs/DECISIONES.md`, and ask the human owner if the choice changes monetization or content.
