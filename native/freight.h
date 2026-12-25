#pragma once
static void *rival_owner(void *city) {
    void *owner = ptr(city, 0x28);
    u32 seat = owner ? *(u32 *)((u8 *)owner + 8) : 0;
    return seat >= 1 && seat <= 3 ? owner : 0;
}
static inline u32 basic_food(void *city) {
    u32 n = 0;
    for (u32 j = 0; j < 5; j++)
        n += *stock(city, staples[j]);
    return n;
}
static u32 staple_reserve(void *city) {
    u32 eaten = 0;
    for (u32 j = 0; j < 5; j++)
        eaten += accounts(city)->previous[j];
    return 4 * 256 + eaten * 2;
}

/* Common policy for voluntary offers, domestic loading and the foreign
   purchase command. Never count goods in transit as food in town. */
static int staple_good(u32 g) {
    for (u32 j = 0; j < 5; j++)
        if (staples[j] == g)
            return 1;
    return 0;
}
static u32 rival_floor(void *city, u32 good) {
    if (staple_good(good)) {
        u32 other = basic_food(city) - *stock(city, good);
        u32 need = staple_reserve(city);
        return need > other ? need - other : 0;
    }
    switch (good) {
    case WOOD: case TOOLS: return 16 * 256;
    case BRICKS: return 24 * 256;
    case PLANKS: return 12 * 256;
    case CUT_STONE: case NAILS: case GRAIN: case SALT: case IRON: return 4 * 256;
    case GLASS: case BARRELS: case BOOKS: case SPIRITS: return 2 * 256;
    default: return 0;
    }
}

/* A merchant may arrive long after the order was written. Recheck
   the whole local pantry and available cash before agreeing to pay.
   Round the headroom down to full tons, even for native goods. */
static u32 affordable_delivery(void *city, u32 g, u32 price, u32 target, int treasury) {
    u32 have = *stock(city, g);
    int staple = staple_good(g);
    u32 food = staple ? basic_food(city) : 0;
    u32 need = staple ? staple_reserve(city) : 0;
    int urgent = staple && food < need;
    int cash_floor = urgent ? 500 : 1000;
    u32 budget = treasury > cash_floor ? (u32)(treasury - cash_floor) : 0;
    u32 room = capacity(city) > have ? capacity(city) - have : 0;
    if (staple) {
        u32 enough = need + 4 * 256;
        room = smaller(room, food < enough ? enough - food : 0);
    }
    u32 share = urgent ? 2 : (g == SALT || g == BRICKS || g == WOOD) ? 4 : 8;
    u32 tonnes = smaller(room / 256, budget / share / price);
    return smaller(target, have + tonnes * 256);
}

/* Only pause selection of a new source. A porter on the road and a
   workshop with inputs already delivered can still finish their jobs. */
static int defer_processing(void *city, u32 id) {
    switch (id) {
    case 1035: /* Charcoal burner */
        return *stock(city, CHARCOAL) >= 20 * 256 ||
               (*stock(city, CHARCOAL) >= 4 * 256 && *stock(city, WOOD) < 16 * 256);
    case 1048: /* Sawmill */
        return *stock(city, PLANKS) >= 24 * 256 ||
               (*stock(city, PLANKS) >= 4 * 256 && *stock(city, WOOD) < 16 * 256);
    case 1049: /* Cooper */
        return *stock(city, BARRELS) >= 12 * 256 ||
               (*stock(city, BARRELS) >= 2 * 256 && *stock(city, NAILS) < 4 * 256);
    case 1051: /* Nails compete with the toolsmith for iron. */
        return *stock(city, NAILS) >= 14 * 256 ||
               (*stock(city, TOOLS) < 12 * 256 && *stock(city, IRON) < 4 * 256);
    case 1041: case 1044: /* Dairy and fish curing */
        return *stock(city, SALT) < 2 * 256;
    case 1042: case 1045: /* Smokehouse and drying shed */
        return *stock(city, WOOD) < 8 * 256;
    default:
        return 0;
    }
}
