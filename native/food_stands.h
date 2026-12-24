#pragma once
/* One catalogue for the shopper, counter, cash book and native view. */
enum { MEAT_STAND = 1310, PRODUCE_STAND, SET_OFFER = 0x71 };
enum { ANIMAL_COUNTER, PRODUCE_COUNTER, FOOD_COUNTERS, COUNTER_SIZE = 10 };
typedef struct {
    u8 good, gold;
} Offer;
static const Offer menu[FOOD_COUNTERS][COUNTER_SIZE] = {
    {{FISH, 60},
     {GAME, 64},
     {BEEF, 80},
     {SALTED_FISH, 92},
     {SMOKED_MEAT, 110},
     {SPICED_MEAT, 140},
     {FRESH_EGGS, 58},
     {POULTRY, 78},
     {FRESH_MILK, 54},
     {CHEESE_WHEEL, 112}},
    {{POTATO, 38},
     {BREAD, 66},
     {SALT, 42},
     {CARROTS, 44},
     {ONIONS, 40},
     {CABBAGE, 45},
     {APPLES, 50},
     {PEARS, 52},
     {DRIED_FRUIT, 88},
     {PASTRIES, 125}},
};
static inline u32 counter_quote(u32 stand, u32 good) {
    if (stand < FOOD_COUNTERS)
        for (u32 j = 0; j < COUNTER_SIZE; j++)
            if (menu[stand][j].good == good)
                return menu[stand][j].gold;
    return 0;
}
/* Do not round individual shopping trips. The engine sums sales in
   1/256 gold before booking the combined amount. */
static inline u32 counter_receipt(u32 stand, u32 good, u16 units) {
    return counter_quote(stand, good) * units;
}
typedef struct {
    u16 x, y;
} CounterCell;
static inline CounterCell counter_cell(u32 j) {
    u32 row = j < 6 ? j / 3 : 2 + (j - 6u) / 2;
    u32 center = j < 6 ? 47 + 75 * (j % 3) : 84 + 76 * (j % 2);
    return (CounterCell){center - 25, 252 + 88 * row};
}

static inline u32 market_kind(void *job) {
    void *def = ptr(job, 0x20);
    return def ? control(def, 0x88, 0) - MEAT_STAND : FOOD_COUNTERS;
}
static inline u32 blocked_sales(void *job) { return word(job, 0x2e) & 1023; }
static inline int listed(void *job, u32 kind, u32 g) {
    if (kind < FOOD_COUNTERS)
        for (u32 j = 0; j < COUNTER_SIZE; j++)
            if (menu[kind][j].good == g)
                return !(blocked_sales(job) & BIT(j));
    return 0;
}
