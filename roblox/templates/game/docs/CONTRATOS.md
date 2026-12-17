# Contracts between modules

Write the interface **before** delegating. Agents implement against this file and must not change it without asking the coordinator.

## Remotes
| Name | Direction | Payload (validated on server) | Rate limit | Effect |
|---|---|---|---|---|
| `BuyItem` | client -> server | `itemId: string` (<= 32 chars, key of `Shared/Data/Items`) | 3/s | server charges coins and grants item |

## Services (server)
| Module | Public functions |
|---|---|
| `DataService` | `get(player)`, `waitForData(player, timeout?)`, `addCoins(player, n)`, `trySpend(player, n): boolean`, `addItem(player, id, n)`, event `changed(player, data)` |

## Saved data (`Shared/Types.luau`)
`version`, `coins`, `inventory[itemId] = amount`, `receipts[PurchaseId] = true`. Bump `Config.DATA_VERSION` and add a migration when the shape changes.

## Attributes / tags
| Name | On | Meaning |
|---|---|---|
| tag `Coin` | BasePart | pickup, server-detected |
