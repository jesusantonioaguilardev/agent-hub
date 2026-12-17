--!strict
-- Data-driven content: add a row, get a new item. The client may send an item id, never a price.

export type Item = {
	name: string,
	price: number,
}

local Items: { [string]: Item } = table.freeze({
	sword_wood = { name = "Wooden Sword", price = 10 },
	boots_speed = { name = "Speed Boots", price = 25 },
})

return Items
