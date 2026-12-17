--!strict
-- Client entry point. Controllers only display state and send requests; the server decides.

local Controllers = script.Parent.Controllers

local HudController = require(Controllers.HudController)

HudController.start()
