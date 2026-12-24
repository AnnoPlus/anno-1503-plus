#pragma once
/* Readouts use native images and labels. Sale clicks go through the
   stand command, never the warehouse order handlers. */
enum { HALL_STATS = 15, STATS_IMAGES = 8, STATS_PARTS = 14 };
static void append_readings(void *v, u32 start, u32 pictures, u32 count) {
    if (widget(v, start) || !widget(v, start - 1))
        return;
    for (u32 j = 0; j < count; j++) {
        int image = j < pictures;
        void *w = 0;
        if ((int)call(v, 0x178, image ? 0xb17 : 0xb1c, (uptr)&w, (uptr)ptr(v, 0x6c8)) < 0 || !w ||
            (u32)call(v, 0x50, (uptr)w, start + j, 0) != start + j)
            return;
        call(w, 0x80, 0, 0, 0);
        call(w, 0x58, (uptr)ptr(v, image ? 0x710 : 0x730), 0, 0);
        Value owner;
        clear(&owner, sizeof(owner));
        owner.value = (uptr)v;
        call(w, 0xa0, 0x19d, (uptr)&owner, 0);
        if (!image)
            number(w, 0x1c6, 2);
        hide_part(v, start + j);
    }
}
static void reading(void *v, u32 slot, int x, int y, int size, u32 texture, const char *tip) {
    void *w = widget(v, slot);
    call(w, 0xa8, size, size, 0);
    number(w, 0x198, texture);
    text(w, 0x1c9, tip);
    place(v, slot, x, y);
}
#include "food_stands.h"
enum {
    COUNTER_ICONS = 16,
    COUNTER_FRAMES = COUNTER_ICONS + COUNTER_SIZE,
    COUNTER_AMOUNTS = COUNTER_FRAMES + COUNTER_SIZE,
    COUNTER_PRICES = COUNTER_AMOUNTS + COUNTER_SIZE,
    COUNTER_END = COUNTER_PRICES + COUNTER_SIZE
};

static u32 offer_icon(void *v, u32 g, int closed) {
    if (g <= 25)
        return resource(v, closed ? "WARENICONS_ROHSTOFF_GREY" : "WARENICONS_ROHSTOFF") + g - 1;
    if (g == BEEF)
        return resource(v, closed ? "WARENICONS_BAUMATERIAL_GREY" : "WARENICONS_BAUMATERIAL") + 4;
    return resource(v, closed ? "WARENICONS_BEDARF_GREY" : "WARENICONS_BEDARF") +
           (g >= FRESH_MILK ? 15 + g - FRESH_MILK : g - 26);
}
static void stand_food(void *v, void *job) {
    if (!job || !widget(v, COUNTER_END - 1))
        return;
    u32 kind = market_kind(job);
    /* The original pause hint erases the upkeep line when the mouse
       leaves the button. The lightning bolt shows both states. */
    for (u32 state = 0; state < 2; state++) {
        Value hint;
        clear(&hint, sizeof(hint));
        *(u32 *)&hint = state;
        hint.value = (uptr)(kind < FOOD_COUNTERS ? ""
                            : state              ? "Resume production"
                                                 : "Shut down production");
        call(widget(v, 13), 0xa0, 0x1c9, (uptr)&hint, 0);
    }
    void *layer = widget(v, 2);
    if (kind >= FOOD_COUNTERS) {
        for (u32 j = COUNTER_ICONS; j < COUNTER_END; j++)
            hide_part(v, j);
        number(layer, 0x190, 1);
        call(layer, 0xa8, 20, 47, 0);
        number(layer, 0x198, resource(v, "PROD_INLEFT") + 1);
        place(v, 12, 70, 453);
        place(v, 13, 190, 449);
        return;
    }
    number(layer, 0x190, 0);
    call(layer, 0xa8, 245, 629, 0);
    number(layer, 0x198, resource(v, "PLUS_COUNTER") + kind);
    place(v, 2, 0, 55);
    for (u32 j = 3; j <= 9; j++)
        hide_part(v, j);
    for (u32 j = 15; j < COUNTER_ICONS; j++)
        hide_part(v, j);
    place(v, 12, 70, 614);
    place(v, 13, 190, 615);
    void *city = ptr(job, 0x18);
    u32 frame = resource(v, "MARKTSTAND_RAHMEN_1");
    for (u32 j = 0; j < COUNTER_SIZE; j++) {
        CounterCell cell = counter_cell(j);
        u32 g = menu[kind][j].good;
        int x = cell.x, y = cell.y + 4;
        reading(v, COUNTER_ICONS + j, x, y, 50, offer_icon(v, g, blocked_sales(job) & BIT(j)),
                good_names[g]);
        void *border = widget(v, COUNTER_FRAMES + j);
        call(border, 0xa8, 71, 34, 0);
        number(border, 0x198, frame);
        place(v, COUNTER_FRAMES + j, x - 10, y + 51);
        char buf[16];
        u32 count = city ? *stock(city, g) / 256 : 0;
        decimal(buf, count);
        label(v, COUNTER_AMOUNTS + j, x, y + 30, count >= 100 ? 36 : 22, buf);
        decimal(buf, counter_quote(kind, g));
        label(v, COUNTER_PRICES + j, x + 15, y + 58, 40, buf);
    }
}
static void top_flows(void *v, u32 row, const u32 *values) {
    u32 used = 0;
    for (u32 col = 0; col < 3; col++) {
        u32 best = 0, selected = 0;
        for (u32 j = 0; j < PERISHABLE; j++)
            if (!(used & BIT(j)) && values[j] > best) {
                best = values[j];
                selected = j;
            }
        if (!best)
            return;
        used |= BIT(selected);
        u32 slot = row * 3 + col;
        int x = 28 + 72 * col, y = 611 + 34 * row;
        if (!col)
            reading(v, HALL_STATS + row, 5, y + 4, 21, resource(v, "PLUS_MOVEMENT") + row,
                    row ? "Spoilage" : "Market sales");
        reading(v, HALL_STATS + 2 + slot, x, y, 27, resource(v, "PLUS_PERISHABLE") + selected,
                good_names[perishable[selected].good]);
        /* A window spans 32768 game ticks, or 65.536 simulation seconds. */
        u32 seconds = (16777 + best / 2) / best;
        char buf[16];
        char *end = decimal(buf, seconds / 60);
        *end++ = ':';
        *end++ = (char)('0' + seconds / 10 % 6);
        *end++ = (char)('0' + seconds % 10);
        *end = 0;
        label(v, HALL_STATS + STATS_IMAGES + slot, x + 27, y + 4, 45, buf);
    }
}
static void hall_flows(void *v, void *hub) {
    if (!widget(v, HALL_STATS + STATS_PARTS - 1))
        return;
    for (u32 i = 0; i < STATS_PARTS; i++)
        hide_part(v, HALL_STATS + i);
    void *city = hub ? ptr(hub, 0x18) : 0;
    if (!city)
        return;
    Accounts *book = accounts(city);
    u32 sold[PERISHABLE];
    for (u32 j = 0; j < PERISHABLE; j++)
        sold[j] = book->previous[j];
    Waste loss = forecast(city, book->climate);
    top_flows(v, 0, sold);
    top_flows(v, 1, loss.lost);
}

/* Only suggest a price when selecting a product for a new order. The
   original order editor, confirmed price and transaction are authoritative. */
static iptr port_price(void *view, u32 good, u32 base, u8 *form) {
    void *city = ptr(view, 0x808);
    *(u16 *)(form + 4) = (u16)suggested_price(city, good, base);
    return *(signed char *)((u8 *)view + 0x814);
}
EXPORT iptr quote_sell(void *view, u32 good, void *quote, u8 *form) {
    return port_price(view, good, word(quote, 12), form);
}
EXPORT iptr quote_buy(void *view, u32 good, void *quote, u8 *form) {
    return port_price(view, good, word(quote, 4), form);
}
