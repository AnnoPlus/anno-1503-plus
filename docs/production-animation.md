# Showing production in the town

Design proposal for the 22 Plus workplaces. The larger yards and porter ranges are installed. The activity effects below are proposed for browser review.

## What the original game does

On the test PC I compared the building models in the original and installed History Edition archives. The tannery, windmill, bakery, smith, ore smelter and charcoal burner retain identical model data in all three archives.

- The tannery has a static building and a separate chimney effect of 30 frames at 75 ms each. In the live world the smoke disappeared when the tannery was paused and came back after work resumed.
- An enabled butcher's shop with no cattle stayed at 0% without a moving chimney plume on the map. Its picture in the selection panel still showed smoke. Judge activity from the world view.
- The bakery uses a separate plume. The charcoal burner has two effects. The smith and ore smelter each combine an eight-frame work animation with a separate plume. The windmill has a moving model and a still one.
- Only the Plus chicken farm and smokehouse have animation sequences in their building models. Their birds and smoke are drawn into whole-building frames. The brickworks and glassworks have bright furnace openings painted into the still artwork.

## Rules for Plus

Follow the actual local production job. Availability in a warehouse and the recent efficiency percentage cannot establish whether a job is working. A porter walking to collect ingredients is still a delivery in progress. A missing optional boost such as straw can slow work without stopping it.

| State | Visible in the world |
| --- | --- |
| Processing a batch | Show the characteristic motion for the trade. A fire burns brighter and produces a thin plume. |
| Waiting for a required input | Let the last puff disperse. Settle machinery in its resting position. Leave a dim ember where a furnace would retain heat. |
| Output bin full | Stop work once the job blocks. Keep finished goods visible on the loading side when the lot has room. |
| Player paused the workplace | Stop work and chimney emission. Keep Anno's sleep marker. |
| Ambient activity | Hens can still wander, trees can move and crops can grow according to their existing rules. |

A workshop that runs slowly should animate while doing work. Keep natural gaps between strokes and puffs. Avoid flicker at individual simulation ticks, large smoke clouds, new status labels and extra warning icons.

## Building treatments

| Building | While producing | While waiting |
| --- | --- | --- |
| Smokehouse | Thin grey smoke at the chimney and a faint fire inside | Clear chimney and dark hearth |
| Brickworks | A slow plume and a pulse of light in the two kiln mouths | Dull coals and stacked bricks |
| Glassworks | Bright furnace throat and narrow exhaust from the flue | Faint retained heat |
| Nail smithy | Brief hammer strokes with tiny sparks, forge light and a small plume | Hammer at rest and dim forge |
| Pastry shop | Warm oven mouth and gentle smoke | Dark oven and still counter |
| Spice kitchen | A little steam above a pot and a thin plume | Still pot |
| Dairy | Occasional steam from the warm vat | Still vat |
| Candle maker | Subtle glow under the melting pot and a dipping movement | Suspended candles |
| Paper mill | Lift a wet sheet at the vat, with light vapour when heating pulp | Draining frames still |
| Sawmill | Reciprocating blade and a log advancing under the open shed | Blade at rest |
| Cooper | Tap a hoop down onto a barrel | Barrel on its stand |
| Printing press | Short press stroke and a sheet laid out | Press raised |
| Furniture workshop | Planing strokes and occasional shavings | Bench still |
| Stone quarry | Hoist a small stone load and lower the hook | Empty rigging still |
| Clay pit | Raise a loaded basket or move a shovel | Basket grounded |
| Masonry yard | Chisel taps and a few pale chips at the block | Block on bench |
| Fish salter | Pack a barrel and set down a lid | Open barrel and drying fish |
| Fruit dryer | Move a tray beneath the eaves | Racks remain on display |
| Chicken farm | Hens wander, gather briefly at feeding and leave eggs in the nest | Hens continue wandering |
| Milk farm | Fill a pail at the milking shed | Cattle remain in the yard |
| Vegetable farm | Carry a harvest basket to the door | Use existing field stages |
| Orchard | Transfer fruit to crates at harvest | Use existing tree stages |

## First review and validation

Start with the smokehouse, brickworks, glassworks, nail smithy and sawmill. Compare working, input-starved, full and paused versions side by side in the browser. Use the same angle and zoom for each comparison. Check the original tannery alongside them on the local game PC.

For the first prototype, test Anno's own separate smoke layer on a single chimney. The current model writer and archive tests assume one model entry, so both need to handle multiple layers. Check each chimney anchor from four directions at all three zooms. Darken the permanent fire pixels before adding a light layer. Prefer small shared effects to repeated whole-building frames. Check native handling of Plus recipes and use actual job progress where a stock effect fails to follow those recipes.

Keep all changes visual. No new simulation worker, save field, inventory change or random gameplay decision should be needed. Verify pause, delivery, restart after pickup, save and reload, game speed changes and frame time in a dense town before expanding to the other trades.
