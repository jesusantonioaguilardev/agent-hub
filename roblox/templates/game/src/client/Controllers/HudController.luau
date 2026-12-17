--!strict
-- Minimal HUD: shows the coin count from leaderstats (written by the server).
-- Pattern to copy for UI: build once, render from state, never decide outcomes here.

local Players = game:GetService("Players")

local HudController = {}

local started = false

local function createGui(playerGui: PlayerGui): TextLabel
	local gui = Instance.new("ScreenGui")
	gui.Name = "Hud"
	gui.ResetOnSpawn = false

	local label = Instance.new("TextLabel")
	label.Name = "Coins"
	label.AnchorPoint = Vector2.new(1, 0)
	label.Position = UDim2.fromScale(0.98, 0.02)
	label.Size = UDim2.fromScale(0.2, 0.06)
	label.BackgroundTransparency = 0.3
	label.BackgroundColor3 = Color3.fromRGB(20, 20, 20)
	label.TextColor3 = Color3.fromRGB(255, 214, 64)
	label.TextScaled = true
	label.Font = Enum.Font.GothamBold
	label.Text = "Coins: ..."

	local limit = Instance.new("UITextSizeConstraint")
	limit.MaxTextSize = 28
	limit.Parent = label

	label.Parent = gui
	gui.Parent = playerGui
	return label
end

function HudController.start()
	if started then
		return
	end
	started = true

	local player = Players.LocalPlayer
	local label = createGui(player:WaitForChild("PlayerGui") :: PlayerGui)

	task.spawn(function()
		local stats = player:WaitForChild("leaderstats", 30)
		local coins = stats and stats:WaitForChild("Coins", 30)
		if not coins or not coins:IsA("IntValue") then
			label.Text = "Coins: ?"
			return
		end
		local function render()
			label.Text = "Coins: " .. coins.Value
		end
		coins:GetPropertyChangedSignal("Value"):Connect(render)
		render()
	end)
end

return HudController
