# 05 · UI and client

## Structure
- One `ScreenGui` per feature (HUD, Shop, Inventory), created from Rojo-managed code or Studio-built templates cloned at runtime. Set `ResetOnSpawn = false` for persistent UI; otherwise it is rebuilt on every respawn.
- A **Controller** module per feature on the client (`Controllers/ShopController.luau`): builds/binds UI, listens to server remotes/attributes, sends requests. UI code never decides outcomes; it shows what the server says.
- Keep UI state in a small table and render from it (`render(state)`); don't scatter state across instances.

## Responsive layout (phone, tablet, desktop, console)
- Size with **Scale** (`UDim2.fromScale`), not Offset. Use `UIAspectRatioConstraint`, `UISizeConstraint`, `UIListLayout`/`UIGridLayout`/`UIPadding`, `UIScale` for global scaling.
- Respect safe areas / notches (`ScreenGui.ScreenInsets`); keep important buttons away from the thumbs' dead zones and the top-left Roblox menu area.
- Minimum comfortable touch target ~44x44 px equivalent. Text: `TextScaled` with `UITextSizeConstraint`, or fixed sizes tested on small phones.
- Support gamepad/keyboard focus where relevant (selection behavior, `GuiService.SelectedObject`).
- Test with the Studio **Device Emulator** (phone portrait and landscape).

## Input
- `ContextActionService` (rebindable, mobile buttons) or `UserInputService`; always check `gameProcessedEvent` so typing in chat doesn't trigger actions. Don't hard-code keyboard only: provide touch and gamepad equivalents.
- Never use client input timing as proof of anything on the server.

## Feel (cheap polish that matters)
- `TweenService` for UI transitions (0.15-0.3 s, ease out), hover/press feedback, sound on key actions (`SoundService`/`Sound:Play`), screen shake and particles kept subtle and cheap.
- Show **loading, empty, and error states** (data not loaded yet, purchase failed). Never leave a button that does nothing silently.
- Optimistic UI is fine for *display*, but reconcile with the server's answer.

## Camera and character
- Custom cameras on the client in `RenderStepped` (or `BindToRenderStep` with the right priority); restore `CameraType` on cleanup.
- Character is replaced on respawn: re-fetch it on `Player.CharacterAdded`, use `character:WaitForChild("Humanoid")`, and handle `Died`.

## Text safety
Any text a player types and *other players see* (names, signs, pets, chat) must be filtered on the server with `TextService:FilterStringAsync` (see 07). The client never displays unfiltered player text from others.

## Accessibility
Contrast, readable font sizes, don't rely on color alone, allow reduced screen shake/flashing options. Avoid rapid flashing effects.

## Localization
Put player-facing strings in one module keyed by id so they can be translated later (or use Roblox `LocalizationService`/localization tables).
