--!strict
-- Any BasePart tagged "Coin" (CollectionService tag, set in Studio's Tag Editor) becomes a pickup.
-- Detection is on the SERVER (Touched), so there is no remote to exploit.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local DataService = require(script.Parent.DataService)

local CoinService = {}

local TAG = "Coin"
local started = false

local function bind(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local collected = false
	instance.Touched:Connect(function(hit: BasePart)
		if collected then
			return
		end
		local player = Players:GetPlayerFromCharacter(hit.Parent)
		if not player or not DataService.get(player) then
			return
		end
		collected = true
		DataService.addCoins(player, Config.COIN_VALUE)
		instance:Destroy()
	end)
end

function CoinService.start()
	if started then
		return
	end
	started = true
	CollectionService:GetInstanceAddedSignal(TAG):Connect(bind)
	for _, instance in CollectionService:GetTagged(TAG) do
		bind(instance)
	end
end

return CoinService
