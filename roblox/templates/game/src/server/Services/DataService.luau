--!strict
-- Safe baseline for player data. NOT run in Studio by the authors of this template: test it.
--
-- What it does: load with retries, never saves defaults over a failed load, autosave,
-- save on leave and on shutdown, versioned reconcile.
-- What it does NOT do: session locking (two servers loading the same player at once), and if the
-- final save on leave fails after all retries the changes are lost (log it; add a retry queue for production).
-- For a live game use a session-locking library (e.g. ProfileStore) or add a lock via UpdateAsync.
-- See docs/roblox-knowledge/03-data-and-saving.md

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config)
local Types = require(ReplicatedStorage.Shared.Types)

type PlayerData = Types.PlayerData
type Session = { data: PlayerData, canSave: boolean }

local DataService = {}

local store = DataStoreService:GetDataStore(Config.DATASTORE_NAME)
local sessions: { [Player]: Session } = {}
local saving: { [Player]: boolean } = {}
local changedEvent = Instance.new("BindableEvent")
local started = false

-- Fires (player, data) after a load and after every change made through this module.
DataService.changed = changedEvent.Event

local function defaultData(): PlayerData
	return {
		version = Config.DATA_VERSION,
		coins = 0,
		inventory = {},
		receipts = {},
	}
end

local function reconcile(data: { [string]: any }, template: { [string]: any })
	for key, value in template do
		if data[key] == nil then
			data[key] = if type(value) == "table" then table.clone(value) else value
		end
	end
end

local function migrate(data: PlayerData)
	-- if data.version < 2 then ... end
	data.version = Config.DATA_VERSION
end

-- Runs fn up to SAVE_RETRIES times with growing waits. Returns (ok, resultOrError).
local function withRetry(label: string, fn: () -> any): (boolean, any)
	local lastError: any = nil
	for attempt = 1, Config.SAVE_RETRIES do
		local ok, result = pcall(fn)
		if ok then
			return true, result
		end
		lastError = result
		warn(("[DataService] %s failed (attempt %d/%d): %s"):format(label, attempt, Config.SAVE_RETRIES, tostring(result)))
		task.wait(attempt * 2)
	end
	return false, lastError
end

local function keyFor(player: Player): string
	return "Player_" .. player.UserId
end

local function loadPlayer(player: Player)
	local ok, result = withRetry("load " .. keyFor(player), function()
		return store:GetAsync(keyFor(player))
	end)
	if not player.Parent then
		return -- left while loading
	end
	if not ok then
		if RunService:IsStudio() then
			warn("[DataService] DataStore unavailable (publish the place and enable Studio API access). Using TEMPORARY data, not saved.")
			sessions[player] = { data = defaultData(), canSave = false }
			changedEvent:Fire(player, sessions[player].data)
		else
			player:Kick("We couldn't load your data. Please rejoin in a minute.")
		end
		return
	end
	local data: PlayerData = if type(result) == "table" then result else defaultData()
	reconcile(data :: any, defaultData() :: any)
	migrate(data)
	sessions[player] = { data = data, canSave = true }
	changedEvent:Fire(player, data)
end

local function savePlayer(player: Player): boolean
	local session = sessions[player]
	if not session or not session.canSave or saving[player] then
		return false
	end
	saving[player] = true
	local ok = withRetry("save " .. keyFor(player), function()
		return store:UpdateAsync(keyFor(player), function(_old)
			return session.data
		end)
	end)
	saving[player] = nil
	return ok
end

-- Public API ---------------------------------------------------------------

function DataService.get(player: Player): PlayerData?
	local session = sessions[player]
	return if session then session.data else nil
end

-- Yields until the player's data is loaded (or timeout seconds pass). Returns nil on timeout.
function DataService.waitForData(player: Player, timeout: number?): PlayerData?
	local deadline = os.clock() + (timeout or 30)
	while player.Parent and not sessions[player] and os.clock() < deadline do
		task.wait(0.1)
	end
	return DataService.get(player)
end

local function isValidAmount(amount: number): boolean
	return amount == amount and amount >= 0 and amount < math.huge
end

function DataService.addCoins(player: Player, amount: number)
	local data = DataService.get(player)
	if not data or not isValidAmount(amount) then
		return
	end
	data.coins += amount
	changedEvent:Fire(player, data)
end

-- Atomically (single thread, no yield) spends coins. False if not enough.
function DataService.trySpend(player: Player, amount: number): boolean
	local data = DataService.get(player)
	if not data or not isValidAmount(amount) or data.coins < amount then
		return false
	end
	data.coins -= amount
	changedEvent:Fire(player, data)
	return true
end

function DataService.addItem(player: Player, itemId: string, amount: number)
	local data = DataService.get(player)
	if not data or not isValidAmount(amount) then
		return
	end
	data.inventory[itemId] = (data.inventory[itemId] or 0) + amount
	changedEvent:Fire(player, data)
end

function DataService.start()
	if started then
		return
	end
	started = true

	Players.PlayerAdded:Connect(function(player)
		task.spawn(loadPlayer, player)
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(loadPlayer, player)
	end

	Players.PlayerRemoving:Connect(function(player)
		savePlayer(player)
		sessions[player] = nil
	end)

	-- Autosave, one player at a time so we stay inside the request budget.
	task.spawn(function()
		while true do
			task.wait(Config.AUTOSAVE_SECONDS)
			for _, player in Players:GetPlayers() do
				task.spawn(savePlayer, player)
				task.wait(1)
			end
		end
	end)

	game:BindToClose(function()
		local pending = 0
		for _, player in Players:GetPlayers() do
			pending += 1
			task.spawn(function()
				savePlayer(player)
				pending -= 1
			end)
		end
		local deadline = os.clock() + 25 -- the server only gets a short grace period
		while pending > 0 and os.clock() < deadline do
			task.wait()
		end
	end)
end

return DataService
