--!strict
-- Single place to get RemoteEvents. The server creates them on demand; clients wait for them.
-- Usage (server): Remotes.getEvent("BuyItem").OnServerEvent:Connect(...)
-- Usage (client): Remotes.getEvent("BuyItem"):FireServer(itemId)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local FOLDER_NAME = "Remotes"
local WAIT_TIMEOUT = 15

local Remotes = {}

local function getFolder(): Folder
	local existing = ReplicatedStorage:FindFirstChild(FOLDER_NAME)
	if existing then
		return existing :: Folder
	end
	if RunService:IsServer() then
		local folder = Instance.new("Folder")
		folder.Name = FOLDER_NAME
		folder.Parent = ReplicatedStorage
		return folder
	end
	local waited = ReplicatedStorage:WaitForChild(FOLDER_NAME, WAIT_TIMEOUT)
	assert(waited, "Remotes folder never replicated")
	return waited :: Folder
end

function Remotes.getEvent(name: string): RemoteEvent
	local folder = getFolder()
	local existing = folder:FindFirstChild(name)
	if existing then
		assert(existing:IsA("RemoteEvent"), name .. " exists but is not a RemoteEvent")
		return existing
	end
	if RunService:IsServer() then
		local event = Instance.new("RemoteEvent")
		event.Name = name
		event.Parent = folder
		return event
	end
	local waited = folder:WaitForChild(name, WAIT_TIMEOUT)
	assert(waited and waited:IsA("RemoteEvent"), "RemoteEvent " .. name .. " never replicated")
	return waited
end

return Remotes
