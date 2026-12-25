#pragma once
#include "maintenance.h"
/* Run once per simulation minute, after Anno has settled 15 receipts.
   Supplies are municipal expenses. Never synthesize a household delivery. */
typedef struct {
    u32 residents, citizens, wealthy, nobles, fed, schools, civic;
} Census;
static Census census(void *city) {
    Census c = {0};
    void **first = ptr(city, 0x2b0), **end = ptr(city, 0x2b8);
    if (!town_list(first, end, 8192))
        return c;
    for (; first != end; first++) {
        void *h = *first;
        if (!h || ptr(h, 0x18) != city || !ptr(h, 0x48))
            continue;
        u32 count = word(h, 0x50) / 64;
        if (!count)
            continue;
        u32 tier = *(u8 *)ptr(h, 0x48);
        c.residents += count;
        if (tier >= 2)
            c.citizens += count;
        if (tier >= 3)
            c.wealthy += count;
        if (tier == 4)
            c.nobles += count;
        Diet d = measure(h, ~0u);
        if (d.rating >= 109 && balanced(d, tier))
            c.fed += count;
    }
    first = ptr(city, 0x250);
    end = ptr(city, 0x258);
    if (town_list(first, end, 1024))
        for (; first != end; first++) {
            if (!*first || ptr(*first, 0x18) != city || !ptr(*first, 0x20))
                continue;
            BuildingUpkeep upkeep = building_upkeep(producer_id(*first));
            c.schools += upkeep.books;
            c.civic += upkeep.repairs;
        }
    return c;
}
static int issue(void *city, u32 good, u32 count) {
    u32 *bin = stock(city, good);
    if (*bin < 256 * count)
        return 0;
    *bin -= 256 * count;
    return 1;
}
static u32 building_maintenance(void *city, Census c, u32 minute, u32 retry) {
    u32 missing = 0;
    /* Each failed invoice stays due, without accumulating arrears. */
    if (c.citizens &&
        (!c.schools || ((minute % SCHOOL_PERIOD == 0 || (retry & LEARNING)) && !issue(city, BOOKS, c.schools))))
        missing |= LEARNING;
    if (c.civic && (minute % REPAIR_PERIOD == REPAIR_PERIOD - 1 || (retry & REPAIRS))) {
        u32 n = repair_lots(c.civic);
        if (repair_pairs(city) < n)
            missing |= REPAIRS;
        else {
            issue(city, PLANKS, n);
            issue(city, NAILS, n);
        }
    }
    return missing;
}
static u32 population_supplies(void *city, Census c, u32 minute, u32 retry) {
    u32 missing = 0;
    if (c.wealthy) {
        u32 lots = (c.wealthy + 199) / 200;
        if ((minute % 6 == 1 || (retry & FITTINGS)) && !issue(city, FURNITURE, lots))
            missing |= FITTINGS;
        if ((minute % 2 == 0 || (retry & LIGHTS)) && !issue(city, CANDLES, lots) &&
            !issue(city, LAMP_FUEL, lots))
            missing |= LIGHTS;
        if ((minute % 4 == 3 || (retry & FINERY)) && !issue(city, 37, lots) && !issue(city, 34, lots))
            missing |= FINERY;
    }
    if (c.nobles && (minute % 3 == 2 || (retry & IMPORTS)) && !issue(city, SPICES, (c.nobles + 149) / 150))
        missing |= IMPORTS;
    return missing;
}
static u32 subscriptions(void *city, Census c, u32 minute, u32 retry) {
    u32 missing = building_maintenance(city, c, minute, retry);
    return missing | population_supplies(city, c, minute, retry);
}
static int viable_player(void *world, void *owner) {
    void *node = ptr(owner, 0x2e8);
    for (u32 j = 0; node && j < 256; j++, node = ptr(node, 8)) {
        void *ship = ptr(node, 16);
        if (ship && ptr(ship, 0x270) == owner && word(ship, 0xc0))
            return 1;
    }
    u32 count = *(u32 *)((u8 *)world + 0x6e40);
    if (node || count > 255)
        return 1;
    for (u32 j = 0; j < count; j++) {
        void *island = ptr(world, 0x6648 + j * 8);
        void *city = island ? ptr(island, 104) : 0;
        if (city && ptr(city, 0x28) == owner)
            return 1;
    }
    return 0;
}
static void contest(Campaign *p, void *owner) {
    void *world = ptr(owner, 0x10);
    void *players = world ? ptr(world, 0x210) : 0;
    u32 seat = *(u32 *)((u8 *)owner + 8);
    if (!players || seat > 9 || ptr(players, 8 + 8 * seat) != owner)
        return;
    u32 rivals = 0;
    for (u32 i = 0; i <= 9; i++) {
        if (i == seat || (i > 3 && i < 7))
            continue;
        void *other = ptr(players, 8 + 8 * i);
        if (other && *(u32 *)((u8 *)other + 8) == i && viable_player(world, other))
            rivals++;
    }
    p->rivals = rivals;
    if (rivals) {
        p->grace = 0;
        p->flags |= ENCOUNTER;
    } else if ((p->flags & ENCOUNTER) && ++p->grace >= 2) {
        p->flags |= CONQUEST;
        p->grace = 2;
    }
}
static void settle_minute(void *city, Campaign *p, Census c, int solvent) {
    p->aristocrats = smaller(c.nobles, 65535);
    p->coverage = c.residents ? 100 * c.fed / c.residents : 0;
    u32 charge = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
    charge += *last_avenue_cost(city);
    u32 imports = *(u32 *)((u8 *)city + 0x740) / 7, exports = *(u32 *)((u8 *)city + 0x744) / 7;
    /* Trade can supplement the shops but never replace them. */
    p->balance = solvent && p->receipts + smaller(exports, p->receipts / 2) > charge + imports;
    p->receipts = 0;
    p->missed = subscriptions(city, c, p->pulse / 15, p->missed);
    if (p->balance && !p->missed && c.nobles >= TARGET_POP && p->coverage >= 90) {
        if (p->minutes < TARGET_MINUTES)
            p->minutes++;
        if (p->minutes == TARGET_MINUTES)
            p->flags |= PROSPERITY;
    } else if (!(p->flags & PROSPERITY))
        p->minutes = 0;
}
static void civic_tick(void *city, u32 income) {
    void *owner = ptr(city, 0x28);
    if (!fleet_owner(owner))
        return;
    Campaign *p = campaign(city);
    p->receipts = smaller(65535, p->receipts + income);
    if (++p->pulse % 15)
        return;
    if (p->pulse >= 180)
        p->pulse = 0;
    close_shopping_minute(city);
    u32 bill = avenue_cost(city);
    *last_avenue_cost(city) = bill;
    if (bill)
        call(owner, 0xd8, bill);
    settle_minute(city, p, census(city), *(int *)((u8 *)owner + 0x98) >= 0);
    contest(p, owner);
}
