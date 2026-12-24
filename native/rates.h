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
typedef struct {
    u8 product, second, raw, other;
} Bill;
static const Bill bills[] = {
    [801] = {42, 0, 0, 0},
    [803] = {44, 0, 0, 0},
    [804] = {43, 0, 0, 0},
    [805] = {24, 18, 0, 0},
    [807] = {9, 0, 0, 0},
    [808] = {16, 0, 0, 0},
    [809] = {29, 40, 0, 0},
    [810] = {26, 0, 0, 0},
    [811] = {13, 0, 0, 0},
    [812] = {31, 0, 0, 0},
    [813] = {11, 0, 0, 0},
    [814] = {10, 0, 0, 0},
    [815] = {17, 0, 0, 0},
    [817] = {20, 0, 0, 0},
    [818] = {21, 0, 0, 0},
    [819] = {9, 0, 0, 0},
    [820] = {12, 0, 0, 0},
    [821] = {22, 0, 0, 0},
    [822] = {39, 0, 0, 0},
    [823] = {32, 0, 0, 0},
    [824] = {38, 0, 0, 0},
    [825] = {7, 0, 0, 0},
    [826] = {8, 0, 0, 0},
    [827] = {54, 0, 0, 0},
    [1001] = {33, 0, 9, 0},
    [1002] = {14, 0, 13, 0},
    [1004] = {25, 0, 14, 0},
    [1005] = {33, 0, 9, 0},
    [1006] = {47, 48, 42, 19},
    [1008] = {30, 0, 11, 0},
    [1009] = {34, 0, 20, 21},
    [1012] = {49, 53, CHARCOAL, IRON},
    [1013] = {RUM, 0, SUGAR, BARRELS},
    [1014] = {BEER, 0, 17, GRAIN},
    [1017] = {15, 0, 1, 42},
    [1018] = {45, 0, 12, 0},
    [1019] = {41, 0, 15, 42},
    [1022] = {28, 0, 3, 0},
    [1023] = {27, 0, 18, 0},
    [1027] = {36, 0, 33, 38},
    [1028] = {35, 0, 22, 0},
    [1029] = {50, 0, 27, 15},
    [1030] = {19, 0, 16, 0},
    [1034] = {15, 0, 1, 23},
    [1035] = {23, 0, 42, 0},
    [1036] = {52, 51, 42, 15},
    [1037] = {46, 0, IRON, CHARCOAL},
    [1039] = {37, 0, 2, 4},
    [1041] = {55, 0, 54, 28},
    [1042] = {SMOKED_MEAT, 0, GAME, WOOD},
    [1044] = {SALTED_FISH, 0, FISH, SALT},
    [1045] = {DRIED_FRUIT, 0, APPLES, WOOD},
    [1046] = {SPICED_MEAT, 0, BEEF, SPICES},
    [1047] = {PASTRIES, 0, FLOUR, SUGAR},
    [1048] = {PLANKS, 0, WOOD, 0},
    [1049] = {BARRELS, 0, PLANKS, NAILS},
    [1050] = {CANDLES, 0, TALLOW, 16},
    [1051] = {NAILS, 0, IRON, CHARCOAL},
    [1052] = {PAPER, 0, WOOD, 33},
    [1054] = {CLAY, SAND, 0, 0},
    [1055] = {BRICKS, 0, CLAY, CHARCOAL},
    [1056] = {QUARRIED_STONE, 0, 0, 0},
    [1057] = {CUT_STONE, 0, QUARRIED_STONE, 0},
    [1058] = {GLASS, 0, SAND, CHARCOAL},
    [1059] = {FURNITURE, 0, PLANKS, NAILS},
    [1053] = {BOOKS, 0, PAPER, CHARCOAL},
    [1203] = {3, 0, 0, 0},
    [1205] = {1, 0, 0, 0},
    [1206] = {2, 0, 0, 0},
    [1210] = {1, 0, 0, 0},
    [1212] = {2, 0, 0, 0},
    [1214] = {4, 0, 0, 0},
    [1216] = {1, 0, 0, 0},
    [1217] = {1, 0, 0, 0},
};
static u32 nominal(u32 reference, u32 amount, u32 output) {
    if (!output)
        return 0;
    u64 scale = 256ull * output;
    u64 value = (1000ull * reference * amount + scale / 2) / scale;
    return (u32)(value > 99999 ? 99999 : value);
}
typedef struct {
    u32 good, rate;
} Item;
typedef struct {
    Item in[3], out[3];
} FlowRates;

/* Field growth and grazing use land. Only actual stock withdrawals belong
   on the input side. Byproducts accumulate locally while the farm works. */
static int production_rates(FlowRates *r, u32 id, u32 primary, u32 secondary, u32 batch, u32 raw,
                            u32 other) {
    if (is_coop(id)) {
        *r = (FlowRates){{{GRAIN, 500}}, {{FRESH_EGGS, 250}, {POULTRY, 125}}};
        return 1;
    }
    if (id >= sizeof(bills) / sizeof(*bills) || !bills[id].product || !primary)
        return 0;
    const Bill *b = bills + id;
    *r = (FlowRates){.out = {{b->product, nominal(primary, 1, 1)}}};
    if (b->raw && batch) {
        r->in[0] = (Item){b->raw, nominal(primary, raw, batch)};
        if (b->other)
            r->in[1] = (Item){b->other, nominal(primary, other, batch)};
    }
    if (b->second)
        r->out[1] = (Item){b->second, nominal(secondary, 1, 1)};
    if (third_input(id))
        r->in[2] = (Item){third_input(id), nominal(primary, 1, 4)};
    switch (id) {
    case 825:
        r->out[1] = (Item){CABBAGE, nominal(primary, 1, 2)};
        r->out[2] = (Item){ONIONS, nominal(primary, 1, 4)};
        break;
    case 826:
        r->out[1] = (Item){PEARS, nominal(primary, 1, 2)};
        break;
    case 811:
        r->out[1] = (Item){STRAW, nominal(primary, 1, 2)};
        break;
    case 827:
        r->in[0]=(Item){STRAW,nominal(primary,1,4)};
        break;
    case 820:
        r->in[0]=(Item){GRAIN,nominal(primary,1,2)};
        r->in[1]=(Item){STRAW,nominal(primary,1,2)};
        r->out[1] = (Item){FRESH_MILK, nominal(primary, 1, 4)};
        break;
    case 1018:
        r->out[1] = (Item){HIDES, nominal(primary, 1, 4)};
        r->out[2] = (Item){TALLOW, nominal(primary, 1, 8)};
        break;
    }
    return 1;
}
/* Nearest second per whole tonne. Preserve the exact 5/4 straw
   multiplier until after inversion, including the slower poultry output. */
static void format_rate(char *buf, u32 rate, int boosted) {
    if (!rate) {
        buf[0] = 0;
        return;
    }
    u32 seconds = ((boosted ? 48000u : 60000u) + rate / 2) / rate;
    char *p = decimal(buf, seconds / 60);
    *p++ = ':';
    *p++ = (char)('0' + seconds / 10 % 6);
    *p++ = (char)('0' + seconds % 10);
    *p = 0;
}

static u32 progress_frame(u32 stock) {
    return ((stock & 255) * 44 + 128) / 256;
}
