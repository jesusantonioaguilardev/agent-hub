--!strict
-- Mirrors saved data into the built-in leaderboard (leaderstats) so every client can see it.
-- The server is the only writer; clients can read but changes they make locally never replicate.

local Players = game:GetService("Players")

local DataService = require(script.Parent.DataService)

local LeaderstatsService = {}

local started = false

local function ensureCoinsValue(player: Player): IntValue
	local stats = player:FindFirstChild("leaderstats")
	if not stats then
		local folder = Instance.new("Folder")
		folder.Name = "leaderstats"
		folder.Parent = player
		stats = folder
	end
	local coins = stats:FindFirstChild("Coins")
	if not coins then
		local value = Instance.new("IntValue")
		value.Name = "Coins"
		value.Parent = stats
		coins = value
	end
	return coins :: IntValue
end

function LeaderstatsService.start()
	if started then
		return
	end
	started = true
	DataService.changed:Connect(function(player: Player, data)
		if player.Parent == Players then
			ensureCoinsValue(player).Value = data.coins
		end
	end)
end

return LeaderstatsService
