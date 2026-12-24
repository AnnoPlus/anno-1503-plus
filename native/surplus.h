#pragma once
/* One adaptive listing per rival port. Preserve native orders, including
   edits made between planning passes. The selector and slot are saved
   beside the existing rotation cursors. Keep the table order stable. */
static const Request goods_for_sale[] = {
    {WOOD, 40, 6}, {33, 14, 50}, {27, 12, 52}, {GAME, 16, 22},
    {SALT, 12, 30}, {HIDES, 16, 16}, {CHARCOAL, 12, 12}, {GRAIN, 16, 20},
    {SPICES, 8, 85}, {30, 8, 82}, {NAILS, 8, 48}, {BARRELS, 6, 44},
    {BOOKS, 8, 152}, {CANDLES, 6, 80}, {PAPER, 8, 60}, {CLAY, 8, 10},
    {QUARRIED_STONE, 8, 14}, {CUT_STONE, 12, 46}, {SAND, 8, 12},
    {GLASS, 8, 60}, {FURNITURE, 6, 100}, {PLANKS, 18, 19}, {STRAW, 8, 16},
    {FISH, 12, 36}, {BEEF, 10, 48}, {POTATO, 10, 30}, {BREAD, 10, 40},
    {FRESH_MILK, 6, 40}, {CHEESE_WHEEL, 4, 76}, {SMOKED_MEAT, 4, 72},
    {SALTED_FISH, 4, 62}, {DRIED_FRUIT, 4, 57}, {FRESH_EGGS, 6, 38},
    {POULTRY, 6, 52}, {CARROTS, 6, 26}, {ONIONS, 6, 24}, {CABBAGE, 6, 27},
    {APPLES, 6, 30}, {PEARS, 6, 33}, {SPICED_MEAT, 5, 96}, {PASTRIES, 5, 84},
    {TALLOW, 6, 44}, {SPIRITS, 12, 40}, {BEER, 8, 68}, {RUM, 8, 88}
};
enum { OFFERS = sizeof(goods_for_sale) / sizeof(*goods_for_sale) };
_Static_assert(OFFERS < 64 && SELL_SLOTS <= 8, "Saved sale selector");

static Quote sale_terms(u32 index, int discount) {
    Request r = goods_for_sale[index];
    return (Quote){(u16)(r.price - (discount ? r.price / 10 : 0)), r.g, r.tons * 256u};
}
static int same_terms(const Quote *q, Quote t) {
    return q->good == t.good && q->price == t.price && q->target == t.target;
}
static void plan_surplus(void *city) {
    u32 buys = ((u8 *)city)[0x118], sells = ((u8 *)city)[0x1a8];
    if (!sells || sells > SELL_SLOTS || buys > BUY_SLOTS)
        return;
    Accounts *book = accounts(city);
    u32 slot = sells;
    Quote *old = 0;
    if (book->offer && book->offer <= OFFERS && book->ask_slot < sells) {
        Quote *q = port_entry(city, 1, book->ask_slot);
        if (same_terms(q, sale_terms(book->offer - 1, book->discount))) {
            old = q;
            slot = book->ask_slot;
        }
    }
    book->offer = 0;
    for (u32 j = 0; j < sells && slot == sells; j++)
        if (!port_entry(city, 1, j)->good)
            slot = j;
    if (slot == sells)
        return;

    Waste loss = forecast(city, book->climate);
    u32 best = OFFERS, score = 0, cap = capacity(city);
    for (u32 i = 0; i < OFFERS; i++) {
        Quote t = sale_terms(i, 0);
        u32 g = t.good, have = *stock(city, g);
        int current = old && old->good == g;
        /* List six spare tonnes, then retain down to two. The two
           thresholds avoid churning orders after each cart pickup. */
        if (have < t.target + (current ? 2u : 6u) * 256 ||
            have < rival_floor(city, g) + 2 * 256 || standing_order(city, 0, g))
            continue;
        if (!current && standing_order(city, 1, g))
            continue;
        u32 value = (have - t.target) / 256;
        for (u32 j = 0; j < PERISHABLE; j++)
            if (perishable[j].good == g)
                value += 2 * loss.lost[j];
        if (current)
            value += 6;
        if (value > score) {
            score = value;
            best = i;
        }
    }
    Quote next = {0};
    if (best != OFFERS) {
        int discount = cap && *stock(city, goods_for_sale[best].g) >= cap - cap / 4;
        next = sale_terms(best, discount);
        book->offer = best + 1;
        book->ask_slot = slot;
        book->discount = discount;
    }
    if (old) {
        if (same_terms(old, next))
            return;
        ((Method)ptr(ptr(city, 0), 0x120))(city, 1, old->good, 255);
        *old = (Quote){0};
    }
    if (next.good) {
        *port_entry(city, 1, slot) = next;
        ((Method)ptr(ptr(city, 0), 0x120))(city, 1, next.good, slot);
    }
}

/* The native planner occasionally clears the entire sales page while
   refreshing it. Restore only our own still-valid, now vacant slot. */
static void refresh_surplus(void *city) {
    Accounts *book = accounts(city);
    u32 count = ((u8 *)city)[0x1a8];
    if (!book->offer || book->offer > OFFERS || count > SELL_SLOTS || book->ask_slot >= count)
        return;
    Quote *slot = port_entry(city, 1, book->ask_slot);
    Quote t = sale_terms(book->offer - 1, book->discount);
    if (slot->good) {
        if (!same_terms(slot, t))
            book->offer = 0;
        return;
    }
    u32 have = *stock(city, t.good);
    if (have < t.target + 2 * 256 || have < rival_floor(city, t.good) + 2 * 256 ||
        standing_order(city, 0, t.good) || standing_order(city, 1, t.good)) {
        book->offer = 0;
        return;
    }
    *slot = t;
    ((Method)ptr(ptr(city, 0), 0x120))(city, 1, t.good, book->ask_slot);
}
