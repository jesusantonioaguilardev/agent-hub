--!strict
-- Shared types. Add fields here and bump Config.DATA_VERSION when the saved shape changes.

export type PlayerData = {
	version: number,
	coins: number,
	-- itemId -> amount owned
	inventory: { [string]: number },
	-- PurchaseId -> true, so a Developer Product receipt is never granted twice
	receipts: { [string]: boolean },
}

return {}
