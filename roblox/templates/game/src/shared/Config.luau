--!strict
-- Shared constants. Frozen so nothing can change them at runtime.
-- Server-only secrets do NOT go here (this folder replicates to every client).

local Config = table.freeze({
	GAME_NAME = "MyGame",

	-- Persistence
	DATASTORE_NAME = "PlayerData_v1",
	DATA_VERSION = 1,
	AUTOSAVE_SECONDS = 90,
	SAVE_RETRIES = 4,

	-- Gameplay (example values; keep tunables here or in Shared/Data tables)
	COIN_VALUE = 1,

	-- Remote rate limits (calls per second, per player)
	RATE_LIMITS = table.freeze({
		Default = 5,
	}),
})

return Config
