#pragma once
#include "footprints.h"
#include "construction.h"
static int masonry_ready(void *city, Masonry bill) {
    return *stock(city, PLANKS) >= 256u * bill.planks &&
           *stock(city, NAILS) >= 256u * bill.nails &&
           *stock(city, CUT_STONE) >= 256u * bill.stone &&
           *stock(city, GLASS) >= 256u * bill.glass &&
           *stock(city, FURNITURE) >= 256u * bill.furniture;
}
/* Supplement the stock AI's farms and trade routes. The two ordinary
   computer controllers expose the same city and island interfaces.
   No client identity, real time or random state enters this decision. */
typedef struct {
    u16 id;
    u8 gate, result, raw, other;
    u8 minimum, second;
} Industry;
static const Industry industries[] = {
    /* Use existing wool and rock salt before waiting on a trader. */
    {1001, 1, 33, 9, 0, 8, 0},
    {1008, 6, 30, 11, 0, 3, 0},
    {1023, 1, 27, HIDES, 0, 5, 0},
    {1022, 3, SALT, 3, 0, 3, 0},
    {1041, 4, CHEESE_WHEEL, FRESH_MILK, SALT, 3, 2},
    {1043, 3, FRESH_EGGS, GRAIN, 0, 4, 0},
    {1044, 6, SALTED_FISH, FISH, SALT, 8, 3},
    {1042, 6, SMOKED_MEAT, GAME, WOOD, 8, 16},
    {1045, 4, DRIED_FRUIT, APPLES, WOOD, 4, 16},
    {1046, 4, SPICED_MEAT, BEEF, SPICES, 6, 2},
    {1047, 4, PASTRIES, FLOUR, SUGAR, 5, 3},
    {1014, 10, BEER, GRAIN, 17, 6, 3},
    {1013, 12, RUM, SUGAR, BARRELS, 6, 2},
    /* Keep an iron reserve for tools. Split the timber chain from
       sugar production so temperate settlements can preserve food. */
    {1051, 6, NAILS, IRON, CHARCOAL, 6, 2},
    {1049, 6, BARRELS, PLANKS, NAILS, 4, 2},
    {1048, 5, PLANKS, WOOD, 0, 32, 0},
    {1050, 5, CANDLES, TALLOW, 16, 3, 2},
    {1053, 8, BOOKS, PAPER, CHARCOAL, 4, 2},
    {1052, 7, PAPER, WOOD, 33, 32, 6},
    /* Fuel also feeds brickworks and glassworks without an iron mine. */
    {1035, 6, CHARCOAL, WOOD, 0, 28, 0},
    {1055, 6, BRICKS, CLAY, CHARCOAL, 4, 2},
    {1057, 7, CUT_STONE, QUARRIED_STONE, 0, 2, 0},
    {1058, 7, GLASS, SAND, CHARCOAL, 2, 2},
    {1059, 11, FURNITURE, PLANKS, NAILS, 4, 3},
    {1054, 5, CLAY, WOOD, 0, 26, 0},
    {1056, 6, QUARRIED_STONE, WOOD, 0, 24, 0},
    {1060, 1, SPIRITS, POTATO, 0, 5, 0},
};
enum { INDUSTRIES = sizeof(industries) / sizeof(*industries) };
_Static_assert(INDUSTRIES <= 32, "Industry mask and cursor overflow");
static u32 has_industry(u32 id) {
    u32 built = 0;
    for (u32 j = 0; j < INDUSTRIES; j++)
        if (id == industries[j].id || (id == 1040 && industries[j].id == 1043))
            built |= BIT(j);
    return built;
}
/* Stock targets follow the next construction bill. Two tonnes in one
   pit bin say nothing about the other bin or a competing workshop. */
static int supplied_industry(void *city, u32 mask, const Industry *i) {
    u32 tons = i->id == 1048 ? 12 : 2;
    if (mask & BIT(7)) {
        if (i->id == 1054 && *stock(city, SAND) < 2 * 256 && *stock(city, GLASS) < 2 * 256)
            return 0;
        if (i->id == 1054 && *stock(city, BRICKS) < 20 * 256) tons = 4;
        if (i->id == 1057) tons = 4;
        if (i->id == 1056 && *stock(city, CUT_STONE) < 4 * 256) tons = 8;
        if (i->id == 1055) tons = 20;
        if (i->id == 1051) tons = 4;
    }
    return *stock(city, i->result) >= tons * 256;
}
static int can_supply_line(void *city, u32 mask, const Industry *i, int essential) {
    if (!(mask & BIT(i->gate)))
        return 0;
    if (!masonry_ready(city, masonry(i->id)))
        return 0;
    /* Reserve iron for tools when the smith is running short. */
    if (i->id == 1051 && (mask & BIT(4)) && *stock(city, TOOLS) < 12 * 256 &&
        *stock(city, IRON) < 8 * 256)
        return 0;
    if (i->id == 1008 && *stock(city, SPICES) >= 2 * 256)
        return 0;
    if (essential && (i->id == 1045 || i->id == 1046 || i->id == 1047 ||
                      i->id == 1014 || i->id == 1013 || i->id == 1050 ||
                      i->id == 1052 || i->id == 1053 || i->id == 1059))
        return 0;
    if (essential && (i->id == 1051 || i->id == 1049 || i->id == 1057 || i->id == 1058) &&
        *stock(city, BRICKS) < (i->id == 1058 ? 8u : 4u) * 256)
        return 0;
    if (third_input(i->id) && *stock(city, third_input(i->id)) < 256)
        return 0;
    return *stock(city, i->raw) >= 256u * i->minimum &&
           (!i->other || *stock(city, i->other) >= 256u * i->second);
}
static u32 choose_industry(void *city, u32 mask, u32 built, int essential) {
    for (u32 n = 0; n < INDUSTRIES; n++) {
        u32 j = (accounts(city)->next_workshop + n) % INDUSTRIES;
        const Industry *i = industries + j;
        if (!(built & BIT(j)) && !supplied_industry(city, mask, i) &&
            can_supply_line(city, mask, i, essential))
            return i->id;
    }
    return 0;
}
static u32 next_industry(void *city, u32 mask, u32 built) {
    return choose_industry(city, mask, built, 0);
}
/* Try a different eligible workshop if this district has no legal site.
   Retain the same limit on site searches per planning pass. */
static void defer_workshop(void *city, u32 id) {
    for (u32 j = 0; j < INDUSTRIES; j++)
        if (industries[j].id == id) {
            accounts(city)->next_workshop = (u8)((j + 1) % INDUSTRIES);
            return;
        }
}
/* A rival may use one otherwise empty buy slot. The quote is an ordinary
   port order. Trade rights, funds, ship capacity and the seller's reserve
   are enforced by the existing trade command. Never replace a stock AI
   order, including one edited in the interval between planning passes. */
typedef struct {
    u8 g, tons, price;
} Request;
static const Request relief[] = {{FISH, 6, 56},    {POTATO, 6, 50},     {SALT, 4, 43},
                                 {GRAIN, 6, 46},   {FRESH_MILK, 4, 58}, {CHEESE_WHEEL, 3, 111},
                                 {SPICES, 3, 115}, {SUGAR, 4, 75},      {17, 4, 65},
                                 {NAILS, 5, 64},   {BARRELS, 3, 58},    {BOOKS, 3, 186},
                                 {33, 4, 70},      {27, 4, 76},         {SMOKED_MEAT, 3, 106},
                                 {CARROTS, 4, 39}, {30, 3, 108}, {CUT_STONE, 6, 64}, {GLASS, 4, 78},
                                 {FURNITURE, 4, 130}, {SAND, 4, 18}, {CLAY, 4, 16},
                                 {QUARRIED_STONE, 5, 20}, {SPIRITS, 4, 60}, {PLANKS, 10, 28}};
enum { SPIRITS_BID = 24, BOARD_BID = 25, REQUESTS = sizeof(relief) / sizeof(*relief) };
static u32 shortage(void *city, u32 mask, u32 built) {
    if (basic_food(city) < staple_reserve(city))
        return *stock(city, FISH) <= *stock(city, POTATO) ? 1 : 2;
    if ((mask & BIT(4)) && *stock(city, SALT) < 512)
        return 3;
    if ((mask & BIT(3)) && (built & (has_industry(1043) | has_industry(1014))) &&
        *stock(city, GRAIN) < 512)
        return 4;
    if ((mask & BIT(4)) && *stock(city, CARROTS) + *stock(city, ONIONS) +
        *stock(city, CABBAGE) < 256)
        return 16;
    if ((mask & BIT(6)) && *stock(city, NAILS) < 256 && !(built & has_industry(1051)))
        return 10;
    if ((mask & BIT(4)) && *stock(city, 33) < 256)
        return 13;
    if ((mask & BIT(4)) && *stock(city, 27) < 256)
        return 14;
    if ((mask & BIT(6)) && *stock(city, BARRELS) < 256 && !(built & has_industry(1049)) &&
        ((built & (has_industry(1044) | has_industry(1042))) || *stock(city, GAME) >= 2048))
        return 11;
    if ((mask & BIT(8)) && *stock(city, BOOKS) < 256 && !(built & has_industry(1053)))
        return 12;
    if ((mask & BIT(4)) && *stock(city, CHEESE_WHEEL) + *stock(city, SMOKED_MEAT) +
        *stock(city, SALTED_FISH) < 256) {
        if ((built & has_industry(1041)) && *stock(city, FRESH_MILK) < 256)
            return 5;
        if (!(built & has_industry(1041)))
            return (mask & BIT(6)) ? 15 : 6;
    }
    if ((mask & BIT(6)) && *stock(city, 30) + *stock(city, SPICES) < 256)
        return 17;
    if (mask & BIT(12)) {
        if (*stock(city, SPICES) < 256 && *stock(city, BEEF) >= 1024)
            return 7;
        if (*stock(city, SUGAR) < 256 && *stock(city, FLOUR) >= 1024)
            return 8;
    }
    if ((mask & BIT(10)) && *stock(city, 17) < 256 && *stock(city, GRAIN) >= 1536)
        return 9;
    return 0;
}
/* A scarce good can be unavailable on this route. Keep one managed
   bid for two planning passes, then try the next unmet need. Food
   emergencies always preempt rotation. All other slots remain native. */
static u32 relief_bid(void *city, u32 mask, u32 built) {
    u32 immediate = shortage(city, mask, built);
    if (immediate == 1 || immediate == 2 || !(mask & BIT(4)))
        return immediate;
    static const u8 order[] = {3, 16, 15, 13, 14, 10, 11, 17, 7, 18, 19, 12, 20, 21, 22, 23};
    Accounts *a = accounts(city);
    _Static_assert(sizeof(order) <= 16, "Relief cursor storage");
    a->turn++;
    for (u32 j = 0; j < sizeof(order); j++) {
        u32 index = a->candidate % sizeof(order), n = order[index];
        u32 gate = n == 20 ? 11 : n == 12 ? 8 : n >= 18 ? 7 : index >= 5 ? 6 : 4;
        /* Spices and tobacco already satisfy the same need. Use the
           second of those visits for timber shortages, preserving the
           save-compatible 16-slot cursor and both food priorities. */
        if (n == 7 && (mask & BIT(5)) && *stock(city, PLANKS) < 8 * 256) {
            n = BOARD_BID;
            gate = 5;
        }
        u32 have = *stock(city, relief[n - 1].g);
        if (n == 16) have += *stock(city, ONIONS) + *stock(city, CABBAGE);
        if (n == 15) have += *stock(city, SALTED_FISH) + *stock(city, CHEESE_WHEEL);
        if (n == 17) have += *stock(city, SPICES);
        if (n == 7) have += *stock(city, 30);
        /* A partial delivery can leave the church just short. Keep
           rotating the bid until the town has the full masonry bill. */
        u32 minimum = n == BOARD_BID ? 8 : n == 18 || n == 10 ? 4 : (n == 3 || n == 19) ? 2 : 1;
        int needed = (mask & BIT(gate)) && have < minimum * 256;
        /* Accept a first delivery before a workshop exists. Otherwise
           both the importer and the builder wait for each other. */
        if (n == 21)
            needed = (mask & BIT(7)) && have < 2 * 256 && *stock(city, GLASS) < 2 * 256;
        if (n == 22)
            needed = (mask & BIT(6)) && have < 4 * 256 && *stock(city, BRICKS) < 20 * 256;
        if (n == 23)
            needed = (mask & BIT(7)) && have < 2 * 256 && *stock(city, CUT_STONE) < 4 * 256;
        if (!needed || a->turn >= 2)
            a->candidate = (u8)((index + 1) % sizeof(order));
        if (needed) {
            if (a->turn >= 2) a->turn = 0;
            return n;
        }
    }
    a->turn = 0;
    return immediate;
}
static void import_order(void *city, u32 request) {
    Accounts *book = accounts(city);
    u32 count = ((u8 *)city)[0x118], asks = ((u8 *)city)[0x1a8];
    if (!count || count > BUY_SLOTS || asks > SELL_SLOTS || request > REQUESTS)
        return;
    u32 slot = count;
    if (book->bid && book->bid <= REQUESTS && book->slot < count) {
        const Request *old = relief + book->bid - 1;
        Quote *q = port_entry(city, 0, book->slot);
        if (q->good == old->g && q->price == old->price && q->target == old->tons * 256u) {
            if (book->bid == request)
                return;
            slot = book->slot;
            ((Method)ptr(ptr(city, 0), 0x120))(city, 0, q->good, 255);
            *q = (Quote){0};
        }
    }
    book->bid = 0;
    if (!request)
        return;
    const Request *r = relief + request - 1;
    for (u32 i = 0; i < asks; i++)
        if (port_entry(city, 1, i)->good == r->g)
            return;
    for (u32 i = 0; i < count; i++) {
        Quote *q = port_entry(city, 0, i);
        if (q->good == r->g)
            return;
        if (!q->good && slot == count)
            slot = i;
    }
    if (slot == count || capacity(city) < r->tons * 256u)
        return;
    *port_entry(city, 0, slot) = (Quote){r->price, r->g, r->tons * 256u};
    ((Method)ptr(ptr(city, 0), 0x120))(city, 0, r->g, slot);
    book->bid = (u8)request;
    book->slot = (u8)slot;
}

/* The native controller requests up to 44 tonnes of tools and another
   40 tonnes of iron per port. Keep the requested goods and prices, but
   leave working capital for houses and processing. The limit is a stock
   target, never a withdrawal from stores or a credit to the treasury. */
/* Smoked meat, salted fish and spiced meat count towards variety only.
   Stop requesting new loads before processing the town's last rations.
   Existing reservations, returning workers and local bins remain intact. */
static int reserve_staples(void *city, u32 id) {
    if (!city || !rival_owner(city))
        return 0;
    u32 product = id == 1042 ? SMOKED_MEAT : id == 1044 ? SALTED_FISH : SPICED_MEAT;
    return *stock(city, product) >= 8 * 256 ||
           basic_food(city) < staple_reserve(city) + 4 * 256;
}
static u32 budget_target(void *city, const Quote *q, int treasury) {
    if (!q->price || (q->good != TOOLS && q->good != IRON))
        return q->target;
    u32 limit = q->good == TOOLS ? 28 : 10;
    u32 budget = treasury > 1000 ? (u32)(treasury - 1000) / (q->good == TOOLS ? 4 : 8) : 0;
    u32 have = *stock(city, q->good) / 256;
    u32 target = smaller(limit, have + budget / q->price);
    return smaller(q->target, target * 256);
}
/* CompLogic can replace the bid after the accounting tick. Check again
   before Anno subtracts the current stock and prices the shipment. */
EXPORT u32 import_target(void *city, const Quote *q) {
    void *owner = rival_owner(city);
    if (!owner || !valid_cargo_id(q->good) || !q->price || !q->good)
        return q->target;
    int treasury = (int)call(owner, 0xc8, 0);
    if (q->good == TOOLS || q->good == IRON)
        return budget_target(city, q, treasury);
    return affordable_delivery(city, q->good, q->price, q->target, treasury);
}
#include "surplus.h"

static void manage_imports(void *city) {
    u32 count = ((u8 *)city)[0x118];
    if (!count || count > BUY_SLOTS)
        return;
    void *owner = rival_owner(city);
    if (!owner)
        return;
    int treasury = (int)call(owner, 0xc8, 0);
    /* The original controller can offer bricks down to 11 t while
       saving for a 20 t church. Preserve its price and any higher floor. */
    u32 sales = ((u8 *)city)[0x1a8];
    if (sales <= SELL_SLOTS && capacity(city) >= 24 * 256)
        for (u32 j = 0; j < sales; j++) {
            Quote *q = port_entry(city, 1, j);
            if (q->good == BRICKS && q->target < 24 * 256)
                q->target = 24 * 256;
        }
    refresh_surplus(city);
    /* Native buy slots are rewritten more often than our planning pass.
       Re-list an outstanding salt request if a slot has since opened. */
    if (accounts(city)->bid == 3 && treasury >= 1500 && *stock(city, SALT) < 512)
        import_order(city, 3);
    for (u32 j = 0; j < count; j++) {
        Quote *q = port_entry(city, 0, j);
        /* CompLogic can put a low bulk bid for salt in the same slot
           as our emergency order. Keep one bid, prioritising the first
           two tonnes for households over manufacturing. */
        if (q->good == SALT && q->price && q->price < relief[2].price &&
            *stock(city, SALT) < 2 * 256 && treasury >= 1500)
            q->price = relief[2].price;
        q->target = budget_target(city, q, treasury);
    }
}

/* A construction bid stays open until the target is filled. A sale
   keeps a local reserve even when a large ship visits. Only use vacant
   slots and respect both sides of any order the controller already set. */
static void post_quote(void *city, int sale, Request req) {
    u32 buys = ((u8 *)city)[0x118], sells = ((u8 *)city)[0x1a8];
    u32 target = req.tons * 256u;
    if (buys > BUY_SLOTS || sells > SELL_SLOTS || capacity(city) < target)
        return;
    u32 slot = 255;
    for (int side = 0; side <= 1; side++) {
        for (u32 j = 0; j < (side ? sells : buys); j++) {
            Quote *q = port_entry(city, side, j);
            if (q->good == req.g)
                return;
            if (side == sale && !q->good && slot == 255)
                slot = j;
        }
    }
    if (slot != 255) {
        *port_entry(city, sale, slot) = (Quote){req.price, req.g, target};
        ((Method)ptr(ptr(city, 0), 0x120))(city, sale, req.g, slot);
    }
}
static void construction_trade(void *city, u32 mask, int treasury) {
    if (treasury >= 3000 && *stock(city, TOOLS) < 16 * 256)
        post_quote(city, 0, (Request){TOOLS, 20, 48});
    if (treasury >= 2500 && (mask & BIT(4)) && *stock(city, BRICKS) < 20 * 256)
        post_quote(city, 0, (Request){BRICKS, 28, 12});
    /* Spare slots provide a standing market for foreign deliveries.
       The rotating shortage slot has already been allocated. */
    if (treasury >= 3500 && (mask & BIT(6)) && *stock(city, 30) + *stock(city, SPICES) < 256)
        post_quote(city, 0, (Request){SPICES, 4, 115});
    if (treasury >= 4500 && (mask & BIT(4)) && accounts(city)->garden_attempts >= 2) {
        if (*stock(city, SALT) < 2 * 256)
            post_quote(city, 0, relief[2]);
        if (*stock(city, CARROTS) + *stock(city, ONIONS) + *stock(city, CABBAGE) < 256)
            post_quote(city, 0, relief[15]);
    }
    plan_surplus(city);
}

/* Place farms only if open land for their fields is available. The map
   tests, payment and planting all use the same commands as construction. */
typedef struct {
    u16 farm, field;
    u8 gate, product;
} Planting;
static const Planting planting[] = {{809, 708, 0, POTATO},
                                    {827, 0, 3, FRESH_MILK},
                                    {811, 712, 2, GRAIN},
                                    {825, 760, 1, CARROTS},
                                    {812, 733, 6, SPICES},
                                    {813, 737, 6, 11},
                                    {826, 764, 2, APPLES}};
enum { FARMS = sizeof(planting) / sizeof(*planting) };
static u32 farms_present(u32 id) {
    for (u32 j = 0; j < FARMS; j++)
        if (planting[j].farm == id)
            return BIT(j);
    return 0;
}
/* ANBAU bits 1 and 2 are tobacco and spices. Check fertility before
   committing bricks. The ordinary terrain and planting checks still run. */
static u32 plantation(void *city, u32 mask, u32 excluded) {
    void *island = ptr(city, 0x20);
    if (!island || !(mask & BIT(6)) || *stock(city, BRICKS) < 14 * 256 ||
        *stock(city, SPICES) + *stock(city, 30) >= 2 * 256)
        return 0;
    u32 crops = *(u32 *)((u8 *)island + 0x134);
    if ((crops & BIT(2)) && !(excluded & farms_present(812)))
        return 812;
    if ((crops & BIT(1)) && !(excluded & farms_present(813)) && *stock(city, 11) < 3 * 256)
        return 813;
    return 0;
}
/* Stock district redevelopment can clear a field crop before its first
   delivery. Retry twice promptly, then leave funds and planning passes
   for other farms until a later district review. */
static int garden_due(void *city) {
    Accounts *book = accounts(city);
    if (*stock(city, CARROTS) || *stock(city, ONIONS) || *stock(city, CABBAGE))
        book->garden_attempts = 0;
    return book->garden_attempts < 2 || (book->district & 15) == 0;
}
static u32 next_farm(void *city, u32 mask, u32 farms, u32 skip) {
    /* The original controller can clear new farms within seconds.
       Wait between supplementary orders even if the site disappears. */
    if (accounts(city)->garden_wait)
        return 0;
    if (!garden_due(city))
        skip |= farms_present(825);
    if ((mask & BIT(4)) && (mask & BIT(1)) && basic_food(city) >= 4 * 256 &&
        !((farms | skip) & farms_present(825)) &&
        *stock(city, CARROTS) + *stock(city, CABBAGE) + *stock(city, ONIONS) < 2 * 256)
        return 825;
    u32 cash_crop = plantation(city, mask, farms | skip);
    if (cash_crop && !(farms & (farms_present(812) | farms_present(813))))
        return cash_crop;
    for (u32 j = 0; j < FARMS; j++) {
        const Planting *p = planting + j;
        if ((farms | skip) & BIT(j) || !(mask & BIT(p->gate)))
            continue;
        if (p->farm == 812 || p->farm == 813)
            continue;
        if (j == 0 && basic_food(city) >= 1024)
            continue;
        if (j == 1 && !(mask & BIT(4)))
            continue;
        if ((p->farm == 825 && !(mask & BIT(4))) || (p->farm == 826 && !(mask & BIT(11))))
            continue;
        if (*stock(city, p->product) < 512)
            return p->farm;
    }
    return 0;
}
typedef struct {
    u16 id, x, y, direction, quality;
} Site;
/* A new field takes several minutes to ripen and the cart can take
   longer still. Limit concurrent pioneer farms while the AI waits for
   those deliveries. Keep existing producers and all human sites intact. */
static int farm_budget_full(void *city, u32 id) {
    /* The original planner can order five smokehouses for one small
       town before the first cart arrives. */
    if (id != 809 && id != 805 && id != 1042)
        return 0;
    void *owner = ptr(city, 0x28);
    u32 seat = owner ? *(u32 *)((u8 *)owner + 8) : 0;
    if (seat < 1 || seat > 3)
        return 0;
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!first || !town_list(first, end, 8192))
        return 0;
    u32 count = 0, base = id == 809 ? 3 : id == 805 ? 2 : 1;
    for (; first != end; first++)
        if (*first && ptr(*first, 0x18) == city && producer_id(*first) == id)
            count++;
    if (count < base)
        return 0;
    first = ptr(city, 0x2b0);
    end = ptr(city, 0x2b8);
    if (!first || !town_list(first, end, 8192))
        return 0;
    u32 residents = 0;
    for (; first != end; first++)
        if (*first && ptr(*first, 0x18) == city)
            residents += word(*first, 0x50);
    u32 step = id == 1042 ? 300 : 100;
    return count >= base + residents / (step * 64);
}
#include "cart_paths.h"
static int site_route(void *island, u32 x, u32 y, u32 id, Lot lot) {
    return cart_path(island, x, y, lot.width, lot.height, is_coop(id) || id == 1042);
}
/* A settler town can spend 105 gold per minute on three weapons
   workshops while the toolsmith and tavern lack supplies. Require the
   actual materials and either a surplus or ample start-up funds. */
static int defer_weapons(void *city, u32 id) {
    if (id != 1006 && id != 1010 && id != 1012 && id != 1036 && id != 1037)
        return 0;
    void *owner = rival_owner(city);
    if (!owner)
        return 0;
    if ((id == 1010 || id == 1012) && !(city_unlock_mask(city) & BIT(11)))
        return 1;
    if (*stock(city, TOOLS) < 12 * 256 || *stock(city, WOOD) < 10 * 256 ||
        (id == 1006 ? *stock(city, ROPE) < 2 * 256 : *stock(city, IRON) < 8 * 256) ||
        (id == 1037 && *stock(city, CHARCOAL) < 2 * 256))
        return 1;
    int treasury = (int)call(owner, 0xc8, 0);
    u32 sales = *(u32 *)((u8 *)city + 0x750) / 7;
    u32 upkeep = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
    u32 cost = id == 1006 ? 30 : id == 1036 ? 35 : 40;
    /* Keep an operating margin before adding discretionary weapons
       workshops. A large starting treasury is not recurring income. */
    return treasury < 2000 || sales < upkeep + cost;
}
/* Keep geology stable after a reload or conquest. The custom world
   generator varies island origins with the seed. Local five-tile cells
   give each band one clay and one stone area per three columns. */
#include "prospect.h"
#ifdef _WIN32
/* The original paid-construction path has already charged gold. This
   leaf tail-calls the helper with the caller's reserved home space. */
__asm__(".text\n.globl masonry_payment\nmasonry_payment:\n"
        "movl %eax,%r8d\nmovl $41,%ebx\nmovq %rsi,%rcx\nmovzwl (%r15),%edx\njmp pay_masonry\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:masonry_payment\"\n.text\n");
#endif
void pay_masonry(void *city, u32 id, u32 paid) {
    /* EAX is the exact debit immediately before the hook. */
    u32 *sum = building_payments(city);
    if (paid < 0x1000000)
        *sum = smaller(*sum + paid, 0xffffff);
    Masonry b = masonry(id);
    if (masonry_ready(city, b)) {
        *stock(city, PLANKS) -= 256u * b.planks;
        *stock(city, NAILS) -= 256u * b.nails;
        *stock(city, CUT_STONE) -= 256u * b.stone;
        *stock(city, GLASS) -= 256u * b.glass;
        *stock(city, FURNITURE) -= 256u * b.furniture;
    }
}
/* Leave room for farms and new resource districts. Only postpone
   another small hall when a large town is low on cash and losing money. */
static int defer_expansion(void *city, u32 id) {
    if (id != 1301)
        return 0;
    void *owner = rival_owner(city);
    if (!owner)
        return 0;
    void **first = ptr(city, 0x310), **end = ptr(city, 0x318);
    if (!first || !town_list(first, end, 1024))
        return 0;
    u32 count = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 kind = producer_id(*first);
        count += kind == 1301 || kind == 1303 || kind == 1305;
    }
    if (count < 6)
        return 0;
    int cash = (int)call(owner, 0xc8, 0);
    u32 sales = *(u32 *)((u8 *)city + 0x750) / 7;
    u32 upkeep = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
    /* A new hall adds recurring costs even if the opening purse can
       afford it. Keep the initial network and port upgrades available. */
    return sales < upkeep && (count >= 8 || cash < 6000 ||
                              (cash < 12000 && *stock(city, BRICKS) < 20 * 256));
}
/* Stock plans can propose the last shop for a given ware. Check the
   owner's milestones before passing a covered market to placement. */
static int market_unlocked(u32 id, u32 mask) {
    static const u8 gates[] = {9, 17, 23}; /* 2F, 4A, 5A */
    return id < 1322 || id > 1324 || (mask & BIT(gates[id - 1322]));
}
EXPORT iptr preview_site(void *city, Site *p, uptr flags, uptr extra) {
    if (p->id >= 1322 && p->id <= 1324 && rival_owner(city) &&
        !market_unlocked(p->id, city_unlock_mask(city)))
        return 0;
    iptr valid = city_method(city, 0xa99d0)(city, (uptr)p, flags, extra);
    if (!valid || !deposit(city, p->id, p->x, p->y) ||
        (!(flags & BIT(25)) && !masonry_ready(city, masonry(p->id))) ||
        farm_budget_full(city, p->id) || defer_weapons(city, p->id) ||
        defer_expansion(city, p->id))
        return 0;
    if ((p->id == 1042 || p->id == 1019 || p->id == 1035 ||
         is_coop(p->id) || (p->id >= 1048 && p->id <= 1060)) && rival_owner(city)) {
        void *island = ptr(city, 0x20);
        if (!island || !ptr(island, 16) ||
            !site_route(island, p->x, p->y, p->id, lot_for(p->id, p->direction)))
            return 0;
    }
    return valid;
}
static int valid_site(void *city, Site *p) {
    u32 id = p->id;
    Method check = (Method)ptr(ptr(city, 0), 0x148);
    return check(city, (uptr)p, 0, 0) && p->id == id && check(city, (uptr)p, BIT(24), 0) &&
           p->id == id;
}
#include "ai_district.h"
#include "ai_economy.h"

/* Both table potatoes and spirits depend on planted beds.
   Fill the inner ring first so the original planner sees the crop next
   to the farm. Use outer sites only to fill gaps in the inner ring. */
static int plant_potatoes(void *city, u32 seat, u32 x, u32 y) {
    void *island = ptr(city, 0x20);
    u32 beds = 0;
    for (int dy = -2; dy <= 4; dy++)
        for (int dx = -2; dx <= 4; dx++) {
            u32 id = plot_at(island, x + dx, y + dy);
            beds += id >= 708 && id <= 711;
        }
    if (beds >= 12)
        return 0;
    u32 orders = 0;
    for (int r = 1; r <= 2; r++)
        for (int dy = -r; dy <= 2 + r; dy++)
            for (int dx = -r; dx <= 2 + r; dx++) {
                if (dx != -r && dx != 2 + r && dy != -r && dy != 2 + r)
                    continue;
                u32 tx = x + dx, ty = y + dy;
                u32 id = plot_at(island, tx, ty);
                if (id != 1 && id != 2 && !(id >= 68 && id <= 73))
                    continue;
                Site p = {708, (u16)tx, (u16)ty, 0, 0};
                if (!valid_site(city, &p))
                    continue;
                ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&p, seat, 0);
                if (beds + ++orders == 14)
                    return 1;
            }
    return orders != 0;
}

/* The native controller can leave paid, growing beds behind. Count
   those as fields, never place a paid field over an existing crop. */
static u32 existing_beds(void *island, u32 x, u32 y, u32 field, int ripe) {
    u32 count = 0;
    for (int dy = -2; dy <= 4; dy++)
        for (int dx = -2; dx <= 4; dx++) {
            u32 id = plot_at(island, x + dx, y + dy);
            count += id == field + 1 || (!ripe && id == field);
        }
    return count;
}
/* The stock district planner does not recognise a Plus vegetable farm.
   Keep the last working field crop while it is supplying this town.
   A failed site, exhausted beds or a second farm can be redeveloped. */
static int retain_farm(void *city, u32 x, u32 y) {
    if (!rival_owner(city))
        return 0;
    void *island = ptr(city, 0x20);
    if (!island || !ptr(island, 16))
        return 0;
    u32 id = plot_at(island, x, y);
    if (id != 825 && id != 812 && id != 813 && id != 826)
        return 0;
    u32 field = id == 825 ? 760 : id == 812 ? 733 : id == 813 ? 737 : 764;
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!first || !town_list(first, end, 8192))
        return 0;
    void *farm = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city || producer_id(*first) != id)
            continue;
        if (farm)
            return 0;
        farm = *first;
    }
    if (!farm || (((u8 *)farm)[0x10] & 0x30))
        return 0;
    u32 left = word(farm, 10), top = word(farm, 12);
    return x - left < 3 && y - top < 3 && existing_beds(island, left, top, field, 0) >= 4 &&
           cart_path(island, left, top, 3, 3, 0);
}
EXPORT iptr clear_site(void *city, uptr x, uptr y, uptr order) {
    if ((order >> 32) == 0x50a1 && retain_farm(city, (u32)x, (u32)y))
        return 0;
    return city_method(city, 0xac490)(city, x, y, (u32)order);
}
static int fields(void *city, u32 id, u32 x, u32 y, u32 seat, int apply) {
    u32 field = 0, placed = 0;
    for (u32 j = 0; j < FARMS; j++)
        if (id == planting[j].farm)
            field = planting[j].field;
    if (!field)
        return 1;
    void *island = ptr(city, 0x20);
    if (id == 825) {
        placed = existing_beds(island, x, y, field, 0);
        if (placed >= (apply ? 16u : 8u))
            return 1;
    }
    for (int dy = -2; dy < 5; dy++)
        for (int dx = -2; dx < 5; dx++) {
            if (dx >= 0 && dx < 3 && dy >= 0 && dy < 3)
                continue;
            u32 tx = x + dx, ty = y + dy;
            if (tx - word(island, 8) >= word(island, 12) ||
                ty - word(island, 10) >= word(island, 14))
                continue;
            if (id == 825 && plot_at(island, tx, ty) - field < 4u)
                continue;
            Site plot = {(u16)field, (u16)tx, (u16)ty, 0, 0};
            if (!valid_site(city, &plot))
                continue;
            if (apply)
                ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&plot, seat, 0);
            if (++placed == (apply ? 16u : 8u))
                return 1;
        }
    return 0;
}
static int try_industry(void *city, u32 id, u32 x, u32 y, u32 seat, u32 direction) {
    void *island = ptr(city, 0x20);
    Lot lot = lot_for(id, direction);
    u32 width = lot.width, height = lot.height;
    if (x <= word(island, 8) || y <= word(island, 10) ||
        x + width >= (u32)word(island, 8) + word(island, 12) ||
        y + height >= (u32)word(island, 10) + word(island, 14))
        return 0;
    if (!frontage(island, (Plot){x, y, lot}))
        return 0;
    if ((id == 805 || farms_present(id) || (id >= 1001 && id <= 1060)) &&
        !site_route(island, x, y, id, lot))
        return 0;
    /* Validate twice like Frame. A preview may select an alternate
       definition. Never accept a replacement, free build or upgrade. */
    Site p = {(u16)id, (u16)x, (u16)y, (u16)direction, 0};
    if (!deposit(city, id, x, y) || !valid_site(city, &p) || !fields(city, id, x, y, seat, 0))
        return 0;
    ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&p, seat, 0);
    if (farms_present(id) || id == 805) {
        /* Re-read the producer list after the command. A refused build
           must never leave a ring of paid fields on an empty site. */
        void **start = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
        if (start && town_list(start, end, 8192))
            for (; start != end; start++)
                if (*start && producer_id(*start) == id && ptr(*start, 0x18) == city &&
                    word(*start, 10) == x && word(*start, 12) == y) {
                    if (id == 805) {
                        accounts(city)->hunt_wait = 4;
                        break;
                    }
                    if (id == 825 && accounts(city)->garden_attempts < 7)
                        accounts(city)->garden_attempts++;
                    accounts(city)->garden_wait = id == 809 ? 8 : id == 825 ? 5 : 4;
                    fields(city, id, x, y, seat, 1);
                    break;
                }
    }
    return 1;
}
static int industry_site(void *city, u32 id, u32 x, u32 y, u32 seat) {
    if (try_industry(city, id, x, y, seat, 0))
        return 1;
    if (id == 1019 || id == 1022 || id == 1008 || id == 827) {
        for (u32 turn = 1; turn < 4; ++turn)
            if (try_industry(city, id, x, y, seat, turn))
                return 1;
        return 0;
    }
    Lot lot = lot_for(id, 0);
    return id >= 1048 && id <= 1058 && lot.width != lot.height && try_industry(city, id, x, y, seat, 1);
}
/* Try mature beds in all inland districts before paying for another
   plantation. Use only a vacant building pad and its actual cart route. */
static int reclaim_garden(void *city, u32 seat, void **halls, u32 count, u32 start) {
    void *island = ptr(city, 0x20);
    for (u32 j = 0; j < smaller(count, 16); j++) {
        void *hub = halls[(start + j) % count];
        if (!hub || ptr(hub, 0x18) != city)
            continue;
        u32 kind = producer_id(hub);
        if (kind != 1301 && kind != 1303 && kind != 1305)
            continue;
        for (int dy = -8; dy <= 8; dy++)
            for (int dx = -8; dx <= 8; dx++) {
                int x = word(hub, 10) + dx, y = word(hub, 12) + dy;
                Plot pad = {x, y, {3,3}};
                if (free_plot(island, pad) && frontage(island, pad) &&
                    existing_beds(island, x, y, 760, 1) >= 6 &&
                    industry_site(city, 825, x, y, seat))
                    return 1;
            }
    }
    return 0;
}
/* A stock district may have only a cloth stand. Found the first
   counter beside the homes, then complement it on the next planning turn. */
static int market_shop(void *city, u32 seat, u32 missing) {
    void **first = ptr(city, 0x220), **end = ptr(city, 0x228);
    if (!town_list(first, end, 1024))
        return 0;
    void *anchor = 0;
    u32 counters = 0;
    for (; first != end; first++) {
        void *shop = *first;
        if (!shop || ptr(shop, 0x18) != city || !ptr(shop, 0x20))
            continue;
        u32 id = producer_id(shop);
        if (id == missing && missing)
            return 0;
        if (id >= 1322 && id <= 1324 && (!missing || missing == DAIRY_STAND || missing == BAKER_STAND))
            return 0;
        if (id == MEAT_STAND || id == PRODUCE_STAND) {
            counters |= BIT(id - MEAT_STAND);
            if (!anchor)
                anchor = shop;
        }
    }
    if (!missing) {
        if (counters == 3)
            return 0;
        missing = counters & 1 ? PRODUCE_STAND : MEAT_STAND;
    }
    int x, y, radius;
    if (anchor) {
        x = word(anchor, 10);
        y = word(anchor, 12);
        radius = 4;
    } else {
        if (missing != MEAT_STAND)
            return 0;
        first = ptr(city, 0x2b0);
        end = ptr(city, 0x2b8);
        if (!town_list(first, end, 8192))
            return 0;
        int n = 0;
        x = y = 0;
        for (; first != end && n < 12; first++) {
            if (!*first || ptr(*first, 0x18) != city)
                continue;
            x += word(*first, 10) + 2;
            y += word(*first, 12) + 2;
            n++;
        }
        if (!n)
            return 0;
        x /= n;
        y /= n;
        radius = 10;
    }
    for (int r = 0; r <= radius; r++)
        for (int dy = -r; dy <= r; dy++)
            for (int dx = -r; dx <= r; dx++)
                if ((dx == -r || dx == r || dy == -r || dy == r) &&
                    industry_site(city, missing, x + dx, y + dy, seat))
                    return 1;
    return 0;
}
static int complete_market(void *city, u32 seat) {
    return market_shop(city, seat, 0);
}
/* Buy at most one extra counter near a cluster of underserved homes.
   A full warehouse alone is no evidence that households can buy there. */
static int extend_market(void *city, u32 seat, u32 mask, int cash, u32 counter) {
    if (!(mask & BIT(2)) || cash < 1000 || *stock(city, WOOD) < 4 * 256 ||
        *stock(city, TOOLS) < 2 * 256)
        return 0;
    int produce = counter == PRODUCE_STAND;
    if (produce) {
        if (*stock(city, POTATO) < 8 * 256 || accounts(city)->current[1] ||
            accounts(city)->previous[1])
            return 0;
    } else if (*stock(city, GAME) + *stock(city, FISH) < 6 * 256)
        return 0;
    void **first = ptr(city, 0x220), **end = ptr(city, 0x228);
    if (!first || !town_list(first, end, 1024))
        return 0;
    void *stand = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 id = producer_id(*first);
        if (produce && id >= 1322 && id <= 1324)
            return 0;
        if (id != counter)
            continue;
        if (stand)
            return 0;
        stand = *first;
    }
    first = ptr(city, 0x2b0);
    end = ptr(city, 0x2b8);
    if (!stand || !first || !town_list(first, end, 8192))
        return 0;
    int x = 0, y = 0, count = 0, hungry = 0;
    for (; first != end && count < 32; first++) {
        void *h = *first;
        if (!h || ptr(h, 0x18) != city || !word(h, 0x50))
            continue;
        int cx = word(h, 10) + 2, cy = word(h, 12) + 2;
        int dx = cx - word(stand, 10), dy = cy - word(stand, 12);
        if (dx * dx + dy * dy <= (produce ? 16 : 100))
            continue;
        Diet d = measure(h, mask);
        if (!d.target || (produce ? (d.served & food_bit(POTATO)) : (d.groups & PROTEIN)))
            continue;
        hungry += d.rating < 96 || (produce && !balanced(d, next_tier(d)));
        x += cx;
        y += cy;
        count++;
    }
    if (count < 3 || !hungry)
        return 0;
    x /= count;
    y /= count;
    for (int r = 0; r <= 6; r++)
        for (int dy = -r; dy <= r; dy++)
            for (int dx = -r; dx <= r; dx++) {
                if (dx != -r && dx != r && dy != -r && dy != r)
                    continue;
                int sx = x + dx - word(stand, 10), sy = y + dy - word(stand, 12);
                if (sx * sx + sy * sy >= (produce ? 16 : 64) &&
                    industry_site(city, counter, x + dx, y + dy, seat))
                    return 1;
            }
    return 0;
}

static int serve_outskirts(void *city, u32 seat, u32 mask, int cash) {
    return extend_market(city, seat, mask, cash, MEAT_STAND);
}

/* The town services use the public building vector. Find one paid
   building site near the founding homes before spending on more farms. */
static int pioneer_service(void *city, u32 seat, u32 mask) {
    if (!(mask & BIT(2)))
        return 0;
    void **first = ptr(city, 0x250), **end = ptr(city, 0x258);
    if (!town_list(first, end, 1024))
        return 0;
    int tavern = 0, chapel = 0, school = 0, church = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 id = producer_id(*first);
        tavern |= id == 1335;
        chapel |= id == 1320 || id == 1321;
        church |= id == 1321 || id == 1325;
        school |= id == 1346 || id == 1347 || id == 1379;
    }
    u32 site = !tavern ? 1335 : !chapel && !church && (mask & BIT(3)) ? 1320 : 0;

    /* Do not stall farms while saving for a school or church. Spend only
       after retaining timber, tools and the next trading reserve. */
    if (!site && (mask & BIT(5))) {
        void *owner = rival_owner(city);
        if (!owner || (school && (church || !(mask & BIT(9)))))
            return 0;
        int cash = (int)call(owner, 0xc8, 0);
        if (!school && cash >= 2400 && *stock(city, BRICKS) >= 6 * 256 &&
            *stock(city, TOOLS) >= 9 * 256 && *stock(city, WOOD) >= 12 * 256 &&
            masonry_ready(city, masonry(1346))) {
            site = 1346;

        } else if (school && !church && (mask & BIT(9)) && cash >= 3000 &&
                   *stock(city, BRICKS) >= 20 * 256 && *stock(city, TOOLS) >= 13 * 256 &&
                   *stock(city, WOOD) >= 15 * 256) {
            if (!masonry_ready(city, masonry(1325)))
                return 0;
            site = 1325;

        }
    }
    if (!site)
        return 0;
    first = ptr(city, 0x2b0);
    end = ptr(city, 0x2b8);
    if (!first || !town_list(first, end, 8192))
        return 0;
    u32 count = 0, sx = 0, sy = 0;
    for (; first != end && count < 12; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        sx += word(*first, 10);
        sy += word(*first, 12);
        count++;
    }
    if (!count)
        return 0;
    if (*stock(city, 41) < (tavern ? 6u : 5u) * 256 ||
        *stock(city, WOOD) < (tavern ? 10u : 9u) * 256)
        return 1;
    void *island = ptr(city, 0x20);
    /* Prefer a street-facing entrance. If the centre is already built
       up, also try rotated lots and both sides of the outer streets. */
    for (int pass = 0; pass < 2; pass++)
        for (int r = 0; r <= (site == 1325 ? 18 : 15); r++)
            for (int dy = -r; dy <= r; dy++)
                for (int dx = -r; dx <= r; dx++) {
                    if (dx != -r && dx != r && dy != -r && dy != r)
                        continue;
                    for (int turn = 0; turn <= 1; turn++) {
                        Lot size = civic_lot(site, turn);
                        int x = (int)(sx / count) + 2 + dx - size.width / 2;
                        int y = (int)(sy / count) + 2 + dy - size.height / 2;
                        if (x <= word(island, 8) || y <= word(island, 10) ||
                            x + size.width >= word(island, 8) + word(island, 12) ||
                            y + size.height >= word(island, 10) + word(island, 14))
                            continue;
                        Plot lot = {x, y, size};
                        if (!pass && (!frontage(island, lot) || !free_plot(island, lot)))
                            continue;
                        Site p = {site, (u16)x, (u16)y, (u16)turn, 0};
                        if (valid_site(city, &p)) {
                            ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&p, seat, 0);
                            return 1;
                        }
                    }
                }
    return 0;
}
/* Fill gaps along existing streets in a supplied residential district.
   New taxpayers must have both food stands nearby. Never displace a
   field, a street or a building to fit a house. */
static int housing(void *city, u32 seat, u32 limit) {
    void **first = ptr(city, 0x2b0), **end = ptr(city, 0x2b8);
    if (!first || !town_list(first, end, 8192))
        return 0;
    u32 residents = 0, homes = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        homes++;
        residents += word(*first, 0x50);
    }
    if (!homes || homes >= limit || residents < homes * 7 * 64 || residents >= 400 * 64)
        return 0;
    first = ptr(city, 0x220);
    end = ptr(city, 0x228);
    if (!first || !town_list(first, end, 1024))
        return 0;
    void *animal = 0, *produce = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 id = producer_id(*first);
        if (id == MEAT_STAND && !animal)
            animal = *first;
        if (id == PRODUCE_STAND && !produce)
            produce = *first;
    }
    if (!animal || !produce)
        return 0;
    void *island = ptr(city, 0x20);
    District plan = {0};
    if (homes >= 6)
        plan_services(&plan, city, (word(animal, 10) + word(produce, 10)) / 2,
                      (word(animal, 12) + word(produce, 12)) / 2);
    for (int r = 3; r <= 15; r++)
        for (int dy = -r; dy <= r; dy++)
            for (int dx = -r; dx <= r; dx++) {
                if (dx != -r && dx != r && dy != -r && dy != r)
                    continue;
                int x = word(animal, 10) + dx - 2, y = word(animal, 12) + dy - 2;
                int px = x + 2 - word(produce, 10), py = y + 2 - word(produce, 12);
                if (dx * dx + dy * dy > 225 || px * px + py * py > 225 ||
                    x <= word(island, 8) || y <= word(island, 10) ||
                    x + 4 >= word(island, 8) + word(island, 12) ||
                    y + 4 >= word(island, 10) + word(island, 14))
                    continue;
                Plot house = {x, y, {4, 4}};
                if (!fits_plan(&plan, house) || !frontage(island, house) || !free_plot(island, house))
                    continue;
                Site p = {501, (u16)x, (u16)y, 0, 0};
                if (valid_site(city, &p)) {
                    ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&p, seat, 0);
                    return 1;
                }
            }
    return 0;
}

/* Emergency purchases replace missing producers, never bypass their
   unlocks, placement tests, inputs or construction costs. In particular
   a lot of game meat does not keep a tavern supplied. */
static u32 recovery_site(void *city, u32 mask, u32 farms, u32 built, int cash) {
    if (!(mask & BIT(2)) || cash < 1500 || *stock(city, TOOLS) < 4 * 256 ||
        *stock(city, WOOD) < 10 * 256)
        return 0;
    if ((mask & BIT(0)) && !(farms & farms_present(809)) &&
        *stock(city, SPIRITS) + *stock(city, BEER) + *stock(city, RUM) < 2 * 256)
        return 809;
    if (!(mask & BIT(1)))
        return 0;
    if (!(built & has_industry(1023)) && *stock(city, 27) < 3 * 256 &&
        *stock(city, HIDES) >= 5 * 256)
        return 1023;
    if (!(built & has_industry(1001)) && *stock(city, 33) < 3 * 256 &&
        *stock(city, 9) >= 8 * 256)
        return 1001;
    return 0;
}

/* Replace a lost lodge. During a food emergency one surviving lodge
   can also be supplemented after the cooldown. */
static int lost_hunter(void *city, u32 mask, int count, int cash) {
    return (mask & BIT(4)) && (!count || (count == 1 && basic_food(city) < staple_reserve(city))) &&
           !accounts(city)->hunt_wait &&
           cash >= 1500 && *stock(city, TOOLS) >= 4 * 256 && *stock(city, WOOD) >= 8 * 256 &&
           *stock(city, FISH) + *stock(city, GAME) < 8 * 256 && basic_food(city) < 16 * 256;
}

/* A standing farm may be out of fields. Check what the porters can
   actually supply before relying on the building count. */
static int taverns_dry(void *city) {
    if (*stock(city, SPIRITS) + *stock(city, BEER) + *stock(city, RUM) >= 256)
        return 0;
    void **first = ptr(city, 0x250), **end = ptr(city, 0x258);
    if (!town_list(first, end, 1024))
        return 0;
    int found = 0;
    for (; first != end; first++) {
        void *job = *first;
        if (!job || ptr(job, 0x18) != city || producer_id(job) != 1335)
            continue;
        if (tavern_stock(job, TAVERN) >= 64)
            return 0;
        found = 1;
    }
    return found;
}

#include "expedition.h"

static void plan_agriculture(void *city) {
    void *owner = ptr(city, 0x28);
    u32 seat = owner ? *(u32 *)((u8 *)owner + 8) : 0;
    if (seat < 1 || seat > 3 || !ptr(city, 0x20) || !ptr(ptr(city, 0x20), 16))
        return;
    /* tStadt +1b0 owns separate production and market vectors. Each
       vector has a begin/end pair and may have holes after demolition. */
    void **sources = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    void **markets = ptr(city, 0x310), **last = ptr(city, 0x318);
    if (!markets || markets == last || !town_list(markets, last, 1024) ||
        !town_list(sources, end, 8192))
        return;
    if (accounts(city)->garden_wait)
        accounts(city)->garden_wait--;
    if (accounts(city)->hunt_wait)
        accounts(city)->hunt_wait--;
    SupplyPlan supply = {0};
    survey_demand(city, &supply);
    TownPlan budget;
    start_plan(&budget, city, &supply);
    u32 built = 0, farms = 0, potatoes = 0, has_smith = 0, hunters = 0;
    /* A field purchase can change the building vectors. Remember map
       positions and finish scanning before sending any orders. */
    u16 sites[4][2];
    for (; sources != end; sources++)
        if (*sources && ptr(*sources, 0x18) == city) {
            u32 product = producer_id(*sources);
            if (supply.residents >= 80)
                survey_line(&budget, *sources, product);
            if (product == 809 && potatoes < 4) {
                sites[potatoes][0] = word(*sources, 10);
                sites[potatoes++][1] = word(*sources, 12);
            }
            has_smith |= product == 1019;
            hunters += product == 805;
            if (product == 1060) {
                supply.stills++;
                supply.queued += word(*sources, 0x28);
            }
            built |= has_industry(product);
            farms |= farms_present(product);
        }
    int smoke = 0, smith = 0, essential = 0, garden_checked = 0;
    u32 checked = 0, recovery = 0;
    int planned = 0;
    u32 mask = 0;
    /* Rotate the three searches across districts, including newly
       connected outposts. Use the same deterministic order on every PC. */
    u32 count = (u32)(last - markets);
    u32 turn = accounts(city)->district++;
    u32 start = turn % count;
    for (u32 k = 0; k < count && checked < 3; k++) {
        u32 index = (start + k) % count;
        void *hub = markets[index];
        if (!hub || ptr(hub, 0x18) != city)
            continue;
        u32 kind = producer_id(hub);
        if (kind < 1301 || kind > 1306)
            continue;
        if (!planned) {
            planned = 1;
            mask = unlock_mask(hub);
            plan_needs(&budget, city, mask, &supply);
            if (supply.residents >= 80)
                schedule_lines(&budget, city);
            if (!(mask & BIT(10)))
                built |= has_industry(1052) | has_industry(1053);
            int treasury = (int)call(owner, 0xc8, 0);
            if (mask & BIT(6)) {
                if (!supply.residents && production_outpost(city) &&
                    tropical_crop(ptr(city, 0x20)) && trade_port(city)) {
                    if (treasury >= 1500)
                        establish_outpost(city, seat, tropical_crop(ptr(city, 0x20)), farms, turn);
                    return;
                }
                if (supply.residents >= 80)
                    overseas(city, seat, treasury);
            }
            recovery = recovery_site(city, mask, farms, built, treasury);
            if (supply.residents >= 80 && (mask & BIT(4)) && treasury >= (int)budget.reserve + 900)
                budget.priority = planned_workshop(&budget, city, mask, built, turn);
            if (((u8 *)city)[0x118]) {
                u32 bid = treasury >= 1500 ? relief_bid(city, mask, built) : 0;
                if (treasury >= (int)budget.reserve && supply.residents >= 80 && turn % 3 == 0)
                    bid = forecast_bid(&budget, city, mask, bid);
                /* Give dry taverns alternate passes even if potato farms
                   exist. Food emergencies still take precedence. */
                if (treasury >= 1500 && bid != 1 && bid != 2 &&
                    (recovery == 809 || ((turn & 1) && taverns_dry(city))))
                    bid = SPIRITS_BID;
                if (treasury < (int)budget.reserve && bid > 3 && bid != SPIRITS_BID)
                    bid = 0;
                import_order(city, bid);
                if (mask & BIT(2))
                    construction_trade(city, mask, treasury);
            }
            if (*stock(city, 41) >= 256 && *stock(city, WOOD) >= 256 && complete_market(city, seat))
                return;
            if (treasury >= 1000 && repair_freight(city, seat, turn))
                return;
            if (kind == 1301 && treasury >= (int)budget.reserve + 500 &&
                strengthen_hall(city, hub, seat, mask, treasury))
                return;
            if (turn % 3 == 1 && !recovery && pave_freight(&budget, city, seat, mask, treasury, turn))
                return;
            /* Alternate with potato recovery and services. Keep the
               staple bid on the books while looking for a site. */
            if ((turn & 1) && lost_hunter(city, mask, hunters, treasury))
                recovery = 805;
            if (recovery != 805 && (turn & 3) == 2 &&
                extend_market(city, seat, mask, treasury, PRODUCE_STAND))
                return;
            if (recovery != 805 && serve_outskirts(city, seat, mask, treasury))
                return;
            if (recovery != 805 && potatoes && *stock(city, SPIRITS) < 6 * 256 && treasury >= 500) {
                for (u32 j = 0; j < potatoes; j++)
                    if (plant_potatoes(city, seat, sites[j][0], sites[j][1]))
                        return;
            }
            /* A missing ingredient or an impossible site must not
               monopolize every pass or trigger continual rebuilding. */
            if (((turn & 1) && recovery != 805) || (recovery == 809 && accounts(city)->garden_wait))
                recovery = 0;
            if (!recovery && !(turn & 1) && expand_spirits(city, mask, potatoes, &supply, treasury))
                recovery = 1060;
            if (treasury >= 1000 && *stock(city, TOOLS) >= 256 && *stock(city, WOOD) >= 256) {
                if ((*stock(city, FRESH_MILK) || *stock(city, FRESH_EGGS) || *stock(city, CHEESE_WHEEL)) &&
                    (mask & BIT(3)) && market_shop(city, seat, DAIRY_STAND))
                    return;
                if ((*stock(city, BREAD) || *stock(city, PASTRIES)) &&
                    (mask & BIT(4)) && market_shop(city, seat, BAKER_STAND))
                    return;
            }
            if (!recovery && pioneer_service(city, seat, mask))
                return;
            /* Convert purchased iron into tools before spending the last
               construction supplies. Leave the existing smiths in charge. */
            smith = !has_smith && (mask & BIT(6)) && *stock(city, IRON) >= 3 * 256 &&
                    *stock(city, TOOLS) >= 3 * 256 && *stock(city, TOOLS) < 20 * 256 &&
                    *stock(city, BRICKS) >= 8 * 256 && *stock(city, WOOD) >= 8 * 256 &&
                    treasury >= 2000;
            if (!recovery && !smith && (mask & BIT(6)) && treasury >= 1500 &&
                *stock(city, TOOLS) >= 3 * 256 && *stock(city, WOOD) >= 6 * 256 &&
                *stock(city, 30) + *stock(city, SPICES) >= 256 && market_shop(city, seat, 1315))
                return;
            /* The first processed dish is needed for citizen promotion.
               Use surplus game before ordering more field crops. */
            smoke = *stock(city, BARRELS) >= 256 && (mask & BIT(6)) && !(built & has_industry(1042)) &&
                    *stock(city, TOOLS) >= 3 * 256 && *stock(city, WOOD) >= 12 * 256 &&
                    *stock(city, GAME) >= 8 * 256 && treasury >= 1500;
            /* Add homes only where residents can shop. Keep
               timber for construction and avoid crowds during a shortage. */
            /* A full nine-house district stops at 72 pioneers. Sixteen
               eight-person homes can reach both pioneer service gates. */
            u32 limit = (mask & BIT(4)) ? 38 : 16;
            /* Reserve alternate turns for the supply chain of the
               first citizen district. A bad site cannot starve housing. */
            essential = (turn & 1) && (mask & BIT(4)) && treasury >= 2400 &&
                        *stock(city, TOOLS) >= 8 * 256 && *stock(city, WOOD) >= 16 * 256 &&
                        basic_food(city) >= 6 * 256;
            if (!essential && !recovery && !smith && !smoke && (mask & BIT(1)) && basic_food(city) >= 12 * 256 &&
                *stock(city, WOOD) >= 15 * 256 && *stock(city, 33) >= 2 * 256 &&
                *stock(city, 27) >= 256 && *stock(city, TOOLS) >= 4 * 256 &&
                treasury >= (int)budget.reserve + 500 && housing(city, seat, limit))
                return;
            if (!essential && !recovery && !smith && !smoke) {
                if (treasury < (int)budget.reserve + 600 ||
                    *stock(city, TOOLS) < 12 * 256 || *stock(city, WOOD) < 20 * 256)
                    return;
                /* Keep a larger reserve for essential deliveries while
                   sales fall substantially short of existing expenses. */
                u32 sales = *(u32 *)((u8 *)city + 0x750) / 7;
                u32 cost = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
                if ((mask & BIT(4)) && treasury < (sales + 60 < cost ? 8000 : 4000))
                    return;
            }
        }
        u32 workshop = recovery ? recovery : smith ? 1019 : smoke ? 1042 : 0;
        /* Alternate with the original rotating search. A missing site or
           unavailable material must not starve other viable industries. */
        if (!workshop && budget.priority && turn % 3 != 2)
            workshop = budget.priority;
        if (!workshop && essential)
            workshop = priority_workshop(city, mask, built, turn / 2);
        if (!workshop)
            workshop = essential ? choose_industry(city, mask, built, 1) : next_industry(city, mask, built);
        if (!recovery && (workshop == 1001 || workshop == 1022 || workshop == 1023) &&
            (int)call(owner, 0xc8, 0) < 2000)
            workshop = 0;
        u32 farm = (recovery || smith || smoke) ? 0 : next_farm(city, mask, farms, 0);
        if (farm == 825 && !garden_checked && accounts(city)->garden_attempts) {
            garden_checked = 1;
            if (reclaim_garden(city, seat, markets, count, start))
                return;
        }
        if (!farm && !workshop)
            return;
        u32 urgent = farm == 809 || farm == 825 || farm == 812 || farm == 813 ||
                     (farm == 827 && !essential);
        /* Look around three inland halls for high priority workshops.
           The port still participates in orders and town planning. */
        if (!(kind & 1) && (recovery ? recovery != 809 : smith || smoke || essential))
            continue;
        checked++;
        /* Search only the immediate market district. The native command
           can reallocate vectors, so return immediately after a purchase. */
        u32 skip = 0;
        while (farm || workshop) {
            u32 id;
            if (workshop && !urgent) {
                id = workshop;
                workshop = 0;
            } else {
                id = farm;
                skip |= farms_present(id);
                farm = next_farm(city, mask, farms, skip);
                urgent = 0;
            }
            int margin = essential || recovery ? 8 : 6;
            /* Search the closest streets first rather than the north
               corner of every district. Keep the bounded hall rotation. */
            for (int r = 0; r <= margin; r++)
                for (int dy = -r; dy <= r; dy++)
                    for (int dx = -r; dx <= r; dx++) {
                        if (dx != -r && dx != r && dy != -r && dy != r)
                            continue;
                        if (industry_site(city, id, word(hub, 10) + dx, word(hub, 12) + dy, seat)) {
                            if (!farms_present(id))
                                defer_workshop(city, id);
                            return;
                        }
                    }
            if (!recovery && !smith && !smoke && !farms_present(id))
                defer_workshop(city, id);
        }
    }
}
