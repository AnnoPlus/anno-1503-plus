/* Compile with cc -std=c11 -O2 -fno-strict-aliasing native/test_household.c -o
 * target/test_household */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "economy.c"
#include "household.h"

static _Alignas(8) u8 house[0x78], needs[0x120], city[0x33A0], records[96 * 26];
static void set16(u8 *p, u32 at, u16 value) { *(u16 *)(p + at) = value; }
static void home(u32 tier) {
    memset(house, 0, sizeof(house));
    memset(needs, 0, sizeof(needs));
    memset(city, 0, sizeof(city));
    *(u32 *)(city + 0x768) = 256 * 50;
    memset(records, 0, sizeof(records));
    *(void **)(house + 0x18) = city;
    *(void **)(house + 0x48) = needs;
    *(void **)(needs + 0x118) = records;
    set16(house, 0x50, 512);
    set16(house, 0x52, 1024);
    needs[0] = tier;
    memset(needs + 3, 0xff, 96);
    for (u32 j = 0; j < 5; j++) {
        u32 g = staples[j];
        if ((tier < 1 && g == BEEF) || (tier < 2 && g == BREAD))
            continue;
        u32 i = needs[2]++;
        needs[3 + g] = i;
        needs[0x64 + 4 * i] = g;
        set16(needs, 0x66 + 4 * i, 36);
        records[26 * g + 2] = (u8)j;
    }
}
static void give(u32 g, u32 amount) {
    u32 index = needs[3 + g];
    assert(index < needs[2]);
    set16(house, 0x54 + index * 2, (u16)amount);
}
/* Validate the three example baskets in the settler house preview. */
static void settler_baskets(void) {
    const u32 extra[] = {0, CARROTS, CHEESE_WHEEL};
    for (u32 j = 0; j < 3; j++) {
        home(1);
        give(FISH, 1536);
        give(POTATO, 1536);
        if (extra[j])
            assert(home_receipt(house, extra[j], 1) == 1);
        Diet d = measure(house, 31);
        assert(d.rating == 128 && d.variety == (j ? 3 : 2));
        assert(d.groups & PROTEIN);
        assert(!!(d.groups & PROCESSED) == (extra[j] == CHEESE_WHEEL));
        assert(balanced(d, d.tier) == (j != 0));
        assert(!score(d, 1));
        assert(home_receipt(house, ONIONS, 1));
        assert(home_receipt(house, FRESH_EGGS, 1));
        assert(evaluate(house, 31, 1) == (extra[j] == CHEESE_WHEEL ? 128 : 0));
    }
}
static void merchant_promotion(void) {
    home(3);
    for (u32 j = 0; j < 5; j++)
        give(staples[j], 620);
    const u32 extras[] = {CARROTS, FRESH_EGGS, FRESH_MILK, CHEESE_WHEEL, SALTED_FISH, PASTRIES};
    for (u32 j = 0; j < 6; j++)
        assert(home_receipt(house, extras[j], 1));
    Diet d = measure(house, 31);
    assert(d.variety == 11 && (group_goal[4] & ~d.groups) == FRUITS && !score(d, 1));
    assert(home_receipt(house, CABBAGE, 1));
    d = measure(house, 31);
    assert(d.variety == 12 && !score(d, 1));
    assert(home_receipt(house, APPLES, 1));
    d = measure(house, 31);
    assert(d.variety == 13 && score(d, 1) == 128);
    d.rating = 108;
    assert(!score(d, 1));
    age_deliveries(house);
    age_deliveries(house);
    assert(!evaluate(house, 31, 1));
}
static void survival(void) {
    home(0);
    give(FISH, 1280);
    give(GAME, 1792);
    Diet fed;
    assert(food_measure(house, 31, &fed));
    assert(fed.rating == 128 && fed.served == (food_bit(FISH) | food_bit(GAME)));
    give(GAME, 0);
    fed = measure(house, 31);
    assert(fed.rating == 53 && fed.served == food_bit(FISH));
    assert(manual_seat(0) && manual_seat(7) && manual_seat(8) && manual_seat(9));
    assert(!manual_seat(1) && !manual_seat(3) && !manual_seat(31));
    set16(needs, 0xc8, 8);
    assert(full_home(house, needs));
    set16(house, 0x50, 511);
    assert(!full_home(house, needs));
    set16(house, 0x50, 512);
    needs[0] = 4;
    assert(!full_home(house, needs));

    for (u32 tier = 0; tier < 5; tier++) {
        for (u32 j = 0; j < 5; j++) {
            home(tier);
            u32 g = staples[j];
            if (needs[3 + g] == 255)
                continue;
            give(g, 3072);
            Diet d = measure(house, 31);
            assert(d.rating == 128 && d.variety == 1 && d.target == 36864);
            assert(evaluate(house, 31, 0) >= 80 && evaluate(house, 31, 1) == 0);
            assert(measure(house, 31 ^ BIT(j)).rating == 0);
            assert(demand(d, (Transit){0}) == 21);
            assert(demand(d, (Transit){.amount = 22}) == 0);
            for (u32 tick = 0; tick < 300; tick++) {
                set16(house, 0xe, (u16)(tick * 2500));
                if (household_tick(house, 31) < 102) {
                    d = measure(house, 31);
                    give(g, d.total + 16 * demand(d, (Transit){0}));
                }
                assert(evaluate(house, 31, 0) >= 80);
            }
            for (u32 tick = 0; tick < 200; tick++)
                household_tick(house, 31);
            assert(evaluate(house, 31, 0) < 64);
        }
    }
    home(0);
    give(FISH, 3068);
    *(u32 *)(house + 0x74) = STARTER;
    assert(measure(house, 31).variety == 0 && measure(house, 31).rating == 127);
    age_deliveries(house);
    assert(history(house) == STARTER);
    *(u32 *)(house + 0x74) = 0;
    give(POTATO, 4);
    assert(measure(house, 31).variety == 1);
    give(POTATO, 768);
    give(FISH, 2304);
    assert(!evaluate(house, 31, 1));
    assert(home_receipt(house, CARROTS, 1));
    assert(evaluate(house, 31, 1) == 128);
    give(FISH, 0);
    assert(evaluate(house, 31, 1) == 0);
    assert(measure(house, 31).rating < 64);
    set16(house, 0x52, 0);
    assert(!measure(house, 31).target && !evaluate(house, 31, 1));
}
typedef struct {
    Method *methods;
    u32 goods[2], blocked;
} Stand;
static iptr product(void *self, uptr index, uptr b, uptr c) {
    (void)b;
    (void)c;
    assert(index < 2);
    return ((Stand *)self)->goods[index];
}
static iptr enabled(void *self, uptr good, uptr b, uptr c) {
    (void)b;
    (void)c;
    return good != ((Stand *)self)->blocked;
}
static Method stalls[52] = {[0x148 / 8] = product, [0x190 / 8] = enabled};
static Stand coop = {stalls, {GRAIN, 0}, 0}, smoke = {stalls, {GAME, BEEF}, 0};
static void set_stalls(void) {
    static void *both[] = {&coop, NULL, &smoke};
    *(void ***)(city + 0x220) = both;
    *(void ***)(city + 0x228) = both + 3;
}
static void secondary_yields(void) {
    home(0);
    _Alignas(8) u8 job[0x60] = {0};
    *(void **)(job + 0x18) = city;
    produce_lots(job, 825, 127);
    assert(!local_yield(job, 825, CABBAGE));
    produce_lots(job, 825, 385);
    assert(local_yield(job, 825, CABBAGE) == 256 && local_yield(job, 825, ONIONS) == 128);
    assert(!offer_lots(job, 825, ONIONS) && offer_lots(job, 825, CABBAGE) == 256);
    assert(take_lots(job, 825, CABBAGE, 256) == 256 && !local_yield(job, 825, CABBAGE));
    assert(local_yield(job, 825, ONIONS) == 128);
    produce_lots(job, 825, 512);
    assert(take_lots(job, 825, ONIONS, 256) == 256);
    *lots(job, 825) = 0;
    produce_lots(job, 826, 512);
    assert(take_lots(job, 826, PEARS, 512) == 256);
    produce_lots(job, 820, 1024);
    assert(take_lots(job, 820, FRESH_MILK, 256) == 256);
    produce_lots(job, 1018, 2048);
    assert(take_lots(job, 1018, HIDES, 256) == 256);
    assert(take_lots(job, 1018, TALLOW, 256) == 256);
    for (u32 g = 0; g < STOCK_END; g++)
        if (valid_cargo_id(g))
            assert(!*stock(city, g));
}
static _Alignas(8) u8 market[0x40];
static void processing(void) {
    home(1);
    give(GAME, 3072);
    *stock(city, FRESH_MILK) = *stock(city, SALT) = 1024;
    *stock(city, GAME) = *stock(city, WOOD) = 4096;
    assert(cargo_receive(city, SMOKED_MEAT, 64, 0) == 64);
    *stock(city, CHEESE_WHEEL) = 256;
    *stock(city, GRAIN) = 512;
    set_stalls();
    city_tick(city, records, 0, 0);
    household_tick(house, 31);
    assert(*stock(city, GRAIN) == 512 && !*stock(city, FRESH_EGGS));
    assert(!history(house) && *stock(city, SMOKED_MEAT) == 64);
    assert(*stock(city, CHEESE_WHEEL) == 256 && *stock(city, WOOD) == 4096);
    u32 g = 0;
    assert(choose(house, &smoke, &g) == -1 && choose(house, &coop, &g) == -1);
}
static void farm_inputs(void) {
    for (u32 j = 0; j < DISHES; j++) {
        home(2);
        give(FISH, 3072);
        u32 good = recipes[j].ingredient;
        *stock(city, good) = reserve(good) + 256;
        for (u32 t = 0; t < 40; t++) {
            set16(house, 14, (u16)(t * 2500));
            household_tick(house, 31);
        }
        assert(!history(house) && *stock(city, good) == reserve(good) + 256);
    }
}
static void storage_and_orders(void) {
    home(0);
    static Method methods[] = {[0x88 / 8] = product, [0x160 / 8] = product};
    Stand hall = {methods, {1301, 0}, 0}, port = {methods, {1302, 0}, 0};
    _Alignas(8) u8 hubs[2][48] = {{0}};
    void *list[] = {hubs[0], hubs[1]};
    for (u32 j = 0; j < 2; j++) {
        *(void **)(hubs[j] + 0x18) = city;
        *(void **)(hubs[j] + 0x20) = j ? &port : &hall;
    }
    for (u32 id = 1042; id <= 1044; id += 2) {
        u32 output = prepared_good(id);
        *stock(city, output) = 2 * 256;
        assert(!output_satisfied(hubs[0], id)); /* uninhabited export port */
        *(void ***)(city + 0x2b0) = list;
        *(void ***)(city + 0x2b8) = list + 1;
        *stock(city, GAME) = *stock(city, FISH) = 256;
        *stock(city, POTATO) = 2 * 256 - 1;
        assert(output_satisfied(hubs[0], id));
        (*stock(city, POTATO))++;
        assert(!output_satisfied(hubs[0], id));
        (*stock(city, POTATO))--;
        (*stock(city, output))--;
        assert(!output_satisfied(hubs[0], id));
        *stock(city, output) = *stock(city, GAME) = *stock(city, FISH) = *stock(city, POTATO) = 0;
        *(void ***)(city + 0x2b0) = *(void ***)(city + 0x2b8) = 0;
    }
    *stock(city, FISH) = *stock(city, APPLES) = 14 * 256;
    Waste outside = forecast(city, 0);
    *(void ***)(city + 0x310) = list;
    *(void ***)(city + 0x318) = list + 1;
    Waste inland = forecast(city, 0);
    assert(inland.lost[0] == outside.lost[0] && inland.lost[8] < outside.lost[8]);
    *(void ***)(city + 0x318) = list + 2;
    u32 fish = outside.lost[0], fruit = outside.lost[8];
    for (u32 j = 0; j < 3; j++) {
        hall.goods[0] = 1301 + j * 2;
        port.goods[0] = 1302 + j * 2;
        Waste w = forecast(city, 0);
        assert(w.lost[0] < fish && w.lost[8] < fruit);
        fish = w.lost[0];
        fruit = w.lost[8];
        assert(forecast(city, 3).total > w.total);
    }
    assert(fish == 10 && fruit == 4);
    *(void **)(hubs[1] + 0x18) = NULL;
    assert(forecast(city, 0).lost[0] == outside.lost[0]);
    *(void ***)(city + 0x318) = NULL;
    assert(forecast(city, 0).total == outside.total);
    assert(*stock(city, FISH) == 14 * 256 && *stock(city, APPLES) == 14 * 256);

    *(void **)(hubs[1] + 0x18) = city;
    *(void ***)(city + 0x2e0) = list;
    *(void ***)(city + 0x2e8) = list + 2;
    hall.goods[0] = port.goods[0] = 1044;
    *stock(city, SALTED_FISH) = 25 * 256;
    assert(suggested_price(city, SALTED_FISH, 100) == 95);
    accounts(city)->previous[15] = 256;
    assert(suggested_price(city, SALTED_FISH, 100) == 100);
    port.goods[0] = 1045;
    assert(suggested_price(city, SALTED_FISH, 100) == 105);
    *stock(city, SALTED_FISH) = 0;
    assert(suggested_price(city, SALTED_FISH, 100) == 115);
    assert(suggested_price(NULL, SALTED_FISH, 100) == 100);
    assert(suggested_price(city, TAVERN, 100) == 100);
    for (u32 j = 0; j < PERISHABLE; j++) {
        u32 loss = 0;
        for (u32 t = 0; t < 2048; t++) {
            u32 taken = sea_loss(perishable[j].good, 1, 0, t);
            assert(taken <= 1);
            loss += taken;
        }
        assert(loss > 0 && loss <= 40);
    }
    assert(!sea_loss(GLASS, 50, 0, 0));
    assert(!sea_loss(FISH, 0, 0, 0));

    u32 owner[3] = {0};
    *(void **)(city + 0x28) = owner;
    city[0x118] = 1;
    Quote *bid = port_entry(city, 0, 0);
    *bid = (Quote){25, GLASS, 6 * 256};
    *stock(city, GLASS) = 6 * 256;
    assert(!output_satisfied(hubs[0], 1058));
    u32 edit = GLASS | (MAKE << 7) | (6 << 9);
    assert(set_port(hubs[0], SET_PORT, edit) && set_port(hubs[0], SET_PORT, edit));
    assert(!set_port(hubs[0], SET_PORT, TAVERN));
    assert(!set_port(hubs[0], SET_PORT, edit | 0x4000));
    assert(set_port(hubs[0], SET_PORT, GLASS | (5 << 9)));
    assert(port_limit(city, GLASS, KEEP) == 1280 && !port_limit(city, GLASS, REFILL));
    assert(port_limit(city, GLASS, MAKE) == 1536);
    for (u32 j = 0; j <= 10; j++) {
        owner[2] = j;
        assert(output_satisfied(hubs[0], 1058) == manual_seat(j));
    }
    owner[2] = 0;
    assert(!output_satisfied(hubs[0], 1059));
    u32 selected = 77;
    hall.goods[0] = 1058;
    assert(workshop_source(hubs[0], NULL, &selected) == -1 && selected == 77);
    --*stock(city, GLASS);
    assert(!output_satisfied(hubs[0], 1058));
    hall.goods[0] = BREAD;
    *stock(city, BREAD) = 7 * 256;
    bid->good = BREAD;
    assert(!output_satisfied(hubs[0], 0));
    assert(set_port(hubs[0], SET_PORT, BREAD | (MAKE << 7) | (7 << 9)));
    assert(output_satisfied(hubs[0], 0));
    assert(set_port(hubs[0], SET_PORT, BREAD | (MAKE << 7)));
    bid->price = 0;
    assert(!output_satisfied(hubs[0], 0));
    city[0x118] = BUY_SLOTS + 1;
    assert(!standing_order(city, 0, BREAD));
    home(0);
}

static void aging(void) {
    home(0);
    for (u32 j = 0; j < 5; j++)
        *stock(city, staples[j]) = 25 * 256;
    Waste w = forecast(city, 2);
    assert(w.lost[0] > w.lost[2]);
    assert(w.lost[3] > w.lost[1]);
    u32 plain = w.lost[0];
    *stock(city, SALT) = 512;
    assert(forecast(city, 2).lost[0] == plain / 5);
    set16(records, FISH * 26 + 4, 45);
    set16(records, GAME * 26 + 4, 52);
    set16(city, 0x47c + 12 * FISH, 10);
    set16(city, 0x47c + 12 * GAME, 20);
    assert(city_tick(city, records, 0, 0) == 128 + 450 + 1040);
    assert(*stock(city, FISH) == 25 * 256 - plain / 5 && *stock(city, SALT) < 512);
    set16(city, 0xe, 2000);
    assert(city_tick(city, records, 0, 0) == 128);
    set16(city, 0xe, 0);
    for (u32 i = 0; i < 5000; i++)
        city_tick(city, records, 0, 0);
    assert(*stock(city, FISH) == 512 && *stock(city, SALT) >= 256);
}
/* Exercise the same virtual calls used on a shopping trip, with the six
   native products, one worker and one cargo slot. */
static u32 blocked, carried_good, carried_amount, unlocked;
#define STUB(name) static iptr name(void *self, uptr a, uptr b, uptr c)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-parameter"
STUB(get_owner) { return (iptr)self; }
STUB(get_mask) {
    assert(a == 0x21);
    ((u64 *)b)[1] = unlocked;
    return 1;
}
STUB(get_slot) {
    static const u8 goods[] = {FISH, SALT, GAME, POTATO, BREAD, BEEF};
    return goods[a];
}
STUB(get_amount) { return stand_available(self, a); }
STUB(get_switch) { return a != blocked; }
STUB(one_slot) { return 1; }
STUB(cargo_good) { return carried_good; }
STUB(porter_amount) { return carried_amount; }
#pragma GCC diagnostic pop
static void setup_market(u32 kind) {
    static Method methods[] = {[0x88 / 8] = product};
    static Stand def = {methods, {0, 0}, 0};
    *(void **)(market + 0x20) = &def;
    *(void **)(market + 0x18) = city;
    def.goods[0] = MEAT_STAND + kind;
    set16(market, 0x2e, 0);
}
/* Use a memory stream. No game or save file is needed to exercise the
   switch record, short reads and the exact sum of small purchases. */
typedef struct {
    Method *methods;
    u16 bits;
    u32 available;
} ShopRecord;
static iptr shop_write(void *o, uptr data, uptr n, uptr used) {
    ShopRecord *stream = o;
    assert(n == 2);
    memcpy(&stream->bits, (void *)data, n);
    return *(u32 *)used = n;
}
static iptr shop_read(void *o, uptr data, uptr n, uptr used) {
    ShopRecord *stream = o;
    assert(n == 2);
    memcpy((void *)data, &stream->bits, stream->available);
    return *(u32 *)used = stream->available;
}
static iptr pause_shop(void *o, uptr good, uptr on, uptr c) {
    assert(o == market && good && !on && !c);
    blocked = 142;
    return 1;
}
static void retail_records(void) {
    Method methods[] = {shop_write, shop_read};
    Method table[52] = {[0x148 / 8] = get_slot, [0x190 / 8] = get_switch, [0x198 / 8] = pause_shop};
    *(Method **)market = table;
    ShopRecord stream = {methods, 0, 2};
    for (u32 kind = 0; kind < FOOD_COUNTERS; kind++) {
        setup_market(kind);
        for (u32 mask = 0; mask < 2048; mask++) {
            u32 used = 0;
            blocked = mask & 1024 ? 142 : 0;
            set16(market, 0x2e, mask & 1023);
            assert(write_counter(market, &stream, 0, (uptr)&used) && used == 2 &&
                   stream.bits == mask);
            set16(market, 0x2e, 0);
            blocked = 0;
            stream.available = 1;
            assert(!read_counter(market, &stream, 0, 2, &used) && used == 1 &&
                   !blocked_sales(market));
            stream.available = 2;
            assert(read_counter(market, &stream, 0, 2, &used) && used == 2);
            assert(blocked_sales(market) == (mask & 1023) && !!blocked == !!(mask & 1024));
        }
        setup_market(kind);
        blocked = 0;
        for (u32 slot = 0; slot < COUNTER_SIZE; slot++) {
            home(4);
            set16(city, 0xe, 2000);
            u32 g = menu[kind][slot].good, coins = 0;
            *stock(city, g) = reserve(g) + 256;
            for (u32 i = 0; i < 256; i++) {
                assert(stand_sale(market, g, 1, 4) == 1);
                coins += city_tick(city, records, i % 4, i % 5) >> 8;
            }
            assert(coins == menu[kind][slot].gold && accounts(city)->revenue == 0);
        }
    }
}
static void shopping(void) {
    Method table[52] = {[0x40 / 8] = get_owner,    [0x98 / 8] = get_mask,    [0x148 / 8] = get_slot,
                        [0x150 / 8] = get_amount,  [0x190 / 8] = get_switch, [0xf8 / 8] = get_owner,
                        [0x118 / 8] = one_slot,    [0x110 / 8] = get_owner,  [0x8 / 8] = cargo_good,
                        [0x10 / 8] = porter_amount};
    home(0);
    *(Method **)city = table;
    *(Method **)market = table;
    setup_market(PRODUCE_COUNTER);
    unlocked = 31;
    u32 g = 0;
    *stock(city, BREAD) = 300;
    assert(choose(house, market, &g) == -1 && order(house, BREAD) == 0);
    *stock(city, POTATO) = 300;
    assert(choose(house, market, &g) == 128 && g == POTATO && order(house, g) == 213);
    blocked = 142;
    assert(choose(house, market, &g) == -1);
    blocked = 0;
    unlocked = 1;
    assert(choose(house, market, &g) == -1);
    unlocked = 31;
    *stock(city, FISH) = 500;
    give(FISH, 1200);
    assert(choose(house, market, &g) > 12 && g == POTATO);
    *(void **)(house + 0x28) = city;
    carried_good = POTATO;
    setup_market(ANIMAL_COUNTER);
    carried_amount = 18;
    assert(choose(house, market, &g) > 12 && g == FISH && order(house, g) == 120);
    carried_amount = 138;
    assert(choose(house, market, &g) == -1 && order(house, g) == 0);
}

static void prepared_rations(void) {
    Method table[52] = {[0x40 / 8] = get_owner, [0x98 / 8] = get_mask, [0x148 / 8] = get_slot,
                        [0x150 / 8] = get_amount, [0x190 / 8] = get_switch, [0xf8 / 8] = get_owner,
                        [0x118 / 8] = one_slot, [0x110 / 8] = get_owner, [0x8 / 8] = cargo_good,
                        [0x10 / 8] = porter_amount};
    *(Method **)market = table;
    unlocked = 31;
    blocked = 0;
    for (u32 j = 0; j < DISHES; j++) {
        home(recipes[j].tier);
        *(Method **)city = table;
        u32 g = recipes[j].ingredient, chosen = 0;
        setup_market(counter_quote(ANIMAL_COUNTER, g) ? ANIMAL_COUNTER : PRODUCE_COUNTER);
        *stock(city, g) = reserve(g) + 1024;
        assert(choose(house, market, &chosen) == 128 && chosen == g);
        assert(order(house, g) == 208);
        assert(!measure(house, 31).rating);
        assert(stand_sale(market, g, 208, needs[0]) == 208);
        assert(*stock(city, g) == reserve(g) + 816);
        carried_good = g;
        carried_amount = 208;
        *(void **)(house + 0x28) = city;
        assert(!order(house, g) && order(house, FISH) == 5 && !measure(house, 31).total);
        *(void **)(house + 0x28) = 0;
        assert(home_receipt(house, g, 208) == 208);
        Diet d = measure(house, 31);
        assert(d.total == 208 * 16 && d.rating >= 128 && !d.served);
        assert(d.variety == 1 && d.dishes == BIT(j) && !score(d, 1));
        assert(order(house, g) == 0);
        for (u32 i = 0; i < 1024; i++) {
            set16(house, 0xe, (u16)(i * 2500));
            household_tick(house, 31);
        }
        assert(!measure(house, 31).rating && !measure(house, 31).variety);
    }
    home(1);
    *(Method **)city = table;
    setup_market(ANIMAL_COUNTER);
    *stock(city, SMOKED_MEAT) = 64;
    assert(!order(house, SPICED_MEAT));
    u32 old = STARTER | timer(1, MILK) | timer(6, SALTED) | timer(5, CHEESE);
    *(u32 *)(house + 0x74) = old;
    assert(!meals(history(house)) && !measure(house, 31).rating);
    assert(order(house, SMOKED_MEAT) == 64);
    assert(home_receipt(house, SMOKED_MEAT, 64));
    assert(measure(house, 31).rating == 42 && order(house, SMOKED_MEAT) == 64);
    assert(home_receipt(house, SMOKED_MEAT, 64));
    assert(measure(house, 31).rating == 85);
    assert(history(house) & STARTER);
    assert(life(history(house), CHEESE) == 5 && life(history(house), SALTED) == 6);
    assert(measure(house, 31).variety == 4);
}

static void cooking(void) {
    Method table[52] = {
        [0x40 / 8] = get_owner,   [0x98 / 8] = get_mask,  [0x148 / 8] = get_slot,
        [0x190 / 8] = get_switch, [0xf8 / 8] = get_owner, [0x118 / 8] = one_slot,
        [0x110 / 8] = get_owner,  [0x8 / 8] = cargo_good, [0x10 / 8] = porter_amount};
    *(Method **)market = table;
    setup_market(PRODUCE_COUNTER);
    unlocked = 31;
    for (u32 tier = 0; tier < 5; tier++) {
        home(tier);
        *(Method **)city = table;
        for (u32 j = 0; j < 5; j++) {
            if (needs[3 + staples[j]] != 255)
                give(staples[j], 3420 / needs[2] + 1);
        }
        u32 expected = 0, credit = 0;
        for (u32 j = 0; j < DISHES; j++) {
            u32 g = recipes[j].ingredient;
            *stock(city, g) = reserve(g) + 10;
            assert(!life(history(house), j));
            u32 kind = counter_quote(ANIMAL_COUNTER, g) ? ANIMAL_COUNTER : PRODUCE_COUNTER;
            setup_market(kind);
            blocked = 142;
            assert(!stand_available(market, g) && !stand_sale(market, g, 1, tier));
            blocked = 0;
            if (recipes[j].tier > tier) {
                assert(!order(house, g) && !stand_sale(market, g, 1, tier));
                continue;
            }
            assert(order(house, g) == 1);
            assert(stand_available(market, g) == 10);
            assert(!stand_sale(market, g, 11, tier));
            assert(stand_sale(market, g, 1, tier) == 1);
            assert(*stock(city, g) == reserve(g) + 9 && !life(history(house), j));
            carried_good = g;
            carried_amount = 1;
            *(void **)(house + 0x28) = city;
            assert(!order(house, g));
            *(void **)(house + 0x28) = 0;
            assert(home_receipt(house, g, 1) == 1 && !home_receipt(house, g, 1));
            assert(!order(house, g) && life(history(house), j) == recipes[j].life);
            expected |= BIT(j);
            credit += counter_quote(kind, g);
        }
        Diet d = measure(house, 31);
        assert(d.dishes == expected && balanced(d, next_tier(d)));
        assert(evaluate(house, 31, 1) == 128);
        set16(records, CHEESE_WHEEL * 26 + 4, 95);
        assert(city_tick(city, records, 0, 0) == 128 + (credit & ~255u));
        assert(accounts(city)->revenue == (credit & 255));
        assert(city_tick(city, records, 0, 0) == 128);
        for (u32 j = 0; j < 6; j++)
            age_deliveries(house);
        assert(!history(house));
    }
}
static void independent_stocks(void) {
    home(2);
    u32 before[STOCK_END];
    memset(city + 0x770, 0x5a, 0x3260 - 0x770);
    for (u32 g = 0; g < STOCK_END; g++)
        if (valid_cargo_id(g))
            *stock(city, g) = before[g] = g + 1;
    for (u32 g = 0; g < STOCK_END; g++)
        if (valid_cargo_id(g))
            assert(*stock(city, g) == before[g]);
    for (u32 i = 0x770; i < 0x3260; i++)
        assert(city[i] == 0x5a);
    home(2);
    set_stalls();
    *stock(city, GRAIN) = 1024;
    *stock(city, FRESH_EGGS) = capacity(city);
    city_tick(city, records, 0, 0);
    assert(*stock(city, POULTRY) == 0 && *stock(city, GRAIN) == 1024);
    *stock(city, POULTRY) = capacity(city);
    city_tick(city, records, 0, 0);
    assert(*stock(city, GRAIN) == 1024);
    for (u32 g = 0; g < STOCK_END; g++)
        if (valid_cargo_id(g))
            *stock(city, g) = 0;
    *stock(city, SUGAR) = *stock(city, FLOUR) = *stock(city, SPICES) = *stock(city, APPLES) = 1024;
    *stock(city, WOOD) = 4096;
    *stock(city, BEEF) = *stock(city, FISH) = 1024;
    *stock(city, SALT) = 512;
    city_tick(city, records, 0, 0);
    for (u32 g = SMOKED_MEAT; g <= PASTRIES; g++)
        assert(!*stock(city, g));
    assert(*stock(city, WOOD) == 4096 && *stock(city, SUGAR) == 1024 &&
           *stock(city, FLOUR) == 1024);
    home(2);
    u32 i = needs[2]++;
    needs[3 + LAMP_FUEL] = i;
    needs[0x64 + 4 * i] = LAMP_FUEL;
    set16(needs, 0x66 + 4 * i, 12);
    *stock(city, TALLOW) = 80;
    household_tick(house, 31);
    assert(!portion(house, i) && *stock(city, TALLOW) == 80 && !*stock(city, LAMP_FUEL));
}

static void cheese_supply(void) {
    home(1);
    give(POTATO, 3600);
    Method table[52] = {[0x40 / 8] = get_owner,
                        [0x98 / 8] = get_mask,
                        [0x148 / 8] = get_slot,
                        [0x190 / 8] = get_switch,
                        [0x150 / 8] = get_amount};
    *(Method **)city = table;
    *(Method **)market = table;
    setup_market(PRODUCE_COUNTER);
    unlocked = 31;
    *stock(city, FRESH_MILK) = *stock(city, SALT) = 512;
    age_deliveries(house);
    assert(!(measure(house, 31).dishes & BIT(CHEESE)));
    assert(*stock(city, SALT) == 512 && *stock(city, FRESH_MILK) == 512);
    *stock(city, FRESH_MILK) = *stock(city, SALT) = 0;
    *stock(city, CHEESE_WHEEL) = 1;
    setup_market(ANIMAL_COUNTER);
    u32 good = 0;
    assert(choose(house, market, &good) >= 12 && good == CHEESE_WHEEL);
    assert(stand_sale(market, good, 1, 1) == 1);
    assert(!*stock(city, CHEESE_WHEEL) && !history(house));
    assert(home_receipt(house, good, 1));
    assert(!evaluate(house, 31, 1));
    give(FISH, 512);
    assert(measure(house, 31).groups & PROCESSED);
    assert(!evaluate(house, 31, 1));
    assert(home_receipt(house, CABBAGE, 1));
    assert(home_receipt(house, POULTRY, 1));
    assert(evaluate(house, 31, 1) == 128);
    for (u32 remaining = 5; remaining; remaining--) {
        assert(life(history(house), CHEESE) == remaining);
        age_deliveries(house);
    }
    assert(!(measure(house, 31).dishes & BIT(CHEESE)));
    set16(records, CHEESE_WHEEL * 26 + 4, 95);
    assert(city_tick(city, records, 0, 0) == 128);
    assert(accounts(city)->revenue == 112);
    assert(city_tick(city, records, 0, 0) == 128);
    *stock(city, FRESH_MILK) = *stock(city, CHEESE_WHEEL) = 4096;
    Waste w = forecast(city, 0);
    assert(w.lost[5] > w.lost[6] && w.lost[6] > 0);
    city_tick(city, records, 0, 0);
    assert(*stock(city, CHEESE_WHEEL) == 4096 - w.lost[6]);
}

static void shipping(void) {
    static _Alignas(8) u8 dest[sizeof city];
    home(0);
    *(u32 *)(dest + 0x768) = 256 * 10;
    for (u32 g = ONIONS; g < STOCK_END; ++g) {
        if (!valid_cargo_id(g)) continue;
        u32 initial = (g - ONIONS + 2) * 256 + 73;
        assert(cargo_receive(city, g, initial, 0) == initial);
        assert(cargo_send(city, g, 256, 0) == 256);
        assert(cargo_receive(dest, g, 256, 0) == 256);
        assert(cargo_amount(city, g, 0, 0) == initial - 256);
        assert(cargo_amount(dest, g, 0, 0) == 256);
    }
    for (u32 g = ONIONS; g < STOCK_END; ++g) {
        if (!valid_cargo_id(g)) continue;
        u32 left = (g - ONIONS + 1) * 256 + 73;
        assert(cargo_receive(dest, g, ~0u, 0) == 9 * 256);
        assert(cargo_receive(dest, g, 1, 0) == 0);
        assert(cargo_send(city, g, ~0u, 0) == left);
        assert(cargo_send(city, g, 1, 0) == 0);
        assert(cargo_send(dest, g, 10 * 256, 0) == 10 * 256);
    }
    for (u32 g = TAVERN; g <= 255; ++g) {
        if (valid_cargo_id(g)) continue;
        assert(!cargo_amount(city, g, 0, 0));
        assert(!cargo_send(city, g, 256, 0));
        assert(!cargo_receive(city, g, 256, 0));
    }
    for (u32 g = 0; g < STOCK_END; ++g)
        if (valid_cargo_id(g)) assert(!*stock(city, g) && !*stock(dest, g));
}

static void port_orders(void) {
    home(0);
    for (u32 sell = 0; sell <= 1; ++sell) {
        u32 count = sell ? SELL_SLOTS : BUY_SLOTS;
        u32 start = (sell ? 0x120 : 0x50) + 8 + 10;
        city[sell ? 0x1a8 : 0x118] = count;
        for (u32 g = ONIONS; g < STOCK_END; ++g) {
            if (!valid_cargo_id(g)) continue;
            assert(trade_get(city, sell, g, 0) == -1);
            for (u32 i = 0; i < count; ++i) {
                set16(city, start + 16 * i, g);
                trade_set(city, sell, g, i);
                assert(trade_get(city, sell, g, 0) == i);
                assert(trade_get(city, !sell, g, 0) == -1);
                set16(city, start + 16 * i, 0);
                assert(trade_get(city, sell, g, 0) == -1);
            }
        }
    }
}

/* Text helpers normally supplied by the native household UI. */
static char *decimal(char *p, u32 n) {
    assert(n < 1000);
    return p + sprintf(p, "%u", n);
}
#include "rates.h"

static void workshop_minutes(void) {
    for (u32 start = 0; start < 60; start++) {
        _Alignas(8) u8 job[64] = {0};
        job[0x35] = (u8)start;
        const u16 costs[] = {4, 1};
        run_recipe(job, 128, 4, 2, costs);
        assert(!word(job, 0x28) && job[0x35] == start);
        set16(job, 0x2c, 128);
        set16(job, 0x2e, 32);
        for (int i = 0; i < 60; i++)
            run_recipe(job, 128, 4, 2, costs);
        assert(word(job, 0x28) == 128 && !word(job, 0x2c) && !word(job, 0x2e) &&
               job[0x35] == start);
        const u16 mill[] = {20};
        set16(job, 0x2c, 1024);
        for (int i = 0; i < 60; i++)
            run_recipe(job, 768, 15, 1, mill);
        assert(word(job, 0x28) == 896 && !word(job, 0x2c) && job[0x35] == start);
        const u16 beer[] = {5, 10}, rum[] = {24, 3};
        set16(job, 0x28, 0);
        set16(job, 0x2c, 256);
        run_recipe(job, 512, 10, 2, beer);
        assert(!word(job, 0x28) && word(job, 0x2c) == 256 && job[0x35] == start);
        set16(job, 0x2e, 512);
        for (int i = 0; i < 60; i++)
            run_recipe(job, 512, 10, 2, beer);
        assert(word(job, 0x28) == 512 && !word(job, 0x2c) && !word(job, 0x2e) &&
               job[0x35] == start);
        set16(job, 0x28, 0);
        set16(job, 0x2c, 1024);
        run_recipe(job, 512, 12, 2, rum);
        assert(!word(job, 0x28) && word(job, 0x2c) == 1024 && job[0x35] == start);
        set16(job, 0x2e, 128);
        for (int i = 0; i < 60; i++)
            run_recipe(job, 512, 12, 2, rum);
        assert(word(job, 0x28) == 512 && !word(job, 0x2c) && !word(job, 0x2e) &&
               job[0x35] == start);
    }
}
static void test_production_rates(void) {
    FlowRates r;
    char buf[24];
    assert(production_rates(&r, 1035, 512, 0, 9, 18, 0));
    assert(r.in[0].good == WOOD && r.in[0].rate == 4000 && !r.in[1].good);
    assert(r.out[0].good == CHARCOAL && r.out[0].rate == 2000);
    assert(production_rates(&r, 1034, 2048, 0, 36, 36, 9));
    assert(r.in[1].good == CHARCOAL && r.in[1].rate == 2000);
    assert(r.out[0].good == IRON && r.out[0].rate == 8000);
    assert(production_rates(&r, 1037, 512, 0, 10, 5, 5));
    assert(r.in[0].good == IRON && r.in[0].rate == 1000);
    assert(r.in[1].good == CHARCOAL && r.in[1].rate == 1000);
    assert(r.out[0].good == 46 && r.out[0].rate == 2000);
    format_rate(buf, r.in[1].rate, 0);
    assert(!strcmp(buf, "1:00"));
    assert(production_rates(&r, 1041, 512, 0, 12, 12, 3));
    assert(r.out[0].good == CHEESE_WHEEL && r.out[0].rate == 2000);
    assert(r.in[0].good == FRESH_MILK && r.in[0].rate == 2000);
    assert(r.in[1].good == SALT && r.in[1].rate == 500);
    format_rate(buf, r.in[1].rate, 0);
    assert(!strcmp(buf, "2:00"));
    assert(production_rates(&r, 1042, 128, 0, 4, 4, 1));
    format_rate(buf, r.in[1].rate, 0);
    assert(!strcmp(buf, "8:00") && r.out[0].rate == 500);
    assert(production_rates(&r, 1043, 0, 0, 0, 0, 0));
    assert(r.in[0].rate == 500 && r.out[0].rate == 250 && r.out[1].rate == 125);
    assert(production_rates(&r, 811, 512, 0, 0, 0, 0));
    assert(r.out[0].good == GRAIN && r.out[0].rate == 2000);
    assert(r.out[1].good == STRAW && r.out[1].rate == 1000 && !r.in[0].good);
    assert(production_rates(&r, 1048, 512, 0, 10, 15, 0));
    assert(r.in[0].good == WOOD && r.in[0].rate == 3000 && r.out[0].good == PLANKS);
    assert(production_rates(&r, 1049, 512, 0, 12, 12, 3));
    assert(r.in[0].good == PLANKS && r.in[0].rate == 2000 && r.out[0].good == BARRELS);
    assert(r.in[1].good == NAILS && r.in[1].rate == 500);
    assert(production_rates(&r, 1013, 512, 0, 12, 24, 3));
    assert(r.out[0].good == RUM && r.out[0].rate == 2000);
    assert(r.in[0].good == 10 && r.in[0].rate == 4000);
    assert(r.in[1].good == BARRELS && r.in[1].rate == 500);
    assert(production_rates(&r, 1014, 512, 0, 10, 5, 10));
    assert(r.in[2].good == BARRELS && r.in[2].rate == 500);
    assert(r.out[0].good == BEER && r.out[0].rate == 2000);
    assert(r.in[0].good == 17 && r.in[0].rate == 1000);
    assert(r.in[1].good == GRAIN && r.in[1].rate == 2000);
    assert(production_rates(&r, 825, 256, 0, 9, 29, 0));
    assert(!r.in[0].good && r.out[0].good == CARROTS && r.out[0].rate == 1000);
    assert(r.out[1].good == CABBAGE && r.out[1].rate == 500);
    assert(r.out[2].good == ONIONS && r.out[2].rate == 250);
    assert(production_rates(&r, 826, 512, 0, 6, 39, 0));
    assert(r.out[1].good == PEARS && r.out[1].rate == 1000 && !r.out[2].good);
    format_rate(buf, r.out[1].rate, 0);
    assert(!strcmp(buf, "1:00"));
    format_rate(buf, 250, 1);
    assert(!strcmp(buf, "3:12"));
    format_rate(buf, 125, 1);
    assert(!strcmp(buf, "6:24"));
    format_rate(buf, 0, 0);
    assert(!*buf);
    assert(progress_frame(256) == 0 && progress_frame(384) == 22 && progress_frame(255) == 44);
    assert(production_rates(&r, 1018, 768, 0, 15, 20, 0));
    assert(r.out[1].good == HIDES && r.out[1].rate == 750);
    assert(r.out[2].good == TALLOW && r.out[2].rate == 375);
    assert(production_rates(&r, 1002, 768, 0, 15, 20, 0));
    assert(r.in[0].good == GRAIN && r.in[0].rate == 4000);
    assert(production_rates(&r, 1036, 384, 384, 7, 7, 7));
    assert(r.out[0].rate == 1500 && r.out[1].rate == 1500);
    assert(r.in[0].rate == 1500 && r.in[1].rate == 1500);
    assert(production_rates(&r, 827, 512, 0, 10, 60, 0));
    assert(r.in[0].good == STRAW && r.in[0].rate == 500 && !r.out[1].good);
    assert(!production_rates(&r, 1041, 0, 0, 0, 0, 0));
    assert(!production_rates(&r, 65535, 1000, 0, 1, 0, 0));
    for (u32 i = 0; i < sizeof(bills) / sizeof(*bills); i++) {
        if (!production_rates(&r, i, 65535, 65535, 1, 65535, 65535))
            continue;
        u32 count = 0;
        for (u32 j = 0; j < 6; j++) {
            Item item = j < 3 ? r.in[j] : r.out[j - 3];
            if (!item.good)
                continue;
            count++;
            assert(item.good < STOCK_END && good_names[item.good]);
            format_rate(buf, item.rate, 0);
            assert(strlen(buf) <= 7);
        }
        assert(count <= 4);
    }
}

static void worker_feed(void) {
    home(0);
    _Alignas(8) u8 job[0x50] = {0};
    *(void **)(job + 0x18) = city;
    job[0x34] = 1;
    *stock(city, GRAIN) = 1024;
    set16(job, 0xe, 65500);
    set16(job, 0x2c, 512);
    for (u32 t = 1; t <= 60; t++) {
        u16 stamp = (u16)(65500 + t * 500);
        assert(coop_step(job, stamp));
        assert(!coop_step(job, stamp));
        if (t != 60)
            assert(!word(job, 0x28));
    }
    assert(word(job, 0x2c) == 384 && word(job, 0x28) == 64 && word(job, 0x2e) == 32);
    assert(coop_efficiency(job) == 100);
    assert(!offer(job, FLOUR) && !collect_coop(job, FLOUR, 256));
    set16(job, 0x2a, 64);
    assert(!offer(job, FRESH_EGGS) && !offer(job, POULTRY));
    set16(job, 0x2a, 0);
    assert(collect_coop(job, FRESH_EGGS, 512) == 64 && collect_coop(job, POULTRY, 15) == 15);
    assert(!*stock(city, FRESH_EGGS) && !*stock(city, POULTRY));
    set16(job, 0x30, 59);
    job[0x34] = 0;
    assert(!coop_step(job, 30464));
    assert(word(job, 0x2c) == 384);
    job[0x34] = 1;
    set16(job, 0x28, COOP_LIMIT);
    set16(job, 0x2e, COOP_LIMIT);
    assert(!coop_step(job, 30964));
    set16(job, 0x2e, COOP_LIMIT - 3);
    *(void **)(job + 0x38) = job;
    assert(!coop_step(job, 31464));
    assert(coop_efficiency(job) < 98);
    assert(word(job, 0x2c) == 372 && word(job, 0x2e) == COOP_LIMIT);
    assert(*stock(city, GRAIN) == 1024);
}

static void agriculture(void) {
    home(0);
    _Alignas(8) u8 job[0x60] = {0};
    *(void **)(job + 0x18) = city;
    produce_lots(job, 811, 512);
    assert(take_lots(job, 811, STRAW, 256) == 256);
    assert(!*stock(city, STRAW));
    *lots(job, 811) = 0;
    job[0x34] = 1;
    set16(job, 0x2c, 256);
    set16(job, 0x30, (32 << 6) + 59);
    assert(coop_step(job, 500));
    assert(!straw_bin(job) && word(job, 0x2c) == 128);
    assert(word(job, 0x28) == 80 && word(job, 0x2e) == 40);
    assert(coop_efficiency(job) == 100);
    set16(job, 0x2c, 0);
    set16(job, 0x30, 59);
    assert(coop_step(job, 1000));
    assert(coop_efficiency(job) == 75);
    for (unsigned i = 0; i < 20; i++)
        coop_sample(job, 0, 96);
    assert(!coop_efficiency(job));
    memset(job + 0x28, 0, 0x30);
    *stock(city, BEER) = *stock(city, RUM) = 256;
    assert(!drink_order(job, 0));
    assert(drink_order(job, BIT(10)) == BEER);
    assert(!tavern_stock(job, TAVERN));
    assert(tavern_deliver(job, BEER, 256) == 256);
    assert(drink_order(job, BIT(10) | BIT(12)) == RUM);
    assert(tavern_deliver(job, RUM, 384) == 384);
    assert(tavern_deliver(job, SPIRITS, 256) == 256);
    assert(!tavern_deliver(job, STRAW, 256));
    u16 record[5];
    tavern_save(job, record);
    assert(serve_round(job, 30, 0) == 30 && tavern_input(job, SPIRITS) == 226);
    assert(serve_round(job, 30, 1) == 30 && tavern_input(job, BEER) == 241);
    assert(serve_round(job, 30, 3) == 30 && tavern_input(job, RUM) == 374);
    assert(serve_round(job, 1000, 0) == 806 && !tavern_stock(job, TAVERN));
    tavern_load(job, record);
    assert(tavern_stock(job, TAVERN) == 896 && tavern_input(job, RUM) == 384);
    assert(tavern_input(job, BEER) == 256 && tavern_input(job, 0) == 256);
    record[0] = 0;
    tavern_load(job, record);
    assert(tavern_stock(job, TAVERN) == 256);
}
static int placements, previews, site_blocked;
static u32 expected_site = 1043;
static iptr preview_ai(void *o, uptr placement, uptr flags, uptr extra) {
    Site *p = (Site *)placement;
    assert(o == city && p->id == expected_site && !extra);
    assert(!flags || flags == BIT(24));
    previews++;
    if (site_blocked || p->x != 8 || p->y != 8)
        return 0;
    p->quality = 100;
    return 1;
}
static iptr build_ai(void *o, uptr placement, uptr seat, uptr flags) {
    Site *p = (Site *)placement;
    assert(o == city && p->id == expected_site && seat == 1 && !flags && p->quality == 100);
    placements++;
    return 1;
}
static iptr ai_gate(void *o, uptr property, uptr output, uptr unused) {
    assert(o == city && property == 0x21 && !unused);
    ((u64 *)output)[1] = BIT(3);
    return 1;
}
static iptr ai_profile(void *o, uptr a, uptr b, uptr c) {
    assert(o == city && !a && !b && !c);
    return (iptr)city;
}
static iptr gold_balance(void *, uptr, uptr, uptr);
static void rivals(void) {
    void *pair[2] = {0};
    assert(town_list(NULL, NULL, 2) && town_list(pair, pair + 2, 2));
    assert(!town_list(NULL, pair, 2) && !town_list(pair + 1, pair, 2));
    assert(!town_list(pair, pair + 2, 1));
    assert(!town_list(pair, (void **)((u8 *)pair + 1), 2));
    home(1);
    *stock(city, WOOD) = 40 * 256;
    assert(next_industry(city, BIT(5), 0) == 1048);
    defer_workshop(city, 1048);
    assert(next_industry(city, BIT(5), 0) == 1054);
    defer_workshop(city, 1054);
    assert(next_industry(city, BIT(5), 0) == 1048);
    for (u32 j = 0; j < INDUSTRIES; j++) {
        const Industry *i = industries + j;
        home(1);
        *stock(city, i->raw) = i->minimum * 256;
        if (i->other)
            *stock(city, i->other) = i->second * 256;
        if (third_input(i->id)) {
            assert(next_industry(city, BIT(i->gate), 0) != i->id);
            *stock(city, third_input(i->id)) = 256;
        }
        assert(!next_industry(city, 0, 0));
        assert(next_industry(city, BIT(i->gate), 0) == i->id);
        assert(next_industry(city, BIT(i->gate), has_industry(i->id)) != i->id);
        *stock(city, i->result) = 512;
        if (i->id == 1057) {
            assert(next_industry(city, BIT(7), 0) == 1057);
            *stock(city, CUT_STONE) = 4 * 256;
        }
        assert(next_industry(city, BIT(i->gate), 0) != i->id);
    }
    home(0);
    Method methods[48] = {[0x40 / 8] = ai_profile,
                          [0x98 / 8] = ai_gate,
                          [0x148 / 8] = preview_ai,
                          [0x160 / 8] = build_ai,
                          [0x88 / 8] = product};
    _Alignas(8) u8 island[32] = {0}, hub[64] = {0};
    u64 tiles[16 * 16] = {0};
    _Alignas(8) u32 player[4] = {0, 0, 0, 5000};
    methods[0xc8 / 8] = gold_balance;
    *(Method **)player = methods;
    Stand def = {methods, {1301, 0}, 0};
    void *hubs[] = {hub};
    *(Method **)city = methods;
    *(void **)(city + 0x20) = island;
    *(void **)(city + 0x28) = player;
    *(void ***)(city + 0x310) = hubs;
    *(void ***)(city + 0x318) = hubs + 1;
    *(void **)(hub + 0x18) = city;
    *(void **)(hub + 0x20) = &def;
    *(void **)(island + 16) = tiles;
    set16(hub, 10, 7);
    set16(hub, 12, 7);
    set16(island, 12, 16);
    set16(island, 14, 16);
    *stock(city, GRAIN) = *stock(city, 41) = *stock(city, WOOD) = 24 * 256;
    tiles[9 + 16 * 10] = 2522;
    for (u32 i = 0; i < 32; i++)
        if (i < 1 || i > 3) {
            player[2] = i;
            plan_agriculture(city);
        }
    assert(!previews && !placements);
    player[2] = 1;
    tiles[9 + 16 * 10] = 0;
    plan_agriculture(city);
    assert(!previews && !placements);
    tiles[9 + 16 * 10] = 2502;
    /* One road tile reaching the coast still stranded a full coop. */
    tiles[10 + 16 * 10] = 1302;
    plan_agriculture(city);
    assert(!previews && !placements);
    tiles[10 + 16 * 10] = 1301;
    site_blocked = 1;
    plan_agriculture(city);
    assert(previews && !placements);
    site_blocked = 0;
    plan_agriculture(city);
    assert(placements == 1);
    tiles[9 + 16 * 10] = tiles[10 + 16 * 10] = 0;
    tiles[8 + 16 * 9] = 2502;
    tiles[9 + 16 * 9] = 1301;
    setup_market(ANIMAL_COUNTER);
    set16(market, 10, 7);
    set16(market, 12, 7);
    void *shops[] = {0, market};
    *(void ***)(city + 0x220) = shops;
    *(void ***)(city + 0x228) = shops + 2;
    expected_site = PRODUCE_STAND;
    plan_agriculture(city);
    assert(placements == 2);
    setup_market(PRODUCE_COUNTER);
    expected_site = MEAT_STAND;
    *stock(city, GRAIN) = 0;
    *stock(city, WOOD) = 256;
    plan_agriculture(city);
    assert(placements == 3);
    _Alignas(8) u8 meat[64] = {0};
    Stand meat_type = {methods, {MEAT_STAND, 0}, 0};
    *(void **)(meat + 0x18) = city;
    *(void **)(meat + 0x20) = &meat_type;
    shops[0] = meat;
    plan_agriculture(city);
    assert(placements == 3);
    *(void ***)(city + 0x2b0) = hubs;
    *(void ***)(city + 0x2b8) = hubs + 1;
    assert(!pioneer_service(city, 1, BIT(1)));
    assert(pioneer_service(city, 1, BIT(2)) && placements == 3);
    *stock(city, WOOD) = 10 * 256;
    expected_site = 1335;
    assert(pioneer_service(city, 1, BIT(2)) && placements == 4);
    Stand tavern = {methods, {1335, 0}, 0};
    *(void **)(hub + 0x20) = &tavern;
    *(void ***)(city + 0x250) = hubs;
    *(void ***)(city + 0x258) = hubs + 1;
    assert(!pioneer_service(city, 1, BIT(2)));
    expected_site = 1320;
    assert(pioneer_service(city, 1, BIT(2) | BIT(3)) && placements == 5);

    _Alignas(8) u8 residence[96] = {0};
    *(void **)(residence + 0x18) = city;
    void *homes[] = {residence, 0};
    *(void ***)(city + 0x2b0) = homes;
    *(void ***)(city + 0x2b8) = homes + 2;
    Stand farm = {methods, {809, 0}, 0};
    *(void **)(hub + 0x20) = &farm;
    void *sites[] = {hub, 0, hub, hub};
    *(void ***)(city + 0x2e0) = sites;
    *(void ***)(city + 0x2e8) = sites + 4;
    for (u32 seat = 0; seat < 10; seat++) {
        player[2] = seat;
        assert(farm_budget_full(city, 809) == (seat >= 1 && seat <= 3));
        assert(!farm_budget_full(city, 708) && !farm_budget_full(city, 805));
    }
    player[2] = 2;
    set16(residence, 0x50, 100 * 64 - 1);
    assert(farm_budget_full(city, 809));
    set16(residence, 0x50, 100 * 64);
    assert(!farm_budget_full(city, 809));
    farm.goods[0] = 805;
    assert(farm_budget_full(city, 805));
    sites[0] = 0;
    assert(!farm_budget_full(city, 805));
    farm.goods[0] = 1042;
    sites[2] = 0;
    assert(farm_budget_full(city, 1042));
    set16(residence, 0x50, 300 * 64);
    assert(!farm_budget_full(city, 1042));
    expected_site = 501;
    set16(meat, 10, 7);
    set16(meat, 12, 7);
    for (int y = 8; y < 12; y++)
        for (int x = 8; x < 12; x++)
            tiles[x + y * 16] = 1;
    tiles[9 + 7 * 16] = 2502;
    tiles[11 + 11 * 16] = 809;
    assert(!housing(city, 1, 38));
    tiles[11 + 11 * 16] = 1;
    set16(residence, 0x50, 6 * 64);
    assert(!housing(city, 1, 38));
    set16(residence, 0x50, 8 * 64);
    assert(!housing(city, 1, 1));
    assert(housing(city, 1, 16) && placements == 6);
    tiles[6 + 7 * 16] = 1301;
    tiles[7 + 7 * 16] = 2502;
    assert(!cart_path(island, 9, 8, 1, 1, 1));
    assert(!cart_path(island, 8, 8, 3, 3, 0));
    tiles[8 + 7 * 16] = 2502;
    assert(cart_path(island, 9, 8, 1, 1, 1));
    assert(cart_path(island, 8, 8, 3, 3, 0));
    /* Both centre lanes of a four-wide yard are valid. */
    assert(cart_path(island, 8, 8, 4, 3, 0));
    tiles[9 + 7 * 16] = 0;
    assert(!cart_path(island, 8, 8, 4, 3, 0));
    tiles[9 + 7 * 16] = 2502;
    tiles[10 + 7 * 16] = 2502;
    assert(cart_path(island, 8, 8, 4, 3, 0));
    tiles[10 + 7 * 16] = 0;
    for (u32 type = 1301; type <= 1306; type++) {
        tiles[6 + 7 * 16] = type;
        assert(cart_path(island, 9, 8, 1, 1, 1) == (type & 1));
        assert(cart_path(island, 8, 8, 3, 3, 0) == (type & 1));
    }
    tiles[6 + 7 * 16] = 1301;
    tiles[8 + 7 * 16] = 809;
    assert(!cart_path(island, 9, 8, 1, 1, 1));
    assert(!cart_path(island, 0, 0, 1, 1, 1));
    /* A staffed town budgets for its missing school before a church.
       Repeated planner calls must not duplicate a service. */
    _Alignas(8) u32 council[4] = {0, 0, 1, 2000};
    *(Method **)council = methods;
    methods[0xc8 / 8] = gold_balance;
    *(void **)(city + 0x28) = council;
    Stand amenities[] = {{methods, {1335, 0}, 0}, {methods, {1320, 0}, 0},
                         {methods, {1346, 0}, 0}, {methods, {1325, 0}, 0}};
    _Alignas(8) u8 facilities[4][64] = {0};
    void *list[4];
    for (u32 j = 0; j < 4; j++) {
        list[j] = facilities[j];
        *(void **)(facilities[j] + 0x18) = city;
        *(void **)(facilities[j] + 0x20) = &amenities[j];
    }
    *(void ***)(city + 0x250) = list;
    *(void ***)(city + 0x258) = list + 2;
    *stock(city, BRICKS) = *stock(city, TOOLS) = *stock(city, WOOD) = 24 * 256;
    set16(residence, 10, 7);
    set16(residence, 12, 7);
    assert(!pioneer_service(city, 1, 1023));
    council[3] = 5000;
    expected_site = 1346;
    assert(pioneer_service(city, 1, 1023) && placements == 7);
    *(void ***)(city + 0x258) = list + 3;
    assert(!pioneer_service(city, 1, 511));
    expected_site = 1325;
    assert(!pioneer_service(city, 1, 1023));
    *stock(city, CUT_STONE) = 4 * 256;
    assert(!pioneer_service(city, 1, 1023));
    *stock(city, GLASS) = 2 * 256;
    assert(pioneer_service(city, 1, 1023) && placements == 8);
    *(void ***)(city + 0x258) = list + 4;
    assert(!pioneer_service(city, 1, 1023));
    /* Sources at the other end of the road must not keep an isolated
       counter alive. Check the five-road-tile boundary on a bent road. */
    memset(tiles, 0, sizeof(tiles));
    for (int j = 0; j < 4; j++)
        tiles[8 + j + 16 * 9] = 2502;
    tiles[11 + 16 * 10] = 2502;
    tiles[11 + 16 * 11] = 1301;
    assert(cart_path(island, 8, 8, 1, 1, 1));
    tiles[11 + 16 * 11] = 2502;
    tiles[11 + 16 * 12] = 1301;
    assert(!cart_path(island, 8, 8, 1, 1, 1));

    /* Five roads to the hall, then six. The special limit follows the
       recipe and still applies when the smokehouse becomes a 3x3. */
    for (unsigned id = 1040; id <= 1043; ++id) {
        Lot lot = lot_for(id, 0);
        tiles[11 + 16 * 11] = 1301;
        assert(site_route(island, 7, 9-lot.height, id, lot));
        tiles[11 + 16 * 11] = 2502;
        assert(site_route(island, 7, 9-lot.height, id, lot) == (id == 1041));
    }
    const unsigned yards[] = {1043,1042,1048,1052,1054,1055,1056,1058};
    for (unsigned i = 0; i < sizeof(yards)/sizeof(*yards); ++i) {
        for (unsigned d = 0; d < 4; ++d) {
            unsigned id = yards[i];
            Lot lot = lot_for(id, d);
            Lot next = lot_for(id, d+1);
            assert(lot.width == next.height && lot.height == next.width);
            for (int side = 0; side < 4; ++side) {
                memset(tiles, 0, sizeof(tiles));
                int x = side == 0 ? -1 : side == 1 ? lot.width : lot.width/2;
                int y = side == 2 ? -1 : side == 3 ? lot.height : lot.height/2;
                int road_tile = 5+x+16*(5+y);
                tiles[road_tile] = 2502;
                assert(!site_route(island, 5, 5, id, lot));
                tiles[road_tile + (int[]){-1,1,-16,16}[side]] = 1301;
                assert(site_route(island, 5, 5, id, lot));
            }
        }
    }
    memset(tiles, 0, sizeof(tiles));
    for (int j = 0; j < 4; j++)
        tiles[8 + j + 16 * 9] = 2502;
    tiles[11 + 16 * 10] = tiles[11 + 16 * 11] = 2502;
    tiles[11 + 16 * 12] = 1301;
    /* Real household records, one distant animal counter and an empty
       diet. A paid site is proposed only with local goods to sell. */
    set16(house, 10, 6);
    set16(house, 12, 6);
    void *block[] = {house, house, house};
    *(void ***)(city + 0x2b0) = block;
    *(void ***)(city + 0x2b8) = block + 3;
    expected_site = MEAT_STAND;
    assert(!serve_outskirts(city, 1, 7, 5000));
    *stock(city, GAME) = 6 * 256;
    assert(!serve_outskirts(city, 1, 7, 5000));
    set16(meat, 10, 0);
    set16(meat, 12, 0);
    assert(!serve_outskirts(city, 1, 7, 999));
    assert(!serve_outskirts(city, 1, 3, 5000));
    assert(serve_outskirts(city, 1, 7, 5000) && placements == 9);
    give(FISH, 2048);
    assert(!serve_outskirts(city, 1, 7, 5000));
    give(FISH, 0);
    shops[1] = meat;
    assert(!serve_outskirts(city, 1, 7, 5000));

    /* A stocked tobacco/spice counter needs a legal street tile.
       An existing counter must suppress any duplicate purchase. */
    expected_site = 1315;
    set16(meat, 10, 7);
    set16(meat, 12, 7);
    site_blocked = 1;
    assert(!market_shop(city, 1, 1315) && placements == 9);
    site_blocked = 0;
    assert(market_shop(city, 1, 1315) && placements == 10);
    Stand luxury = {methods, {1315, 0}, 0};
    *(void **)(market + 0x20) = &luxury;
    shops[1] = market;
    assert(!market_shop(city, 1, 1315) && placements == 10);
    setup_market(PRODUCE_COUNTER);

    /* Leave sites and upgrade commands alone when a human owns the town. */
    *(void **)(hub + 0x20) = &def;
    void *districts[] = {hub, hub, hub, NULL, hub, hub, hub, hub, hub, hub};
    *(void ***)(city + 0x310) = districts;
    *(void ***)(city + 0x318) = districts + 6;
    *(u32 *)(city + 0x748) = 300;
    assert(!defer_expansion(city, 1301));
    *(void ***)(city + 0x318) = districts + 7;
    council[3] = 9000;
    *stock(city, BRICKS) = 20 * 256 - 1;
    assert(defer_expansion(city, 1301));
    (*stock(city, BRICKS))++;
    assert(!defer_expansion(city, 1301));
    council[3] = 5000;
    *(void ***)(city + 0x318) = districts + 10;
    assert(defer_expansion(city, 1301));
    assert(!defer_expansion(city, 1302) && !defer_expansion(city, 1303));
    council[2] = 0;
    assert(!defer_expansion(city, 1301));
    council[2] = 1;
    *(u32 *)(city + 0x750) = 300 * 7;
    assert(!defer_expansion(city, 1301));
    *(u32 *)(city + 0x750) = 0;
    council[3] = 12000;
    assert(!defer_expansion(city, 1301));
    council[3] = 3900;
    assert(defer_expansion(city, 1301));
    home(0);
}
static u32 plot_count, farm_commands, field_commands;
static int accept_farm;
static _Alignas(8) u8 purchased[64];
static iptr preview_crop(void *o, uptr s, uptr mode, uptr extra) {
    Site *p = (Site *)s;
    assert(o == city && (!mode || mode == BIT(24)) && !extra);
    if (p->id == 825)
        return 1;
    assert(p->id == 760);
    if (!mode)
        plot_count++;
    return plot_count <= 7 || !site_blocked;
}
static iptr build_crop(void *o, uptr s, uptr seat, uptr extra) {
    Site *p = (Site *)s;
    assert(o == city && seat == 1 && !extra);
    if (p->id == 825) {
        farm_commands++;
        if (accept_farm) {
            static void *built[] = {NULL, purchased};
            *(void ***)(city + 0x2e0) = built;
            *(void ***)(city + 0x2e8) = built + 2;
        }
        return accept_farm;
    }
    assert(p->id == 760 && accept_farm);
    assert(p->x < 5 || p->y < 5 || p->x >= 8 || p->y >= 8);
    field_commands++;
    return 1;
}
static void growing_food(void) {
    home(0);
    Method methods[48] = {
        [0x148 / 8] = preview_crop, [0x160 / 8] = build_crop, [0x88 / 8] = product};
    _Alignas(8) u8 island[32] = {0};
    u64 tiles[16 * 16] = {0};
    Stand def = {methods, {825, 0}, 0};
    *(Method **)city = methods;
    *(void **)(city + 0x20) = island;
    *(void **)(purchased + 0x18) = city;
    *(void **)(purchased + 0x20) = &def;
    *(void **)(island + 16) = tiles;
    set16(island, 12, 16);
    set16(island, 14, 16);
    tiles[6 + 16 * 4] = 2502;
    tiles[7 + 16 * 4] = 1301;
    set16(purchased, 10, 5);
    set16(purchased, 12, 5);
    site_blocked = 1;
    assert(!industry_site(city, 825, 5, 5, 1) && !farm_commands && !field_commands);
    site_blocked = 0;
    industry_site(city, 825, 5, 5, 1);
    assert(farm_commands == 1 && !field_commands && !accounts(city)->garden_wait);
    assert(!next_farm(city, BIT(1), 0, 0));
    accept_farm = 1;
    industry_site(city, 825, 5, 5, 1);
    assert(farm_commands == 2 && field_commands == 16);
    assert(accounts(city)->garden_wait && !next_farm(city, BIT(1) | BIT(4), 0, 0));
    assert(!next_farm(city, BIT(0), 0, 0));
    accounts(city)->garden_wait = 0;
    assert(next_farm(city, BIT(0), 0, 0) == 809);
    assert(next_farm(city, BIT(1) | BIT(4), 0, 0) == 825);
    home(0);
}

static u64 beds_map[16 * 16];
static u32 planted;
static iptr preview_bed(void *o, uptr s, uptr mode, uptr extra) {
    Site *p = (Site *)s;
    assert(o == city && p->id == 708 && p->x < 16 && p->y < 16 && !extra);
    assert(mode == 0 || mode == BIT(24));
    assert(beds_map[p->y * 16 + p->x] == 68);
    return !(mode && p->x == 4);
}
static iptr buy_bed(void *o, uptr s, uptr seat, uptr extra) {
    Site *p = (Site *)s;
    assert(o == city && p->id == 708 && seat == 1 && !extra && p->x != 4);
    beds_map[p->y * 16 + p->x] = 708;
    planted++;
    return 1;
}
static void mixed_farm(void) {
    home(0);
    Method methods[48] = {[0x148 / 8] = preview_bed, [0x160 / 8] = buy_bed};
    _Alignas(8) u8 island[32] = {0};
    *(Method **)city = methods;
    *(void **)(city + 0x20) = island;
    *(void **)(island + 16) = beds_map;
    set16(island, 12, 16);
    set16(island, 14, 16);
    for (int i = 0; i < 256; i++)
        beds_map[i] = 68;
    beds_map[6 * 16 + 7] = 2522;
    beds_map[3 * 16 + 6] = 709;
    beds_map[4 * 16 + 5] = 801;
    assert(plant_potatoes(city, 1, 5, 5) && planted == 13);
    assert(!plant_potatoes(city, 1, 5, 5) && planted == 13);
    assert(plot_at(island, 7, 6) == 2522 && plot_at(island, 5, 4) == 801);
    assert(!plot_at(island, 16, 1) && !plot_at(island, -1, 0));
    home(0);
}

static void livestock(void) {
    home(0);
    _Alignas(8) u8 job[0x60] = {0};
    *(void **)(job + 0x18) = city;
    *stock(city, STRAW) = 512;
    *stock(city, GRAIN) = 5 * 256;
    supply_herd(job, 827, city);
    assert(*stock(city, STRAW) == 512);
    job[0x32] = 1;
    supply_herd(job, 827, city + 8);
    assert(*stock(city, STRAW) == 512);
    supply_herd(job, 827, city);
    assert(*stock(city, STRAW) == 256 && word(job, 0x34) == 8 * 128);
    herd_bonus(job, 827, 4, 0);
    assert(word(job, 0x34) == 8 * 128 && !word(job, 0x28));
    herd_bonus(job, 827, 8, 1024);
    assert(!word(job, 0x34) && word(job, 0x28) == 256);
    set16(job, 0x28, 0);
    *stock(city, STRAW) = 512;
    supply_herd(job, 820, city);
    assert(fodder(word(job, 0x34)) == 4 && !bedding(word(job, 0x34)));
    supply_herd(job, 820, city);
    assert(fodder(word(job, 0x34)) == 4 && bedding(word(job, 0x34)) == 4);
    for (u32 j = 0; j < 4; j++) {
        produce_lots(job, 820, 128);
        herd_bonus(job, 820, 1, 1024);
    }
    assert(word(job, 0x28) == 128 && local_yield(job, 820, FRESH_MILK) == 160);
    assert(!*stock(city, FRESH_MILK) && !*stock(city, CATTLE));
    assert(*stock(city, STRAW) == 256 && *stock(city, GRAIN) == 4 * 256);
    supply_herd(job, 820, city);
    assert(!fodder(word(job, 0x34)) && !bedding(word(job, 0x34)));
}

static iptr update_order(void *o, uptr mode, uptr good, uptr slot) {
    assert(o == city && mode <= 1 && valid_cargo_id(good) && (slot == 255 || slot < (mode ? SELL_SLOTS : BUY_SLOTS)));
    return 0;
}
static iptr gold_balance(void *o, uptr a, uptr b, uptr c) {
    return ((u32 *)o)[3];
}
static void rival_freight(void) {
    home(1);
    Method table[50] = {[0x120 / 8] = update_order, [0xc8 / 8] = gold_balance};
    _Alignas(8) u32 owner[4] = {0, 0, 1, 2000};
    *(Method **)owner = *(Method **)city = table;
    *(void **)(city + 0x28) = owner;
    city[0x118] = 4;
    city[0x1a8] = 4;
    *stock(city, FISH) = 5 * 256;
    *stock(city, BREAD) = 3 * 256;
    accounts(city)->previous[2] = 256;
    assert(rival_floor(city, FISH) == 3 * 256);
    assert(rival_floor(city, BREAD) == 256);
    assert(rival_floor(city, BRICKS) == 24 * 256);
    Quote bid = {40, FISH, 15 * 256};
    assert(import_target(city, &bid) == 7 * 256);
    *stock(city, GAME) = 3 * 256;
    assert(import_target(city, &bid) == 5 * 256);
    *stock(city, GAME) = *stock(city, FISH) = 0;
    owner[3] = 740;
    assert(import_target(city, &bid) == 3 * 256);
    bid.good = SPICES;
    assert(!import_target(city, &bid));
    owner[2] = 7;
    assert(import_target(city, &bid) == bid.target);
    owner[2] = 2;
    owner[3] = 2000;
    assert(import_target(city, &bid) == 3 * 256);
    Quote *salt = port_entry(city, 0, 0);
    *salt = (Quote){26, SALT, 8 * 256};
    manage_imports(city);
    assert(salt->price == 43 && salt->target == 8 * 256);

    /* A large perishable surplus wins over dry stores. Fresh fish
       cannot be offered at the same time as a bid for that fish. */
    *stock(city, FISH) = 40 * 256;
    *stock(city, WOOD) = 49 * 256;
    *port_entry(city, 0, 1) = (Quote){38, FISH, 8 * 256};
    Quote *slot = port_entry(city, 1, 0);
    plan_surplus(city);
    assert(slot->good == WOOD && accounts(city)->offer);
    *port_entry(city, 0, 1) = (Quote){0};
    plan_surplus(city);
    assert(slot->good == FISH && slot->price == 33);
    assert(slot->target == 12 * 256);
    *stock(city, WOOD) = 0;
    *stock(city, FISH) = 15 * 256;
    plan_surplus(city);
    assert(slot->good == FISH && slot->price == 36);
    *stock(city, FISH) = 13 * 256;
    plan_surplus(city);
    assert(!slot->good && !accounts(city)->offer);
    *stock(city, SALTED_FISH) = 10 * 256;
    plan_surplus(city);
    assert(slot->good == SALTED_FISH);
    *slot = (Quote){0};
    manage_imports(city);
    assert(slot->good == SALTED_FISH);
    u32 offer = accounts(city)->offer;
    accounts(city)->candidate = 15;
    accounts(city)->turn = 2;
    assert(accounts(city)->offer == offer);
    /* An edit transfers ownership of the slot back to CompLogic. */
    slot->price++;
    *stock(city, SALTED_FISH) = 0;
    plan_surplus(city);
    assert(slot->good == SALTED_FISH && slot->price == 63 && !accounts(city)->offer);
    assert(!port_entry(city, 1, 1)->good);
    assert(owner[3] == 2000 && *stock(city, FISH) == 13 * 256);
    static Method defs[] = {[0x88 / 8] = product, [0x160 / 8] = product};
    Stand def = {defs, {1335, 0}, 0};
    _Alignas(8) u8 job[72] = {0};
    void *list[] = {job};
    *(void **)(job + 0x18) = city;
    *(void **)(job + 0x20) = &def;
    *(void ***)(city + 0x250) = list;
    *(void ***)(city + 0x258) = list + 1;
    assert(taverns_dry(city));
    for (u32 j = 0; j < 3; j++) {
        *drink_bin(job, drinks[j]) = 1;
        assert(!taverns_dry(city));
        *drink_bin(job, drinks[j]) = 0;
        *stock(city, drinks[j]) = 256;
        assert(!taverns_dry(city));
        *stock(city, drinks[j]) = 0;
    }
    *(void **)(job + 0x18) = NULL;
    assert(!taverns_dry(city));
    *(void **)(job + 0x18) = city;
    *stock(city, PLANKS) = 4 * 256;
    assert(output_satisfied(job, 1048));
    *stock(city, WOOD) = 16 * 256;
    assert(!output_satisfied(job, 1048));
    *stock(city, PLANKS) = 24 * 256;
    assert(output_satisfied(job, 1048));
    assert(output_satisfied(job, 1051));
    *stock(city, IRON) = 4 * 256;
    assert(!output_satisfied(job, 1051));
    *stock(city, CHARCOAL) = 20 * 256;
    assert(output_satisfied(job, 1035));
    *stock(city, BARRELS) = 2 * 256;
    assert(output_satisfied(job, 1049));
    *stock(city, NAILS) = 4 * 256;
    assert(!output_satisfied(job, 1049));
    assert(output_satisfied(job, 1041) && output_satisfied(job, 1044));
    *stock(city, SALT) = 512;
    assert(!output_satisfied(job, 1041) && !output_satisfied(job, 1044));
    owner[2] = 7;
    def.goods[0] = CHARCOAL;
    assert(!output_satisfied(job, 1048) && !output_satisfied(job, 1035));
    home(0);
}

static void citizen_supply(void) {
    home(1);
    const u32 settled = (1u << 10) - 1;
    *stock(city, WOOD) = 40 * 256;
    *stock(city, CLAY) = 8 * 256;
    *stock(city, BRICKS) = 22 * 256;
    *stock(city, SAND) = 2 * 256 - 1;
    u32 except_pit = ~has_industry(1054);
    assert(choose_industry(city, settled, except_pit, 1) == 1054);
    (*stock(city, SAND))++;
    assert(!choose_industry(city, settled, except_pit, 1));
    *stock(city, QUARRIED_STONE) = 2 * 256;
    *stock(city, CUT_STONE) = 4 * 256 - 1;
    assert(choose_industry(city, settled, ~has_industry(1057), 1) == 1057);
    (*stock(city, CUT_STONE))++;
    assert(!choose_industry(city, settled, ~has_industry(1057), 1));
    *stock(city, CHARCOAL) = 2 * 256;
    assert(choose_industry(city, settled, ~has_industry(1058), 1) == 1058);
    *stock(city, BRICKS) = 8 * 256 - 1;
    assert(!choose_industry(city, settled, ~has_industry(1058), 1));
    *stock(city, IRON) = 6 * 256;
    assert(!choose_industry(city, settled, ~has_industry(1051), 1));
    *stock(city, TOOLS) = 12 * 256;
    assert(choose_industry(city, settled, ~has_industry(1051), 1) == 1051);

    _Alignas(8) u8 island[0x150] = {0};
    *(void **)(city + 0x20) = island;
    u32 *crops = (u32 *)(island + 0x134);
    *crops = BIT(2);
    assert(!plantation(city, settled, 0));
    *stock(city, BRICKS) = 14 * 256;
    assert(!plantation(city, settled & ~BIT(6), 0));
    assert(plantation(city, settled, 0) == 812);
    assert(!plantation(city, settled, farms_present(812)));
    *crops = BIT(1);
    assert(plantation(city, settled, 0) == 813);
    *crops = 0x6f949;
    assert(!plantation(city, settled, 0));
    *stock(city, 11) = 3 * 256;
    assert(choose_industry(city, settled, ~has_industry(1008), 1) == 1008);

    Method table[50] = {[0x120 / 8] = update_order, [0xc8 / 8] = gold_balance};
    _Alignas(8) u32 owner[4] = {0, 0, 0, 4000};
    *(Method **)owner = *(Method **)city = table;
    *(void **)(city + 0x28) = owner;
    city[0x118] = 4;
    city[0x1a8] = 1;
    Quote *bricks = port_entry(city, 1, 0);
    *bricks = (Quote){9, BRICKS, 11 * 256};
    manage_imports(city);
    assert(bricks->target == 11 * 256);
    owner[2] = 1;
    manage_imports(city);
    assert(bricks->price == 9 && bricks->target == 24 * 256);
    bricks->target = 30 * 256;
    manage_imports(city);
    assert(bricks->target == 30 * 256);
    construction_trade(city, settled, 4000);
    assert(port_entry(city, 0, 1)->good == SPICES);
    assert(!port_entry(city, 0, 2)->good);
    assert(*stock(city, SPICES) == 0 && *stock(city, BRICKS) == 14 * 256);
    accounts(city)->previous[0] = 256;
    for (u32 id = 1042; id <= 1046; id += 2) {
        *stock(city, GAME) = 10 * 256 - 1;
        assert(reserve_staples(city, id));
        (*stock(city, GAME))++;
        assert(!reserve_staples(city, id));
        *stock(city, prepared_good(id)) = 8 * 256;
        assert(reserve_staples(city, id));
        owner[2] = 7;
        assert(!reserve_staples(city, id));
        owner[2] = 1;
    }
    *stock(city, GAME) = 6 * 256 - 1;
    assert(lost_hunter(city, settled, 1, 1500));
    assert(!lost_hunter(city, settled, 2, 1500));
    (*stock(city, GAME))++;
    assert(!lost_hunter(city, settled, 1, 1500));
}
static void shortages(void) {
    home(1);
    *stock(city, GAME) = 16 * 256;
    *stock(city, TOOLS) = 4 * 256;
    *stock(city, WOOD) = 10 * 256;
    assert(!lost_hunter(city, 31, 0, 2000));
    *stock(city, GAME) = 7 * 256;
    assert(!lost_hunter(city, 15, 0, 2000));
    assert(!lost_hunter(city, 31, 0, 1499));
    assert(!lost_hunter(city, 31, 1, 2000));
    assert(lost_hunter(city, 31, 0, 1500));
    accounts(city)->garden_wait = 8;
    assert(lost_hunter(city, 31, 0, 1500));
    accounts(city)->hunt_wait = 4;
    assert(!lost_hunter(city, 31, 0, 2000) && accounts(city)->garden_wait == 8);
    accounts(city)->hunt_wait = accounts(city)->garden_wait = 0;
    *stock(city, GAME) = 16 * 256;
    u32 supplied_farm = farms_present(809);
    assert(!recovery_site(city, 7, 0, 0, 1499));
    assert(!recovery_site(city, 3, 0, 0, 2000));
    assert(recovery_site(city, 7, 0, 0, 1500) == 809);
    assert(!recovery_site(city, 7, supplied_farm, 0, 2000));
    *stock(city, BEER) = 2 * 256;
    assert(!recovery_site(city, 7, 0, 0, 2000));
    *stock(city, HIDES) = 5 * 256;
    assert(recovery_site(city, 7, 0, 0, 2000) == 1023);
    assert(!recovery_site(city, 7, 0, has_industry(1023), 2000));
    *stock(city, 27) = 3 * 256;
    *stock(city, 9) = 8 * 256;
    assert(recovery_site(city, 7, 0, 0, 2000) == 1001);
    (*stock(city, TOOLS))--;
    assert(!recovery_site(city, 7, 0, 0, 2000));
    home(1);
    *stock(city, GAME) = 16 * 256;
    for (u32 j = 0; j < 2; j++) {
        assert(relief_bid(city, 0xff, 0) == 3);
    }
    assert(relief_bid(city, 0xff, 0) == 16);
    *stock(city, GAME) = 0;
    assert(relief_bid(city, 0xff, 0) == 1);
    *stock(city, GAME) = 16 * 256;
    assert(relief_bid(city, 0xff, 0) == 16);
    assert(relief_bid(city, 0xff, 0) == 15);
    u32 targets = 0;
    for (u32 j = 0; j < 48; j++)
        targets |= BIT(relief_bid(city, 0xffff, 0));
    assert((targets & (BIT(18) | BIT(19) | BIT(20))) == (BIT(18) | BIT(19) | BIT(20)));
    assert((targets & (BIT(21) | BIT(22) | BIT(23))) == (BIT(21) | BIT(22) | BIT(23)));
    for (u32 full = 0; full <= 1; full++) {
        *stock(city, CUT_STONE) = 4 * 256 - 1 + full;
        *stock(city, GLASS) = 2 * 256 - 1 + full;
        targets = 0;
        for (u32 j = 0; j < 48; j++)
            targets |= BIT(relief_bid(city, 0xffff, 0));
        u32 orders = BIT(18) | BIT(19);
        assert((targets & orders) == (full ? 0 : orders));
    }
    home(1);
    Method table[50] = {[0x120 / 8] = update_order};
    *(Method **)city = table;
    /* A level II warehouse adds two orders in each direction. Fill
       the old slots and verify that the planner reaches the new ones. */
    city[0x118] = 8;
    city[0x1a8] = 6;
    for (u32 j = 0; j < 6; j++)
        *port_entry(city, 0, j) = (Quote){30, (u16)(10 + j), 3 * 256};
    for (u32 j = 0; j < 4; j++)
        *port_entry(city, 1, j) = (Quote){25, (u16)(20 + j), 4 * 256};
    import_order(city, 3);
    assert(port_entry(city, 0, 6)->good == SALT);
    import_order(city, 16);
    assert(port_entry(city, 0, 6)->good == CARROTS);
    post_quote(city, 1, (Request){WOOD, 40, 6});
    assert(port_entry(city, 1, 4)->good == WOOD);
    assert(port_entry(city, 1, 3)->good == 23 && port_entry(city, 0, 5)->good == 15);
    city[0x118] = BUY_SLOTS + 1;
    import_order(city, 3);
    assert(port_entry(city, 0, 6)->good == CARROTS);
    home(1);
    *(Method **)city = table;
    city[0x118] = 6;
    city[0x1a8] = 4;
    *port_entry(city, 0, 0) = (Quote){50, WOOD, 512};
    *port_entry(city, 1, 0) = (Quote){40, FISH, 512};
    construction_trade(city, BIT(4), 2499);
    assert(!port_entry(city, 0, 1)->good);
    *stock(city, GAME) = 22 * 256;
    construction_trade(city, BIT(2), 5000);
    Quote *tools = port_entry(city, 0, 1);
    assert(tools->good == TOOLS && tools->price == 48 && tools->target == 20 * 256);
    assert(!port_entry(city, 0, 2)->good);
    assert(port_entry(city, 1, 1)->good == GAME && port_entry(city, 1, 1)->target == 16 * 256);
    tools->price++;
    *stock(city, WOOD) = 80 * 256;
    construction_trade(city, BIT(4), 5000);
    assert(tools->price == 49 && port_entry(city, 0, 2)->good == BRICKS);
    assert(!port_entry(city, 0, 3)->good && !port_entry(city, 1, 2)->good);
    table[0xc8 / 8] = gold_balance;
    _Alignas(8) u32 mayor[4] = {0, 0, 7, 1980};
    *(Method **)mayor = table;
    *(void **)(city + 0x28) = mayor;
    Quote *iron = port_entry(city, 0, 3);
    *iron = (Quote){36, IRON, 40 * 256};
    manage_imports(city);
    assert(tools->target == 20 * 256 && iron->target == 40 * 256);
    mayor[2] = 1;
    *stock(city, TOOLS) = 2 * 256;
    manage_imports(city);
    assert(tools->target == 7 * 256 && iron->target == 3 * 256);
    assert(*stock(city, TOOLS) == 2 * 256 && mayor[3] == 1980);
    mayor[3] = 30000;
    tools->target = iron->target = 44 * 256;
    manage_imports(city);
    assert(tools->target == 28 * 256 && iron->target == 10 * 256);
    mayor[3] = 950;
    manage_imports(city);
    assert(tools->target == 2 * 256 && iron->target == 0);
    mayor[3] = 9000;
    *stock(city, TOOLS) = 12 * 256;
    assert(defer_weapons(city, 1006) && defer_weapons(city, 1037));
    assert(!defer_weapons(city, 1019));
    *stock(city, IRON) = 8 * 256;
    *stock(city, ROPE) = 2 * 256;
    *(u32 *)(city + 0x748) = 180;
    *(u32 *)(city + 0x74c) = 20;
    *(u32 *)(city + 0x750) = 235 * 7;
    assert(!defer_weapons(city, 1006) && !defer_weapons(city, 1036));
    assert(defer_weapons(city, 1037));
    mayor[3] = 12000;
    assert(defer_weapons(city, 1037));
    *stock(city, CHARCOAL) = 2 * 256;
    assert(!defer_weapons(city, 1037));
    mayor[3] = 950;
    assert(defer_weapons(city, 1006));
    *stock(city, IRON) = *stock(city, ROPE) = *stock(city, TOOLS) = 0;
    mayor[2] = 7;
    assert(!defer_weapons(city, 1036));
    mayor[2] = 1;
    *iron = (Quote){0};
    *tools = *port_entry(city, 0, 2) = *port_entry(city, 1, 1) = (Quote){0};
    *stock(city, GAME) = *stock(city, WOOD) = 0;
    assert(shortage(city, 31, 0) == 1);
    import_order(city, 1);
    assert(!accounts(city)->bid);
    *port_entry(city, 1, 0) = (Quote){0};
    import_order(city, 1);
    Quote *bid = port_entry(city, 0, 1);
    assert(bid->good == FISH && bid->target == 6 * 256);
    *stock(city, FISH) = 1024;
    accounts(city)->previous[0] = 256;
    assert(shortage(city, 31, 0) == 2);
    import_order(city, 2);
    assert(bid->good == POTATO && port_entry(city, 0, 0)->good == WOOD);
    *stock(city, POTATO) = 2048;
    assert(shortage(city, 31, 0) == 3);
    bid->price++;
    import_order(city, 3);
    assert(bid->good == POTATO && port_entry(city, 0, 2)->good == SALT);
    mayor[3] = 3000;
    *port_entry(city, 0, 2) = (Quote){30, 33, 512};
    manage_imports(city);
    assert(port_entry(city, 0, 2)->good == 33 && port_entry(city, 0, 3)->good == SALT);
    manage_imports(city);
    assert(port_entry(city, 0, 3)->good == SALT && !port_entry(city, 0, 4)->good);
    import_order(city, 0);
    assert(!port_entry(city, 0, 3)->good && port_entry(city, 0, 2)->good == 33);
    *port_entry(city, 0, 2) = (Quote){0};
    assert(next_farm(city, 31, 0, 0) == 825);
    assert(next_farm(city, 31, farms_present(825), 0) == 827);
    assert(next_farm(city, 31, farms_present(825) | farms_present(827), 0) == 811);
    assert(next_farm(city, 31 | BIT(11), farms_present(827) | farms_present(811) | farms_present(825), 0) ==
           826);
    assert(!next_farm(city, 0, 0, 0));
    assert(!next_farm(city, 31, (1 << FARMS) - 1, 0));
    for (u32 j = 0; j < 6; j++)
        *port_entry(city, 0, j) = (Quote){60, WOOD, 512};
    import_order(city, 3);
    assert(!accounts(city)->bid);
    home(0);
}

/* A trade interruption and resupply at every rank. The city has a full
   staple ration and no vegetable farm. Only imported cabbage can arrive. */
static iptr advertised(void *self, uptr g, uptr b, uptr c) {
    (void)b;
    (void)c;
    return stand_available(self, g);
}
static void trade_interruptions(void) {
    Method table[52] = {[0x40 / 8] = get_owner,
                        [0x98 / 8] = get_mask,
                        [0x148 / 8] = get_slot,
                        [0x190 / 8] = get_switch,
                        [0x150 / 8] = advertised};
    _Alignas(8) u8 port[sizeof city] = {0};
    *(Method **)market = table;
    setup_market(PRODUCE_COUNTER);
    unlocked = 31;
    for (u32 rank = 0; rank < 5; rank++) {
        home(rank);
        *(Method **)city = table;
        give(FISH, 3600);
        *stock(port, CABBAGE) = 512;
        for (u32 round = 0; round < 2; round++) {
            u32 g = 0;
            assert(!life(history(house), GREENS));
            assert(choose(house, market, &g) < 0);
            u32 sent = cargo_send(port, CABBAGE, 256, 0);
            assert(sent == 256 && cargo_receive(city, CABBAGE, sent, 0) == sent);
            blocked = 142;
            assert(choose(house, market, &g) < 0 && !stand_sale(market, CABBAGE, 1, rank));
            assert(!life(history(house), GREENS) && *stock(city, CABBAGE) == 256);
            blocked = 0;
            assert(choose(house, market, &g) >= 12 && g == CABBAGE);
            u32 n = order(house, g);
            assert(n == 1 && stand_sale(market, g, n, rank) == n);
            assert(!life(history(house), GREENS));
            assert(cargo_send(city, CABBAGE, 256, 0) == 255);
            assert(home_receipt(house, g, n) == n && life(history(house), GREENS));
            age_deliveries(house);
            age_deliveries(house);
        }
        assert(!*stock(port, CABBAGE) && !life(history(house), GREENS));
    }
    home(0);
}
#ifdef BENCHMARK
#include <time.h>
static void benchmark(void) {
    Method table[52] = {[0x40 / 8] = get_owner,
                        [0x98 / 8] = get_mask,
                        [0x148 / 8] = get_slot,
                        [0x190 / 8] = get_switch,
                        [0x150 / 8] = advertised};
    home(4);
    *(Method **)market = table;
    *(void **)(market + 0x18) = city;
    *(Method **)city = table;
    unlocked = 31;
    for (u32 j = 0; j < DISHES; j++)
        *stock(city, recipes[j].ingredient) = 512;
    u32 checksum = 0;
    clock_t start = clock();
    for (u32 i = 0; i < 1000000; i++) {
        set16(house, 14, (u16)(i * 2500));
        give(FISH, 3600);
        checksum += household_tick(house, 31);
        u32 g = 0;
        checksum += choose(house, market, &g);
        checksum += g;
    }
    printf(
        "1,000,000 household updates and stocked stand searches, %.3f CPU seconds, checksum %u\n",
        (double)(clock() - start) / CLOCKS_PER_SEC, checksum);
}
#endif

static int queued;
static iptr enqueue(void *o, uptr h, uptr unused, uptr b) {
    assert(o == city && h == (uptr)house && !unused && !b);
    return queued;
}
static void industrial_upgrades(void) {
    Method table[40] = {[0x138 / 8] = enqueue};
    for (u32 tier = 0; tier < 4; tier++) {
        home(tier);
        *(Method **)city = table;
        *stock(city, NAILS) = 256 * tier;
        *stock(city, BOOKS) = tier > 1 ? 256 * (tier - 1) : 0;
        for (u32 i = 2; i < EXTRA_COUNT; i++)
            *stock(city, extras[i]) = upgrade_extra(tier, extras[i]) * 256;
        if (tier > 1) {
            for (u32 i = 2; i < EXTRA_COUNT; i++) {
                (*stock(city, extras[i]))--;
                assert(!framing(city, tier));
                (*stock(city, extras[i]))++;
            }
            (*stock(city, BOOKS))--;
            assert(!framing(city, tier));
            (*stock(city, BOOKS))++;
        }
        queued = 0;
        assert(!commit_home(house, tier) && framing(city, tier));
        queued = 1;
        assert(commit_home(house, tier));
        for (u32 i = 0; i < EXTRA_COUNT; i++)
            assert(!*stock(city, extras[i]));
        if (tier)
            assert(!commit_home(house, tier));
    }
    home(1);
    *stock(city, FISH) = 8 * 256;
    *stock(city, SALT) = 3 * 256;
    u32 mask = (BIT(7) - 1);
    assert(shortage(city, mask, 0) == 16);
    *stock(city, CARROTS) = 256;
    assert(shortage(city, mask, 0) == 10);
    *stock(city, NAILS) = 256;
    *stock(city, 27) = *stock(city, 33) = 256;
    assert(shortage(city, mask, 0) == 15);
    *stock(city, SALTED_FISH) = 256;
    assert(shortage(city, mask, 0) == 17);
    *stock(city, SPICES) = 256;
    assert(!shortage(city, mask, 0));
    assert(shortage(city, mask | BIT(11), 0) == 12);
}
static iptr village_sale(void *where, u32 good, u32 count, u32 tier, u32 debit) {
    assert(where == city && good == FISH && tier == 0 && debit == 1);
    u32 take = smaller(*stock(city, good), count);
    *stock(city, good) -= take;
    return take;
}
static void scenario_homes(void) {
    home(0);
    Method table[52] = {[0x148 / 8] = get_slot, [0x190 / 8] = get_switch};
    Method town[36] = {[0x118 / 8] = (Method)(void *)village_sale};
    *(Method **)market = table;
    *(Method **)city = town;
    setup_market(3311 - MEAT_STAND);
    *stock(city, FISH) = 256;
    blocked = FISH;
    assert(!stand_sale(market, FISH, 128, 0));
    blocked = 0;
    assert(!stand_sale(market, GAME, 128, 0));
    assert(*stock(city, FISH) == 256);
    assert(stand_sale(market, FISH, 72, 0) == 72);
    assert(stand_sale(market, FISH, 200, 0) == 184);
    assert(!*stock(city, FISH) && accounts(city)->current[0] == 256);
    setup_market(1314 - MEAT_STAND);
    *stock(city, FISH) = 256;
    assert(!stand_sale(market, FISH, 128, 0));

    home(1);
    set16(needs, 0xc8, 8);
    u32 i = needs[2]++;
    needs[3 + TAVERN] = i;
    needs[0x64 + i * 4] = TAVERN;
    set16(needs, 0x66 + i * 4, 20);
    assert(opening_growth(house, 31, 1, -2) == -2);
    give(FISH, 3072);
    assert(opening_growth(house, 31, 1, -2) == -2);
    give(GAME, 2048);
    give(POTATO, 2048);
    assert(!opening_growth(house, 31, 1, -2));
    assert(opening_growth(house, 31, 1, 2) == 2);
    assert(opening_growth(house, 31, 300000, -2) == -2);
    assert(!portion(house, i) && !history(house));
    give(TAVERN, 100);
    assert(!opening_growth(house, 31, 1, -2));
    house[0x10] = 0x10;
    assert(opening_growth(house, 31, 1, -2) == -2);
    house[0x10] = 0;
    set16(house, 0x50, 511);
    assert(opening_growth(house, 31, 1, -2) == -2);
    set16(house, 0x50, 512);
    give(FISH, 1500);
    give(GAME, 1500);
    give(POTATO, 840);
    assert(!opening_growth(house, 31, 1, -2));
    give(POTATO, 839);
    assert(opening_growth(house, 31, 1, -2) == -2);
}

static void school_and_upgrade_books(void) {
    // The upgrade row quotes a one-time withdrawal for the selected home.
    assert(upgrade_extra(0, BOOKS) == 0 && upgrade_extra(1, BOOKS) == 0);
    assert(upgrade_extra(2, BOOKS) == 1 && upgrade_extra(3, BOOKS) == 2);
    assert(upgrade_extra(4, BOOKS) == 0);

    // Check the municipal schedule across the twelve-minute clock rollover.
    home(2);
    Census c = {.residents = 200, .schools = 2};
    *stock(city, BOOKS) = 6 * 256;
    assert(!subscriptions(city, c, 4, 0) && *stock(city, BOOKS) == 6 * 256);
    c.citizens = 1;
    for (u32 minute = 1; minute <= 12; ++minute) {
        if (minute == 5)
            c.citizens = 200;
        assert(!subscriptions(city, c, minute % 12, 0));
        assert(*stock(city, BOOKS) == (6 - 2 * (minute / 4)) * 256);
    }
    *stock(city, BOOKS) = 256;
    assert(subscriptions(city, c, 4, 0) == LEARNING);
    assert(*stock(city, BOOKS) == 256);
    *stock(city, BOOKS) = 3 * 256;
    assert(!subscriptions(city, c, 5, LEARNING));
    assert(*stock(city, BOOKS) == 256);
}

static void prosperity_trial(void) {
    home(4);
    Campaign *p = campaign(city);
    Census c = {200, 200, 160, 120, 180, 1, 1};
    u32 goods[] = {BOOKS, FURNITURE, CANDLES, 37, SPICES, PLANKS, NAILS};
    for (u32 j = 0; j < 7; j++)
        *stock(city, goods[j]) = 50 * 256;
    *(u32 *)(city + 0x748) = 100;
    *(u32 *)(city + 0x744) = 700000;
    settle_minute(city, p, c, 1);
    assert(!p->balance && !p->minutes); /* stock liquidation */
    p->receipts = 101;
    c.fed--;
    settle_minute(city, p, c, 1);
    assert(!p->minutes && p->coverage == 89);
    c.fed++;
    p->receipts = 101;
    settle_minute(city, p, c, 0);
    assert(!p->minutes);
    *stock(city, BOOKS) = 0;
    *stock(city, CANDLES) = 0;
    *stock(city, LAMP_FUEL) = 256;
    p->receipts = 101;
    settle_minute(city, p, c, 1);
    assert(p->missed == LEARNING && !p->minutes && !*stock(city, LAMP_FUEL));
    assert(!unmet(city, 1) && unmet(city, 2));
    *stock(city, BOOKS) = 30 * 256;
    *stock(city, CANDLES) = 30 * 256;
    *(u32 *)(city + 0x744) = 0;
    for (u32 j = 1; j <= 30; j++) {
        p->pulse = (j % 12) * 15;
        p->receipts = 101;
        settle_minute(city, p, c, 1);
        assert(p->minutes == j && !!(p->flags & PROSPERITY) == (j == 30));
    }
    assert(*stock(city, BOOKS) == 22 * 256 && *stock(city, CANDLES) == 15 * 256);
    assert(*stock(city, FURNITURE) == 45 * 256 && *stock(city, SPICES) == 40 * 256);
    assert(*stock(city, NAILS) == 45 * 256 && *stock(city, PLANKS) == 45 * 256);
    assert(*stock(city, 37) == 43 * 256 && p->aristocrats == 120);
    *stock(city, NAILS) = 0;
    u32 planks = *stock(city, PLANKS);
    assert(subscriptions(city, c, 5, 0) & REPAIRS);
    assert(planks == *stock(city, PLANKS));
    settle_minute(city, p, c, 1);
    assert(p->flags & PROSPERITY);
}
static unsigned orders;
static iptr sea_order(void *h, u32 action, const float *v, uptr unused, u32 flags) {
    (void)h;
    assert(action == 1 && v[0] == 104 && v[2] == 100 && !unused && !flags);
    orders++;
    return 1;
}
static void naval_trial(void) {
    home(0);
    _Alignas(8) u8 world[0x7100] = {0}, owner[0x380] = {0}, rival[0x380] = {0}, ship[0x2c0] = {0},
                   guard[0x2c0] = {0}, hostile[0x2c0] = {0};
    void *players[11] = {0, owner, rival}, *fleet[3] = {0, 0, guard}, *enemy[3] = {0, 0, hostile};
    SailOrder methods[64] = {[0x1d0 / 8] = sea_order};
    *(void **)(world + 0x210) = players;
    *(void **)(owner + 0x10) = world;
    *(void **)(rival + 0x10) = world;
    *(u32 *)(rival + 8) = 1;
    *(void **)(owner + 0x2e8) = fleet;
    *(void **)(rival + 0x2e8) = enemy;
    *(void **)(ship + 0x270) = owner;
    *(void **)(guard + 0x270) = owner;
    *(void **)(hostile + 0x270) = rival;
    *(void **)ship = *(void **)guard = methods;
    *(void **)(guard + 0x20) = world;
    *(float *)(ship + 0x28) = *(float *)(ship + 0x30) = 100;
    *(float *)(guard + 0x28) = *(float *)(guard + 0x30) = 105;
    *(float *)(hostile + 0x28) = *(float *)(hostile + 0x30) = 103;
    *(float *)(ship + 0x34) = 1.0f / 28;
    set16(hostile, 0xc0, 90);
    set16(guard, 0xc0, 90);
    hostile[0xce] = 3;
    guard[0xce] = 2;
    *magazine(guard) = *magazine(hostile) = (Magazine){24, 16, 0};
    assert(dispatch(ship, owner) && orders == 1 && *assignment(guard) == GUARD);
    *assignment(ship) = CONVOY;
    *(float *)(guard + 0x28) = 115;
    *(float *)(guard + 0x34) = -0.03f;
    assert(closing_gap(ship, owner));
    *(float *)(guard + 0x34) = 0.03f;
    assert(!closing_gap(ship, owner));
    *(float *)(guard + 0x34) = 0;
    *(float *)(guard + 0x28) = 105;
    assert(!blockaded(owner, 100, 100));
    owner[0x1df] = 3;
    assert(!treaty(owner, rival));
    rival[0x1d9] = 3;
    assert(treaty(owner, rival) == 1);
    owner[0x1e0] = 3;
    assert(treaty(owner, rival) == -1 && blockaded(owner, 100, 100));
    assert(!blockaded(owner, 130, 130));
    guard[0xce] = 3;
    assert(!blockaded(owner, 100, 100));
    magazine(guard)->shots = 0;
    assert(blockaded(owner, 100, 100));
    follow_convoy(guard);
    assert(*assignment(guard) == WITHDRAW);
    Campaign *p = campaign(city);
    contest(p, owner);
    assert(p->rivals == 1 && p->flags == ENCOUNTER);
    set16(hostile, 0xc0, 0);
    contest(p, owner);
    assert(!(p->flags & CONQUEST));
    contest(p, owner);
    assert(p->flags & CONQUEST);
    *p = (Campaign){0};
    contest(p, owner);
    contest(p, owner);
    assert(!p->flags);
}

int main(void) {
    school_and_upgrade_books();
    prosperity_trial();
    naval_trial();
    scenario_homes();
    industrial_upgrades();
    settler_baskets();
    trade_interruptions();
#ifdef BENCHMARK
    benchmark();
#endif
    livestock();
    shortages();
    rivals();
    growing_food();
    mixed_farm();
    agriculture();
    worker_feed();
    workshop_minutes();
    test_production_rates();
    port_orders();
    shipping();
    independent_stocks();
    cheese_supply();
    retail_records();
    shopping();
    prepared_rations();
    rival_freight();
    citizen_supply();
    merchant_promotion();
    survival();
    secondary_yields();
    processing();
    cooking();
    farm_inputs();
    storage_and_orders();
    aging();
    puts("Passed substitution, starvation, transit, tier gates, cooking, spoilage, income and "
         "nominal production rates.");
}
