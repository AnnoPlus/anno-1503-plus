#pragma once
#include "maintenance.h"
#include "district.h"
/* Local production checks run only while the cargo page is selected.
   Inspect bins and road routes, never enqueue a test purchase. */
static const char *freight_status(void *city, u32 good, u32 have, u32 keep, u32 room, u32 cap) {
    if (have + 256 > capacity(city))
        return "Full";
    if (cap && have >= cap)
        return "Limit";
    if (have && have < keep + 256)
        return "Held";
    if (have + 256 > room)
        return "Filled";
    void *owner = ptr(city, 0x28);
    u32 count = ((u8 *)city)[0x118];
    for (u32 j = 0; owner && count <= BUY_SLOTS && j < count; j++) {
        u8 *q = (u8 *)city + 0x60 + 16 * j;
        if (word(q, 2) == good && *(u32 *)(q + 4) > have && *(int *)((u8 *)owner + 0x98) < (int)word(q, 0))
            return "Funds";
    }
    void *island = ptr(city, 0x20);
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!island || !ptr(island, 16) || !town_list(first, end, 8192))
        return 0;
    for (; first != end; first++) {
        void *job = *first;
        if (!job || ptr(job, 0x18) != city || !ptr(job, 0x20))
            continue;
        u32 id = building_id(job), product = prepared_good(id);
        if (!product)
            product = is_coop(id) ? FRESH_EGGS : control(ptr(job, 0x20), 0x160, 0);
        u32 bin = 0;
        if (product == good)
            bin = word(job, 0x28);
        else if ((is_coop(id) && good == POULTRY) || (id == 1054 && good == SAND))
            bin = word(job, 0x2e);
        else
            bin = local_yield(job, id, good);
        if (bin < 256)
            continue;
        if (missing_road(job, id))
            return "Road";
        if (bin >= 4 * 256)
            return "Pickup";
    }
    return have < 256 ? "Empty" : 0;
}
static void draw_survey(void *v, void *hub, void *city) {
    /* One icon per 5 x 5 prospect, centred on the selected hall. Mask
       offshore bands. The builder still checks slope, territory and roads. */
    void *island = ptr(city, 0x20);
    if (!island)
        return;
    u32 left = word(island, 8), top = word(island, 10), w = word(island, 12), h = word(island, 14);
    for (u32 j = 0; j < SURVEY_CELLS; j++) {
        u32 x = word(hub, 10) + 5 * (j % 9) - 20, y = word(hub, 12) + 5 * (j / 9) - 5;
        if (w && (x - left >= w || y - top >= h || !ptr(island, 16)))
            continue;
        if (w && word(ptr(island, 16), 8 * (x - left + w * (y - top))) == 11)
            continue;
        u32 kind = deposit(city, 1054, x, y) ? 0 : deposit(city, 1056, x, y) ? 1 : 2;
        if (j == 13) {
            reading(v, SURVEY_FIRST + j, 39 + 19 * (j % 9), 604 + 17 * (j / 9), 16,
                    resource(v, "PLUS_SURVEY") + 2, mineral_region(island) == CLAY_RICH ?
                    "Clay lowlands" : mineral_region(island) == STONE_RICH ? "Stone belt" : "Mixed deposits");
        } else if (kind != 2) {
            char tip[52];
            char *end = decimal(append(tip, kind ? "Stone  " : "Clay  "), x);
            decimal(append(end, ", "), y);
            reading(v, SURVEY_FIRST + j, 39 + 19 * (j % 9), 604 + 17 * (j / 9), 16,
                    resource(v, "PLUS_SURVEY") + kind, tip);
        }
    }
    label(v, LIMIT_FIRST + 2, 0, 657, 240, "District census");
}
static void district_row(void *v, DistrictCounts d) {
    port_amount(v, 0, "Homes", d.homes, "Occupied homes within 24 tiles");
    port_amount(v, 1, "People", d.people, "Residents within 24 tiles");
    port_amount(v, 2, "Fed %", d.people ? 100 * d.fed / d.people : 0,
                "Residents meeting food and variety targets");
    label(v, LIMIT_FIRST + 2, 0, 657, 240, "Local shopping");
}
static void shopping_row(void *v, Shopping r) {
    if (r.state != RECORDED) {
        label(v, LIMIT_FIRST + 3, 0, 619, 240,
              r.state == OVERFLOWED ? "Too many orders" : "Counting orders...");
    } else {
        if (r.busiest)
            reading(v, GOODS_TAB, 9, 609, 40, offer_icon(v, r.busiest, 0), "Most filled orders");
        port_amount(v, 0, "Filled", r.filled, "Full food orders at nearby stands last minute");
        port_amount(v, 1, "Short", r.shortfall, "Partial or refused food orders last minute");
        port_amount(v, 2, "Home", r.home, "Food deliveries to nearby homes last minute");
    }
    label(v, LIMIT_FIRST + 2, 0, 657, 240, "Market sales");
}
static void civic_row(void *v, void *city, Campaign *p) {
    static const char *tip[] = {"School books",    "Furniture",        "Candles or lamp oil",
                                "Jewelry or silk", "Planks and nails", "Spices"};
    const u32 goods[] = {BOOKS, FURNITURE, CANDLES, 37, NAILS, SPICES};
    for (u32 i = 0; i < 6; i++) {
        int x = 9 + 39 * i;
        reading(v, HALL_STATS + i, x, 606, 27, resource(v, "PLUS_CIVIC") + i, tip[i]);
        if (p->missed & (1u << i))
            reading(v, SURVEY_FIRST + i, x + 3, 634, 21, resource(v, "PLUS_MOVEMENT") + 1, tip[i]);
        else {
            u32 tonnes = *stock(city, goods[i]) / 256;
            if (i == 2)
                tonnes += *stock(city, LAMP_FUEL) / 256;
            if (i == 3)
                tonnes += *stock(city, 34) / 256;
            if (i == 4)
                tonnes = repair_pairs(city);
            char buf[16];
            decimal(buf, tonnes);
            label(v, LIMIT_FIRST + 3 + i, x - 6, 635, 39, buf);
        }
    }
    label(v, LIMIT_FIRST + 2, 0, 657, 240, "Prosperity");
}
static void ledger(void *v, void *hub, u32 selection) {
    void *city = ptr(hub, 0x18);
    Campaign *p = campaign(city);
    if (selection == 248) {
        shopping_row(v, shopping_report(city, hub, 0));
        return;
    }
    if (selection == 249) {
        district_row(v, district_census(city, hub));
        return;
    }
    if (selection == 250) {
        draw_survey(v, hub, city);
        return;
    }
    if (selection == 253) {
        civic_row(v, city, p);
        return;
    }
    reading(v, GOODS_TAB, 12, 620, 21, resource(v, "PLUS_MOVEMENT") + !p->balance,
            p->balance ? "Profitable" : "Not profitable");
    if (selection == 252) {
        port_amount(v, 0, "Nobles", p->aristocrats, "120 Aristocrats");
        port_amount(v, 1, "Fed %", p->coverage, "90% with a balanced diet");
        port_amount(v, 2, "Min.", p->minutes, "30 consecutive profitable minutes");
        label(v, LIMIT_FIRST + 2, 0, 657, 240, "Victory");
    } else {
        port_amount(v, 0, "Rivals", p->rivals, "Rivals with ships or towns");
        port_amount(v, 1, "Goal", TARGET_MINUTES, "Minutes of prosperity required");
        port_amount(v, 2, "Nobles", TARGET_POP, "Aristocrats required");
        label(v, LIMIT_FIRST + 2, 0, 657, 240, "Mineral survey");
    }
}
