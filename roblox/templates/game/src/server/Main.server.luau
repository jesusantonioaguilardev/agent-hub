--!strict
-- Server entry point. Start services in a fixed order: data first, then things that depend on it.

local Services = script.Parent.Services

local DataService = require(Services.DataService)
local LeaderstatsService = require(Services.LeaderstatsService)
local CoinService = require(Services.CoinService)
local ShopService = require(Services.ShopService)

LeaderstatsService.start() -- listen before data loads so the first load is reflected
DataService.start()
CoinService.start()
ShopService.start()
