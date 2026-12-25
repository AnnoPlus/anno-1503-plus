#pragma once
/* One deterministic model for the simulation and the read-only house view.
   Stocks are in 1/256 tons. The engine's decaying delivery history has four
   more fractional bits. Delivered meals contribute to the same target as staples. */
/* The byte after each native order array holds the active length.
   Each record occupies 16 bytes, including its vtable pointer. */
enum { BUY_SLOTS = (0x118 - 0x58) / 16, SELL_SLOTS = (0x1a8 - 0x128) / 16 };
enum Good {
    CARROTS = 7,
    APPLES = 8,
    SUGAR = 10,
    CATTLE = 12,
    GRAIN = 13,
    FLOUR = 14,
    IRON = 15,
    HIDES = 18,
    ROPE = 19,
    CHARCOAL = 23,
    GAME = 24,
    BREAD = 25,
    FISH = 26,
    SALT = 28,
    SPIRITS = 29,
    TAVERN = 76,
    SPICES = 31,
    LAMP_FUEL = 35,
    WINE = 39,
    POTATO = 40,
    TOOLS = 41,
    WOOD = 42,
    BRICKS = 43,
    BEEF = 45,
    FRESH_MILK = 54,
    CHEESE_WHEEL = 55,
    /* Ship transfers use the extended ledger. Native city arrays stop at 55. */
    ONIONS = 56,
    CABBAGE,
    PEARS,
    FRESH_EGGS,
    POULTRY,
    TALLOW,
    SMOKED_MEAT,
    SALTED_FISH,
    DRIED_FRUIT,
    SPICED_MEAT,
    PASTRIES,
    STRAW,
    BEER,
    RUM,
    PLANKS,
    BARRELS,
    CANDLES,
    NAILS,
    PAPER,
    BOOKS,
    /* Services occupy 76..89. Keep their IDs out of port orders. */
    CLAY = 90, QUARRIED_STONE, CUT_STONE, SAND, GLASS, FURNITURE,
    STOCK_END
};
enum Dish {
    MILK,
    CHEESE,
    SALTED,
    SMOKED,
    EGGS,
    VEG,
    FRUIT,
    DRIED,
    SPICED,
    PASTRY,
    ONION,
    GREENS,
    PEAR,
    CHICKEN,
    DISHES
};
enum Group { PROTEIN = 1, PROCESSED = 2, DAIRY = 4, LUXURY = 8, BAKED = 16, VEGETABLES = 32, FRUITS = 64 };
#define STARTER (1u << 30)
#define BIT(n) (1u << (n))
static const u8 staples[] = {FISH, POTATO, GAME, BREAD, BEEF};
static const u8 variety_goal[] = {1, 3, 5, 8, 12};
static const u8 group_goal[] = {
    0, PROTEIN, PROTEIN | PROCESSED | VEGETABLES,
    PROTEIN | PROCESSED | BAKED | DAIRY | VEGETABLES | FRUITS,
    PROTEIN | PROCESSED | BAKED | DAIRY | VEGETABLES | FRUITS | LUXURY};
typedef struct {
    u8 tier, ingredient, groups, life;
} Recipe;
/* One withdrawal per dish. Processing has already paid for the inputs.
   The three long-lived batches use one additional timer bit each. */
static const Recipe recipes[DISHES] = {
    {1, FRESH_MILK, PROTEIN | DAIRY, 2},
    {1, CHEESE_WHEEL, DAIRY | PROCESSED, 5},
    {1, SALTED_FISH, PROTEIN | PROCESSED, 6},
    {1, SMOKED_MEAT, PROTEIN | PROCESSED, 5},
    {1, FRESH_EGGS, PROTEIN, 2},
    {0, CARROTS, VEGETABLES, 2},
    {2, APPLES, FRUITS, 2},
    {2, DRIED_FRUIT, PROCESSED | FRUITS, 3},
    {2, SPICED_MEAT, PROTEIN | PROCESSED | LUXURY, 3},
    {2, PASTRIES, BAKED | PROCESSED | LUXURY, 2},
    {0, ONIONS, VEGETABLES, 2},
    {0, CABBAGE, VEGETABLES, 2},
    {2, PEARS, FRUITS, 2},
    {0, POULTRY, PROTEIN, 2},
};
typedef struct {
    u32 active, served, dishes, groups, variety, tier, target, total, rating;
} Diet;

static inline u32 smaller(u32 a, u32 b) {
    return a < b ? a : b;
}
static inline int staple(u32 g) {
    return g == FISH || g == POTATO || g == GAME || g == BREAD || g == BEEF;
}
static inline u32 portion(const void *h, u32 i) {
    return word(h, 0x54 + 2 * i);
}
static inline u32 rate(const u8 *n, u32 i) {
    return word(n, 0x66 + 4 * i);
}
static inline u32 supplied(const u8 *n, u32 i) {
    return n[0x64 + 4 * i];
}
static inline int eligible(const u8 *n, u32 i, u32 mask) {
    u32 g = supplied(n, i);
    const u8 *records = ptr(n, 0x118);
    if (!records || g >= 96 || !rate(n, i))
        return 0;
    u32 gate = records[26 * g + 2];
    return gate < 32 && (mask & BIT(gate));
}
static inline u32 history(const void *h) {
    return *(const u32 *)((const u8 *)h + 0x74);
}
static inline u32 timer(u32 n, u32 j) {
    u32 bits = (n & 3) << (j * 2);
    if (n >= 4)
        bits |= BIT(j == SMOKED ? 31 : 27 + j);
    return bits;
}
/* Legacy saves never have milk life 3. Use that tag only once a shopper
   delivers a full meal. Keep bit 30 for the engine's starting ration.
   Bits 2..8 hold 1/32 t portions, 9..29 and 31 hold delivery timers.
   The short-lived foods share a two-batch freshness window. */
enum { MEAL_UNIT = 8, MAX_MEALS = 127 };
static inline int meal_record(u32 state) { return (state & 3) == 3; }
static inline u32 meals(u32 state) {
    return meal_record(state) ? ((state >> 2) & MAX_MEALS) : 0;
}
static const u8 dish_shift[DISHES] = {9,10,13,16,19,20,21,22,24,26,27,28,29,31};
static inline u32 dish_bits(u32 j) {
    return recipes[j].life > 3 ? 7 : recipes[j].life == 3 ? 3 : 1;
}
static inline u32 delivery_bits(u32 state, u32 n, u32 j) {
    return meal_record(state) ? smaller(n, dish_bits(j)) << dish_shift[j] : timer(n, j);
}
static inline u32 life(u32 state, u32 j) {
    if (meal_record(state))
        return (state >> dish_shift[j]) & dish_bits(j);
    u32 n = (state >> (2 * j)) & 3;
    return n + (recipes[j].life > 3 && (state & timer(4, j)) ? 4 : 0);
}
static inline u32 food_bit(u32 g) {
    return BIT(g - 24);
}
static inline u32 staple_groups(u32 good) {
    if (good == BREAD)
        return BAKED | PROCESSED;
    return good == GAME || good == FISH || good == BEEF ? PROTEIN : 0;
}
static Diet measure(const void *h, u32 mask) {
    Diet d = {0};
    const u8 *n = ptr(h, 0x48);
    u32 pop = word(h, 0x52);
    if (!n || !pop || n[0] > 4 || n[2] > 16)
        return d;
    d.tier = n[0];
    for (u32 j = 0; j < 5; j++) {
        u32 g = staples[j], i = n[3 + g];
        if (i >= n[2] || supplied(n, i) != g || !eligible(n, i, mask))
            continue;
        d.active |= food_bit(g);
        d.target = pop * rate(n, i); /* each alternative has the full ration rate */
        u32 amount = portion(h, i);
        d.total += amount;
        /* At least 1/12 of a full ration, independent of other shortages. */
        if (amount * 144 >= d.target && !(g == FISH && (history(h) & STARTER))) {
            d.served |= food_bit(g);
            d.variety++;
            d.groups |= staple_groups(g);
        }
    }
    if (!d.target)
        return d;
    u32 state = history(h);
    d.total += meals(state) * MEAL_UNIT * 16;
    d.rating = smaller(160, (u32)(((u64)d.total * 1536) / d.target));
    for (u32 j = 0; j < DISHES; j++) {
        if (life(state, j) && d.tier >= recipes[j].tier) {
            d.dishes |= BIT(j);
            d.groups |= recipes[j].groups;
            d.variety++;
        }
    }
    return d;
}

static inline u32 next_tier(Diet d) {
    return smaller(4, d.tier + 1);
}
static inline int balanced(Diet d, u32 tier) {
    return d.variety >= variety_goal[tier] && (d.groups & group_goal[tier]) == group_goal[tier];
}
static inline u32 score(Diet d, u32 promotion) {
    if (!d.target)
        return 0;
    if (promotion)
        return d.rating >= 109 && balanced(d, next_tier(d)) ? 128 : 0;
    /* Hunger alone can turn the food factor negative. The native tables
       turn 80 into neutral and 128 into the highest food growth bonus. */
    if (d.rating < 64)
        return d.rating;
    if (d.rating < 90)
        return 80;
    if (!balanced(d, d.tier) || d.rating < 109)
        return 104;
    return smaller(128, d.rating);
}

static inline int valid_cargo_id(u32 g) {
    return g <= BOOKS || (g >= CLAY && g < STOCK_END);
}
static inline u32 material_index(u32 g) { return g >= CLAY ? g - 14 : g; }
static inline u32 *stock(void *city, u32 g) {
    // Save slots 14 and 15 retain pending sales and the town flags.
    if (g >= PLANKS)
        return (u32 *)((u8 *)city + 0x32a0 + 4 * (material_index(g) - PLANKS));
    u32 offset = g < ONIONS ? 0x478 + 12 * g : 0x3260 + 4 * (g - ONIONS);
    return (u32 *)((u8 *)city + offset);
}
static inline u32 capacity(void *city) {
    return *(u32 *)((u8 *)city + 0x768);
}
static inline u32 control(void *object, u32 method_index, u32 slot) {
    return (u32)((Method)ptr(ptr(object, 0), method_index))(object, slot, 0, 0);
}
enum { COOP_LIMIT = 4 * 256, BATCH_PERIOD = 32768 };
static inline u32 straw_bin(const void *job) { return word(job, 0x30) >> 6; }
/* The phase byte of a normal workshop is free on coops, which time
   their batches in the straw word. Zero means no completed sample. */
static inline u32 coop_efficiency(const void *job) {
    u32 value = ((const u8 *)job)[0x35];
    return value && value <= 101 ? value - 1 : 0;
}
static inline int is_coop(u32 id) {
    return id == 1040 || id == 1043;
}
/* Each half-ton of primary output adds a lot to each secondary bin.
   Bits 0..6 carry unfinished production, 7..10 and 11..15 are separate
   lot counts. The native farm record leaves its second input word free.
   A butcher has one raw input, so it already serializes that spare word. */
typedef struct {
    u16 first, second;
    u8 size1, size2;
} Yields;
static inline Yields yields(u32 id) {
    switch (id) {
    case 811:
        return (Yields){STRAW, 0, 64, 0};
    case 820:
        return (Yields){FRESH_MILK, 0, 32, 0};
    case 825:
        return (Yields){CABBAGE, ONIONS, 64, 32};
    case 826:
        return (Yields){PEARS, 0, 64, 0};
    case 1018:
        return (Yields){HIDES, TALLOW, 32, 16};
    default:
        return (Yields){0};
    }
}
static inline u16 *lots(void *job, u32 id) {
    return (u16 *)((u8 *)job + (id == 1018 ? 0x2e : 0x34));
}
/* For cattle the second lot counter encodes two independent 0..4
   half-tonne feed balances. Neither is another saleable product. */
static inline u32 fodder(u16 packed) { return (packed >> 11) % 5; }
static inline u32 bedding(u16 packed) { return (packed >> 11) / 5; }
static inline u32 local_yield(void *job, u32 id, u32 good) {
    Yields recipe = yields(id);
    if (!recipe.first || !good)
        return 0;
    u32 bins = *lots(job, id);
    if (good == recipe.first)
        return ((bins >> 7) & 15) * recipe.size1;
    return good == recipe.second ? (bins >> 11) * recipe.size2 : 0;
}
static inline u32 third_input(u32 id) {
    if (id == 1059 || id == 1053)
        return 33; /* upholstery or bookbinding cloth */
    return id == 1014 || id == 1042 || id == 1044 ? BARRELS : 0;
}
static inline int cask_job(u32 id) {
    return id == 1014 || id == 1042 || id == 1044;
}
static inline u32 prepared_good(u32 id) {
    switch (id) {
    case 1054: return CLAY;
    case 1056: return QUARRIED_STONE;
    case 1057: return CUT_STONE;
    case 1058: return GLASS;
    case 1059: return FURNITURE;
    }
    if (id >= 1048 && id <= 1053)
        return PLANKS + id - 1048;
    if (id == 1013 || id == 1014)
        return id == 1013 ? RUM : BEER;
    return id == 1042 ? SMOKED_MEAT : id >= 1044 && id <= 1047 ? SALTED_FISH + id - 1044 : 0;
}
static inline u32 reserve(u32 g) {
    return g >= CHEESE_WHEEL ? 0 : (g == WOOD ? 8u : g == POTATO ? 2u : 1u) * 256;
}

static const struct {
    u16 good, divisor;
} perishable[] = {{FISH, 80},         {POTATO, 640},      {GAME, 160},         {BREAD, 320},
                  {BEEF, 160},        {FRESH_MILK, 64},   {CHEESE_WHEEL, 960}, {CARROTS, 480},
                  {APPLES, 240},      {ONIONS, 640},      {CABBAGE, 320},      {PEARS, 160},
                  {FRESH_EGGS, 240},  {POULTRY, 120},     {SMOKED_MEAT, 1200},  {SALTED_FISH, 1440},
                  {DRIED_FRUIT, 1440}, {SPICED_MEAT, 320}, {PASTRIES, 160}};
enum { PERISHABLE = sizeof(perishable) / sizeof(perishable[0]) };
typedef struct {
    u32 salt, lost[PERISHABLE], total;
} Waste;
/* Preserve the positions of existing receipts and flags. Slots 16..27
   in the city record carry the durable workshop goods. */
typedef struct {
    u32 revenue;
    u8 climate, bid, slot;
    u8 garden_wait : 4, hunt_wait : 4;
    u32 industrial[BOOKS + 1 - PLANKS + STOCK_END - CLAY];
    /* The relief rotation uses two bits and sixteen candidates.
       Keep the same two bytes on disk. Zero means no managed sale. */
    u8 turn : 2, offer : 6;
    u8 candidate : 4, ask_slot : 3, discount : 1;
    /* The workshop cursor needs five bits. Back off failed vegetable
       harvests without moving the accounting arrays or growing the save. */
    u8 next_workshop : 5, garden_attempts : 3;
    u8 district;
    u16 current[PERISHABLE], previous[PERISHABLE];
} Accounts;
_Static_assert(0x3298 + sizeof(Accounts) <= 0x3320, "City account storage");
static inline Accounts *accounts(void *city) { return (Accounts *)((u8 *)city + 0x3298); }

/* A town can be between load stages. Only walk complete, aligned
   pairs of pointers. A pair of null pointers denotes an empty list. */
static inline int town_list(void **begin, void **end, u32 limit) {
    uptr a = (uptr)begin, b = (uptr)end;
    return (a || !b) && b >= a && !((a | b) % sizeof(void *)) &&
           b - a <= limit * sizeof(void *);
}

/* Native markets are town-wide. A tonne of cellar space protects a
   tonne in each eligible bin without adding to the physical stock. */
typedef struct { u32 produce, animal; } Stores;
static inline Stores stores(void *city) {
    Stores s = {0};
    void **first = ptr(city, 0x310), **end = ptr(city, 0x318);
    if (!town_list(first, end, 1024))
        return s;
    for (; first != end; first++) {
        void *hub = *first;
        if (!hub || ptr(hub, 0x18) != city)
            continue;
        void *def = ptr(hub, 0x20);
        u32 index = def ? control(def, 0x88, 0) - 1301u : 6;
        if (index >= 6)
            continue;
        u32 size = (index < 2 ? 2 : index < 4 ? 6 : 12) * 256;
        if (index & 1)
            s.animal += size;
        else
            s.produce += size;
    }
    return s;
}
static inline u32 protected_bin(Stores s, u32 g) {
    switch (g) {
    case FISH: case GAME: case BEEF: case FRESH_MILK: case CHEESE_WHEEL:
    case FRESH_EGGS: case POULTRY: case SMOKED_MEAT: case SALTED_FISH: case SPICED_MEAT:
        return s.animal;
    default:
        return s.produce;
    }
}
/* The port editor uses local supply and the last complete cycle of
   household purchases. Two producers constitute a local specialty. */
static inline int port_specialty(void *city, u32 good) {
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!town_list(first, end, 8192))
        return 0;
    u32 count = 0;
    for (; first != end; first++) {
        void *job = *first;
        if (!job || ptr(job, 0x18) != city || !ptr(job, 0x20))
            continue;
        void *def = ptr(job, 0x20);
        u32 id = control(def, 0x88, 0), main = prepared_good(id);
        if (!main && !is_coop(id))
            main = control(def, 0x160, 0);
        Yields y = yields(id);
        if (good == main || good == y.first || good == y.second ||
            (is_coop(id) && (good == POULTRY || good == FRESH_EGGS)) ||
            (id == 1054 && good == SAND))
            if (++count == 2)
                return 1;
    }
    return 0;
}
static inline u32 suggested_price(void *city, u32 good, u32 base) {
    u32 cap = city ? capacity(city) : 0;
    if (!cap || cap > 65535 * 256 || !good || !valid_cargo_id(good))
        return base;
    u32 have = smaller(*stock(city, good), cap);
    int demand = 0;
    for (u32 j = 0; j < PERISHABLE; j++)
        if (perishable[j].good == good && accounts(city)->previous[j])
            demand = 1;
    /* Bound price variation even for very small stock capacities. */
    int bias = demand - port_specialty(city, good);
    int pressure = 15 - (int)((30 * have + cap / 2) / cap) + 5 * bias;
    u32 delta = base * smaller(15, (u32)(pressure >= 0 ? pressure : -pressure)) / 100;
    return pressure > 0 ? smaller(65535, base + delta) : base - delta;
}

static inline Waste forecast(void *city, u32 climate) {
    Waste w = {0};
    Stores s = stores(city);
    for (u32 j = 0; j < PERISHABLE; j++) {
        u32 g = perishable[j].good, have = *stock(city, g);
        if (have <= 512)
            continue;
        u32 divisor = perishable[j].divisor;
        u32 excess = have - 512, covered = smaller(excess, protected_bin(s, g));
        /* One quarter of normal exposure inside the protected tranche. */
        u32 exposed = excess - covered + (covered + 3) / 4;
        u32 amount = 1 + (exposed - 1) / divisor;
        if (climate == 3 || climate == 4)
            amount += (amount + 1) / 2;
        u32 input = g == FISH ? SALT : 0;
        if (input) {
            u32 cost = (amount + 7) / 8;
            u32 *used = &w.salt;
            if (*stock(city, input) >= reserve(input) + cost + *used) {
                *used += cost;
                amount /= 5;
            }
        }
        w.lost[j] = amount;
        w.total += amount;
    }
    return w;
}
