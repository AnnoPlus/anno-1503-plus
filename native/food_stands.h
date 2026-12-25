#pragma once
/* One price and one village counter for every food. Larger covered
   markets put all four counters at a single physical destination. */
enum { MEAT_STAND = 1310, PRODUCE_STAND, DAIRY_STAND, BAKER_STAND = 1319, SET_OFFER = 0x71 };
enum { ANIMAL_COUNTER, PRODUCE_COUNTER, DAIRY_COUNTER, BAKER_COUNTER, FOOD_COUNTERS,
       TOWN_MARKET = FOOD_COUNTERS, GRAND_MARKET, ROYAL_MARKET, RETAIL_KINDS, COUNTER_SIZE = 10 };
typedef struct { u8 good, gold; } Offer;
static const Offer menu[FOOD_COUNTERS][COUNTER_SIZE] = {
    {{FISH, 60}, {GAME, 64}, {BEEF, 80}, {SALTED_FISH, 92}, {SMOKED_MEAT, 110},
     {SPICED_MEAT, 140}, {POULTRY, 78}},
    {{POTATO, 38}, {SALT, 42}, {CARROTS, 44}, {ONIONS, 40}, {CABBAGE, 45},
     {APPLES, 50}, {PEARS, 52}, {DRIED_FRUIT, 88}},
    {{FRESH_EGGS, 58}, {FRESH_MILK, 54}, {CHEESE_WHEEL, 112}},
    {{BREAD, 66}, {PASTRIES, 125}},
};
static const u8 offsets[] = {0, 7, 15, 18, 20};
static inline u32 offer_count(u32 kind) {
    return kind < FOOD_COUNTERS ? (u32)(offsets[kind+1] - offsets[kind]) :
           kind < RETAIL_KINDS ? 20u : 0u;
}
static inline u32 offer_slot(u32 kind, u32 page, u32 j) {
    return kind < FOOD_COUNTERS ? j : offsets[page] + j;
}
static inline Offer market_offer(u32 kind, u32 j) {
    if (kind < FOOD_COUNTERS)
        return menu[kind][j];
    u32 page = j < 7 ? 0 : j < 15 ? 1 : j < 18 ? 2 : 3;
    return menu[page][j - offsets[page]];
}
static inline u32 counter_quote(u32 kind, u32 good) {
    for (u32 j = 0; j < offer_count(kind); j++) {
        Offer o = market_offer(kind, j);
        if (o.good == good)
            return o.gold;
    }
    return 0;
}
static inline u32 counter_receipt(u32 kind, u32 good, u16 units) {
    return counter_quote(kind, good) * units;
}
typedef struct { u16 x, y; } CounterCell;
static inline CounterCell counter_cell(u32 page, u32 j) {
    u32 row = j / 3, n = offer_count(page) - row * 3;
    u32 center = n >= 3 ? 47 + 75 * (j % 3) : n == 2 ? 84 + 76 * (j % 3) : 122;
    return (CounterCell){center - 25, 252 + 88 * row};
}
static inline u32 counter_kind(void *def) {
    u32 id = def ? control(def, 0x88, 0) : 0;
    if (id >= MEAT_STAND && id <= DAIRY_STAND)
        return id - MEAT_STAND;
    if (id == BAKER_STAND)
        return BAKER_COUNTER;
    return id >= 1322 && id <= 1324 ? TOWN_MARKET + id - 1322 : RETAIL_KINDS;
}
static inline u32 market_kind(void *job) {
    return counter_kind(ptr(job, 0x20));
}
/* Retain native switch bytes. A covered market uses the high nibble
   of its unused sixth flag for offers 17..20. */
static inline u32 blocked_sales(void *job) {
    return word(job, 0x2e) | (((u8 *)job)[0x2d] >> 4) * 65536u;
}
static inline int listed(void *job, u32 kind, u32 g) {
    for (u32 j = 0; j < offer_count(kind); j++)
        if (market_offer(kind, j).good == g)
            return !(blocked_sales(job) & BIT(j));
    return 0;
}
