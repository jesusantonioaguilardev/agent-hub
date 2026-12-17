--!strict
-- Reference implementation of a SAFE remote: the client sends only an item id.
-- Price, ownership and result are all decided here. Copy this pattern for every remote.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Items = require(ReplicatedStorage.Shared.Data.Items)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local DataService = require(script.Parent.DataService)
local RemoteGuard = require(script.Parent.RemoteGuard)

local ShopService = {}

local started = false

function ShopService.start()
	if started then
		return
	end
	started = true

	local buy = Remotes.getEvent("BuyItem")
	buy.OnServerEvent:Connect(function(player: Player, itemId: unknown)
		if not RemoteGuard.allow(player, "BuyItem", 3) then
			return
		end
		if not RemoteGuard.isString(itemId, 32) then
			return
		end
		local item = Items[itemId :: string]
		if not item then
			return -- unknown id: ignore silently (and consider logging repeated abuse)
		end
		if not DataService.trySpend(player, item.price) then
			return -- not enough coins (or data not loaded)
		end
		DataService.addItem(player, itemId :: string, 1)
	end)
end

return ShopService
