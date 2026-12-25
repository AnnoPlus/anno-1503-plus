# Phase 7 · Fleet supply

## Outfitting

The **Armed escort** world setting gives each starting player a second ship with two guns and empty holds. Shipyards charge [planks and nails for each hull](phase-5.md#construction-and-education). The heavy weapons workshop competes with the swordsmith for charcoal and iron. Arm a vessel to put it on the naval supply system. Unarmed traders keep their entire load for delivery.

A new vessel starts with 24 volleys and 16 crew rations. One volley pays for all projectiles in a single firing cycle. One ration lasts 16.384 seconds of sailing. Anchored ships keep their provisions. When either supply reaches zero, the guns fall silent. Orders to sail, retreat and dock still work.

## Harbour service

Bring an armed ship within 12 tiles of your own coastal warehouse or one belonging to a mutual ally. The ship checks stores every 16.384 simulation seconds. Supply comes from the town that owns the port. **Keep** protects its reserves. A trade agreement alone does not grant resupply. Both sides must be allied and at peace. Inland markets and unowned coasts cannot replenish ships.

| At eight units left or fewer | Port pays | Ship receives |
| --- | --- | --- |
| Ammunition | 1 t iron and 1 t charcoal | 24 volleys |
| Provisions | 1 t salted fish, smoked meat, dried fruit or bread, in that order | 24 rations |

At the warehouse open the bottom coin, then **Town accounts**. Click the coin on that page to see the armed ship count and total volleys and rations in range. Click the row to return. The counters travel with each hull and are saved with it. An old ship without a supply record gets the starting allowance once.

Start repairs at a shipyard as usual. A pair of 1 t planks and 1 t nails pays for five repair steps of about 5% each. Keep the shipyard close to a coastal warehouse. Missing materials stop the job. Replenish the port and issue the repair order again. Unused paid steps stay with the hull.

## Departures

In **Domestic supplies**, click the product picture. The bottom caption cycles through three orders for that product on this island.

- **Sail freely** permits ordinary departures.
- **Sail with escort** looks within 14 tiles for an armed ship with food and ammunition. An idle guard receives sailing orders through the original pathfinder and follows the nearest marked trader. A vessel already sailing alongside can cover the departure. The merchant waits in harbour when neither is available.
- **Hold in port** holds automatic ships carrying the product, including armed ones. This takes precedence over the escort rule.

The check applies to whole tonnes while sailing away from the pier inside the harbour radius. Manual sailing and inbound movement remain available. Once the convoy clears the harbour, loss of a guard does not strand anyone at sea. Blockades depend on actual interception. A hostile ship elsewhere cannot cancel a delivery.

An escort stays with the automatic route through unloading and the return voyage, even when the trader leaves with empty holds. Stop automatic sailing to release it. A hold order also releases the guard. Out at sea a merchant waits for a closing escort between 8 and 32 tiles away. If a ship is lost or stops closing, the trader continues. A guard that runs out of supplies or loses its convoy seeks a nearby friendly harbour. Movement orders take priority until the current waypoint is reached.

Hostile guns within 12 tiles of an unarmed automatic trader can block a port transfer or departure. Armed friendly and allied vessels in the same radius offset hostile guns one for one. Empty magazines and hungry crews contribute nothing. A tie lifts the blockade. The fleet page checks the same balance around the selected harbour. Manual movement stays available.

Human and computer settlements have the same ammunition and provisioning costs. Independent pirates and the neutral trader retain their original controllers. Test mutual resupply and blockade relief with live opponents before treating combat balance as final.
