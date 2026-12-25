#pragma once
#include "port.h"
#include "naval.h"
#include "prospect.h"
/* The market page has 77 pixels under the upgrade row. Use the same
   product frames and labels as the stock view. Only the cursor is local. */
enum { GOODS_TAB = HALL_STATS + STATS_PARTS, LIMIT_FIRST = GOODS_TAB + 4, SURVEY_FIRST = LIMIT_FIRST + 15, SURVEY_CELLS = 27, PORT_END = SURVEY_FIRST + SURVEY_CELLS };
static u8 *port_cursor(void *v) { return (u8 *)v + 0x808; }
static u32 port_icon(void *v, u32 g) {
    if (g >= TOOLS && g <= BEEF)
        return resource(v, "WARENICONS_BAUMATERIAL") + g - TOOLS;
    if (g >= FRESH_MILK)
        return resource(v, "WARENICONS_BEDARF") + 15 + material_index(g) - FRESH_MILK;
    return offer_icon(v, g, 0);
}
static void port_amount(void *v, u32 index, const char *name, u32 value, const char *tip) {
    char buf[16];
    decimal(buf, value);
    int x = 58 + index * 61;
    u32 item = LIMIT_FIRST + 3 + 2 * index;
    label(v, item, x, 607, 61, name);
    label(v, item + 1, x, 632, 61, buf);
    text(widget(v, item + 1), 0x1c9, tip);
}
#include "ledger_view.h"
static void port_status(void *v, void *city, u32 g) {
    u32 n = *stock(city, g), keep = port_limit(city, g, KEEP);
    u32 room = capacity(city), target = port_limit(city, g, REFILL);
    u32 cap = port_limit(city, g, MAKE);
    const u32 *r = port_rule(city, g, 0);
    u32 order = r ? port_code(*r, DEPART) : FREE_SAIL;
    if (target && target < room)
        room = target;
    port_amount(v, 0, "Stock", n / 256, "Town stock");
    port_amount(v, 1, "Load", n > keep ? (n - keep) / 256 : 0,
                n < 256 ? "Empty" : n < keep + 256 ? "Reserved" : "Available for loading");
    port_amount(v, 2, "Room", room >= n ? (room - n) / 256 : 0,
                n + 256 <= room ? "Space for cargo" :
                n + 256 > capacity(city) ? "Warehouse full" : "Target reached");
    const char *reason = freight_status(city,g,n,keep,room,cap);
    if (reason) {
        label(v,LIMIT_FIRST+3,58,607,61,reason);
        text(widget(v,LIMIT_FIRST+3),0x1c9,"Check local supply and cargo orders");
    }
    label(v, LIMIT_FIRST + 2, 60, 658, 180,
          order == ANCHOR ? "Hold in port" : order == ESCORT ? "Sail with escort" : "Sail freely");
    text(widget(v, LIMIT_FIRST + 2), 0x1c9, "Automatic departures");
}
static void port_payments(void *v, void *city) {
    reading(v, GOODS_TAB, 15, 620, 21, resource(v, "PLUS_MOVEMENT"), "Fleet in harbour");
    port_amount(v, 0, "Buy", *(u32 *)((u8 *)city + 0x740) / 7, "Imports per minute");
    port_amount(v, 1, "Sell", *(u32 *)((u8 *)city + 0x744) / 7, "Exports per minute");
    port_amount(v, 2, "Built", *building_payments(city), "Total construction paid");
    label(v, LIMIT_FIRST + 2, 60, 658, 180, "Town supplies");
}
static void port_accounts(void *v, void *city) {
    reading(v, GOODS_TAB, 15, 620, 21, resource(v, "PLUS_MOVEMENT"), "Fleet in harbour");
    u32 income = *(u32 *)((u8 *)city + 0x750) / 7;
    u32 cost = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
    cost += *last_avenue_cost(city);
    port_amount(v, 0, "Sales", income, "Retail per minute");
    char tip[56];
    append(decimal(append(tip, "Upkeep incl. "), *last_avenue_cost(city)), " for avenues/min");
    port_amount(v, 1, "Cost", cost, *last_avenue_cost(city) ? tip : "Upkeep per minute");
    port_amount(v, 2, income >= cost ? "Profit" : "Loss",
                income >= cost ? income - cost : cost - income, "Retail less upkeep");
    label(v, LIMIT_FIRST + 2, 60, 658, 180, "Trade and building");
}
static void fleet_reading(void *v, u32 guns, u32 shot, u32 meals) {
    reading(v, GOODS_TAB, 6, 607, 50, resource(v, "WARENICONS_WAFFEN") + 7, "Armed ships");
    port_amount(v, 0, "Ships", guns, "Armed ships in harbour");
    port_amount(v, 1, "Shot", shot, "Volleys aboard");
    port_amount(v, 2, "Food", meals, "Rations aboard");
    label(v, LIMIT_FIRST + 2, 60, 658, 180, "Market sales");
}
static void harbour_fleet(void *v, void *hub) {
    void *owner = ptr(ptr(hub, 0x18), 0x28);
    void *node = owner ? ptr(owner, 0x2e8) : 0;
    u32 count = 0, shots = 0, meals = 0;
    for (u32 j = 0; node && j < 256; node = ptr(node, 8), j++) {
        void *ship = ptr(node, 16);
        if (!ship || ptr(ship, 0x270) != owner || !((u8 *)ship)[0xce] || !word(ship, 0xc0))
            continue;
        int dx = (int)*(float *)((u8 *)ship + 0x28) - word(hub, 10);
        int dz = (int)*(float *)((u8 *)ship + 0x30) - word(hub, 12);
        if ((u32)(dx + 12) <= 24 && (u32)(dz + 12) <= 24 && dx*dx + dz*dz <= 144) {
            count++;
            shots += ((u8 *)ship)[0x2b9];
            meals += ((u8 *)ship)[0x2ba];
        }
    }
    fleet_reading(v, count, shots, meals);
    if (blockaded(owner,word(hub,10),word(hub,12)))
        label(v,LIMIT_FIRST+2,60,658,180,"Blockade");
}
static void port_draw(void *v, void *hub) {
    if (!widget(v, PORT_END - 1))
        return;
    for (u32 j = HALL_STATS; j < PORT_END; j++)
        hide_part(v, j);
    if (!hub || !ptr(hub, 0x18))
        return;
    u32 selection = *port_cursor(v), g = selection & 127;
    if (selection >= 248 && selection <= 253 && manual_home(hub)) {
        ledger(v,hub,selection);
        return;
    }
    if (selection == 254 && manual_home(hub)) {
        port_payments(v, ptr(hub, 0x18));
        return;
    }
    if (selection == 255 && manual_home(hub)) {
        harbour_fleet(v, hub);
        return;
    }
    if (selection == 128 && manual_home(hub)) {
        port_accounts(v, ptr(hub, 0x18));
        return;
    }
    if (!selectable_good(g) || !manual_home(hub)) {
        hall_flows(v, hub);
        if (manual_home(hub)) {
            Campaign *p=campaign(ptr(hub,0x18));
            reading(v, GOODS_TAB, 5, 615, 21, resource(v, "PLUS_MOVEMENT"), "Domestic supplies");
            if (p->flags & (PROSPERITY | CONQUEST))
                label(v, LIMIT_FIRST+2, 35, 656, 200, p->flags & PROSPERITY ? "Prosperity victory" : "Conquest victory");
        }
        return;
    }
    void *city = ptr(hub, 0x18);
    u32 *r = port_rule(city, g, 0);
    int full = !r && !port_rule(city, g, 1);
    reading(v, GOODS_TAB, 7, 607, 50, port_icon(v, g), good_names[g]);
    label(v, LIMIT_FIRST, 3, 659, 28, "<");
    label(v, LIMIT_FIRST + 1, 32, 659, 28, ">");
    if (selection & 128) {
        port_status(v, city, g);
        return;
    }
    label(v, LIMIT_FIRST + 2, 60, 658, 180, full ? "All slots used" : "Town accounts");
    for (u32 j = 0; j < 3; j++) {
        int x = 60 + 60 * j;
        void *frame = widget(v, GOODS_TAB + 1 + j);
        call(frame, 0xa8, 59, 34, 0);
        number(frame, 0x198, resource(v, "PLUS_ORDER"));
        place(v, GOODS_TAB + 1 + j, x, 627);
        u32 slot = LIMIT_FIRST + 3 + 3 * j;
        label(v, slot, x, 606, 60, j == KEEP ? "Keep" : j == REFILL ? "Fill" : "Make");
        text(widget(v, slot), 0x1c9, j == KEEP ? "Reserve for this town" :
             j == REFILL ? "Unload up to this stock" : "Workshop stock limit");
        char buf[12];
        u32 n = r ? steps[port_code(*r, j)] : 0;
        decimal(buf, n);
        label(v, slot + 1, x + 12, 634, 35, buf);
        label(v, slot + 2, x + 3, 634, 12, "-");
        label(v, LIMIT_FIRST + 12 + j, x + 44, 634, 13, "+");
    }
}
static int edit_port(void *v, void *hub, int x, int y) {
    if (!hub || !widget(v, PORT_END - 1) || !manual_home(hub) ||
        (u32)(y - 605) >= 75 || (u32)x >= 240)
        return 0;
    u8 *cursor = port_cursor(v);
    u32 g = *cursor & 127;
    if ((*cursor == 128 || *cursor == 254) && x < 60) {
        *cursor = 255;
    } else if (*cursor == 128) {
        *cursor = 254;
    } else if (*cursor >= 248 && *cursor <= 254) {
        *cursor = *cursor == 248 ? 0 : *cursor - 1;
    } else if (*cursor == 255) {
        *cursor = 0;
    } else if (!selectable_good(g)) {
        *cursor = TOOLS;
    } else if (x < 60 && y < 656) {
        *cursor ^= 128;
    } else if (x < 60) {
        int back = y >= 656 && x < 32;
        do {
            g = back ? (g <= 1 ? STOCK_END - 1 : g - 1) : (g + 1) % STOCK_END;
        } while (!selectable_good(g));
        *cursor = g | (*cursor & 128);
    } else if ((*cursor & 128) && y >= 656) {
        const u32 *r = port_rule(ptr(hub, 0x18), g, 0);
        u32 next = r ? (port_code(*r, DEPART) + 1) % 3 : ESCORT;
        u32 value = g | (DEPART << 7) | (next << 9);
        if (call(hub, 0x1c0, SET_PORT, value, 0))
            call(commands(v), 0xe0, SET_PORT, value, (uptr)hub);
    } else if (*cursor & 128) {
        *cursor = g;
    } else if (y >= 656) {
        *cursor = 128;
    } else {
        u32 j = (x - 60) / 60;
        const u32 *r = port_rule(ptr(hub, 0x18), g, 0);
        u32 n = r ? port_code(*r, j) : 0;
        n = y < 630 ? 0 : (x % 60 < 25 ? (n ? n - 1 : 0) : smaller(n + 1, 31));
        u32 value = g | (j << 7) | (n << 9);
        if (call(hub, 0x1c0, SET_PORT, value, 0))
            call(commands(v), 0xe0, SET_PORT, value, (uptr)hub);
    }
    port_draw(v, hub);
    redraw_house(v);
    return 1;
}
