--!strict
-- Helpers every server-side remote handler should use: rate limiting + input validation.
-- Treat every remote argument as hostile. See docs/roblox-knowledge/02-remotes-security.md

local Players = game:GetService("Players")

local RemoteGuard = {}

type Bucket = { count: number, windowStart: number }
local buckets: { [Player]: { [string]: Bucket } } = {}

-- Returns true if the player may run this action now (max `maxPerSecond` per rolling second).
function RemoteGuard.allow(player: Player, key: string, maxPerSecond: number): boolean
	local now = os.clock()
	local perPlayer = buckets[player]
	if not perPlayer then
		perPlayer = {}
		buckets[player] = perPlayer
	end
	local bucket = perPlayer[key]
	if not bucket or now - bucket.windowStart >= 1 then
		perPlayer[key] = { count = 1, windowStart = now }
		return true
	end
	bucket.count += 1
	return bucket.count <= maxPerSecond
end

-- A real, finite number (rejects NaN and +/-infinity), optionally within [min, max].
function RemoteGuard.isNumber(value: unknown, min: number?, max: number?): boolean
	if typeof(value) ~= "number" then
		return false
	end
	local n = value :: number
	if n ~= n or n == math.huge or n == -math.huge then
		return false
	end
	if min and n < min then
		return false
	end
	if max and n > max then
		return false
	end
	return true
end

-- A string with a length limit (default 100) and no control characters.
function RemoteGuard.isString(value: unknown, maxLength: number?): boolean
	if typeof(value) ~= "string" then
		return false
	end
	local s = value :: string
	if #s > (maxLength or 100) then
		return false
	end
	return string.find(s, "%c") == nil
end

-- An Instance of a given class that is still inside `ancestor` (e.g. workspace).
function RemoteGuard.isInstance(value: unknown, className: string, ancestor: Instance?): boolean
	if typeof(value) ~= "Instance" then
		return false
	end
	local inst = value :: Instance
	if not inst:IsA(className) then
		return false
	end
	return ancestor == nil or inst:IsDescendantOf(ancestor)
end

Players.PlayerRemoving:Connect(function(player)
	buckets[player] = nil
end)

return RemoteGuard
