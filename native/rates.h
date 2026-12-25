/* Nominal rates, in thousandths of a tonne per simulation minute.
   Match the productivity bar's reference, not the current stock balance.
   A workshop consumes and produces integer subunits in the same step. */
/* Goods use the same IDs as the city ledger. Zero means no slot. */
static const char *const good_names[] = {0,
                                         "Ore",
                                         "Gold",
                                         "Rock salt",
                                         "Gems",
                                         "Stone",
                                         "Raw marble",
                                         "Carrots",
                                         "Apples",
                                         "Wool",
                                         "Sugarcane",
                                         "Tobacco",
                                         "Cattle",
                                         "Grain",
                                         "Flour",
                                         "Iron",
                                         "Hemp",
                                         "Hops",
                                         "Hides",
                                         "Rope",
                                         "Silk",
                                         "Dye",
                                         "Blubber",
                                         "Charcoal",
                                         "Game",
                                         "Bread",
                                         "Fish",
                                         "Leather",
                                         "Salt",
                                         "Potato spirits",
                                         "Tobacco goods",
                                         "Spices",
                                         "Herbs",
                                         "Cloth",
                                         "Silk cloth",
                                         "Lamp oil",
                                         "Clothing",
                                         "Jewelry",
                                         "Fur",
                                         "Wine",
                                         "Potatoes",
                                         "Tools",
                                         "Wood",
                                         "Bricks",
                                         "Marble",
                                         "Beef",
                                         "Swords",
                                         "Bows",
                                         "Crossbows",
                                         "Muskets",
                                         "Armor",
                                         "Lances",
                                         "Axes",
                                         "Cannons",
                                         "Milk",
                                         "Cheese",
                                         "Onions",
                                         "Cabbage",
                                         "Pears",
                                         "Eggs",
                                         "Poultry",
                                         "Tallow",
                                         "Smoked meat",
                                         "Salted fish",
                                         "Dried fruit",
                                         "Spiced meat",
                                         "Pastries",
                                         "Straw",
                                         "Beer",
                                         "Rum",
                                         "Planks",
                                         "Barrels",
                                         "Candles", "Nails", "Paper", "Books",
                                         [CLAY] = "Clay", "Quarried stone", "Cut stone",
                                         "Sand", "Glass", "Furniture"};
#include "flows.h"
/* Rates are in thousandths of a tonne per minute. Work in quarters of
   that unit to preserve the exact 25% feed bonus. Including the time base
   in the GCD gives the shortest integral number of seconds with whole
   tonnes on every visible branch (e.g. 2 t per 15 s for a fast mine). */
static inline u32 recipe_cycle(FlowRates *r, u32 boosted) {
    u32 unit = 240000;
    for (u32 j = 0; j < 3; j++) {
        r->in[j].rate *= 4;
        r->out[j].rate *= (boosted & (1u << j)) ? 5 : 4;
        for (u32 k = 0; k < 2; k++) {
            Item item = k ? r->out[j] : r->in[j];
            if (!item.good)
                continue;
            for (u32 n = item.rate; n;) {
                u32 rem = unit % n;
                unit = n;
                n = rem;
            }
        }
    }
    for (u32 j = 0; j < 3; j++) {
        r->in[j].rate /= unit;
        r->out[j].rate /= unit;
    }
    return 240000 / unit;
}
static void format_interval(char *buf, u32 seconds) {
    char *p = decimal(buf, seconds / 60);
    *p++ = ':';
    *p++ = (char)('0' + seconds / 10 % 6);
    *p++ = (char)('0' + seconds % 10);
    *p = 0;
}

/* The handbook also lists the individual time per tonne. */
static inline void format_rate(char *buf, u32 rate, int boosted) {
    if (!rate) {
        buf[0] = 0;
        return;
    }
    format_interval(buf, ((boosted ? 48000u : 60000u) + rate / 2) / rate);
}

static u32 progress_frame(u32 stock) {
    return ((stock & 255) * 44 + 128) / 256;
}
