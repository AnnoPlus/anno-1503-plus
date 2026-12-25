#pragma once
#include "construction.h"
#include "maintenance.h"

/* tViewBauInfo owns 12 controls including the portrait, both rotation
   buttons, the native price labels and cancel. Append read-only children
   here, never to the build picker or to the simulation object. */
enum {
    BILL_CELL = 12, BILL_GOOD = BILL_CELL + 9, BILL_BOOK = BILL_GOOD + 9,
    BILL_BOARD, BILL_NAIL, BILL_MINUTE, BILL_LESSON, BILL_REPAIR,
    BILL_COUNT, BILL_USE = BILL_COUNT + 9, BILL_END = BILL_USE + 7
};
static iptr bill_original(void *v, u32 offset, uptr a, uptr b, uptr c) {
    return ((Method)((uptr)ptr(v, 0) - 0xa9120 + offset))(v, a, b, c);
}
static void bill_image(void *v, u32 slot, int x, int y, int w, int h, u32 key) {
    void *child = widget(v, slot);
    call(child, 0xa8, w, h, 0);
    number(child, 0x198, key);
    place(v, slot, x, y);
}
static void bill_clock(void *v, u32 slot, int x, int y, u32 period) {
    char buf[12];
    append(decimal(buf, period), ":00");
    bill_image(v, slot, x, y+3, 14, 16, resource(v, "PLUS_HOURGLASS"));
    label(v, BILL_USE + slot - BILL_MINUTE, x+14, y, 44, buf);
}
static void bill_lines(void *v, void *def, u32 id) {
    for (u32 i = BILL_CELL; i < BILL_END; i++)
        hide_part(v, i);
    Masonry b = masonry(id);
    u32 qty[] = {0, 0, 0, 0, b.planks, b.nails, b.stone, b.glass, b.furniture};
    for (u32 j = 0; j < 4; j++) {
        hide_part(v, 5 + j);
        qty[j] = (u32)call(def, 0x1a0, 0, 41 + j, 0) / 256;
    }
    u32 icons = resource(v, "PLUS_COST"), boards = resource(v, "PLUS_JOINERY");
    u32 sprite[] = {icons, icons+1, icons+2, icons+3, boards, icons+4, icons+6, icons+7, icons+8};
    int count = 0;
    for (u32 j = 0; j < 9; j++)
        count += !!qty[j];
    int cols = count <= 4 ? 2 : 3, rows = (count + cols - 1) / cols;
    for (int j = 0, n = 0; j < 9; j++) {
        if (!qty[j])
            continue;
        int row = n / cols, cells = count - row * cols;
        int x = 112 - 33 * (cells < cols ? cells : cols) + 66 * (n % cols);
        int y = 211 + 16 * (3 - rows) + 32 * row;
        char buf[12];
        decimal(buf, qty[j]);
        bill_image(v, BILL_CELL+n, x+27, y+1, 35, 25, resource(v, "PLUS_PRICE"));
        bill_image(v, BILL_GOOD+n, x, y, 27, 27, sprite[j]);
        label(v, BILL_COUNT+n, x+27, y+3, 35, buf);
        n++;
    }
    /* Leave the native formatter in charge of both gold values. */
    place(v, 9, 48, 316);
    call(widget(v, 10), 0xa8, 84, 20, 0);
    place(v, 10, 47, 350);
    bill_clock(v, BILL_MINUTE, 140, 349, 1);
    BuildingUpkeep upkeep = building_upkeep(id);
    if (upkeep.books) {
        int y = upkeep.repairs ? 411 : 379;
        bill_image(v, BILL_BOOK, 16, y, 27, 27, icons+5);
        label(v, BILL_USE+3, 44, y+4, 20, "1");
        bill_clock(v, BILL_LESSON, upkeep.repairs ? 120 : 140, y+4, SCHOOL_PERIOD);
    }
    if (upkeep.repairs) {
        int y = 379;
        char group[12] = "/ ";
        decimal(group+2, REPAIR_GROUP);
        bill_image(v, BILL_BOARD, 16, y, 27, 27, boards);
        bill_image(v, BILL_NAIL, 61, y, 27, 27, icons+4);
        label(v, BILL_USE+4, 43, y+4, 16, "1");
        label(v, BILL_USE+5, 88, y+4, 16, "1");
        label(v, BILL_USE+6, 105, y+4, 31, group);
        bill_clock(v, BILL_REPAIR, 140, y+4, REPAIR_PERIOD);
    }
    if (id >= 2500 && id <= 2515 && id != 2509)
        label(v, BILL_USE+3, 12, 386, 196, "Avenue   1 G / 12");
}
static void construction_costs(void *v) {
    if (!widget(v, BILL_END - 1))
        return;
    void *world = ptr(v, 0x7e8);
    void *plan = (void *)call(world, 0x108, 0, 0, 0);
    if (!plan)
        return;
    u32 id = (u32)call(plan, 0xd0, 0, 0, 0);
    void *defs = (void *)call(world, 0x38, 0, 0, 0);
    void *def = (void *)call(defs, 0xe8, id, 0, 0);
    if (!def)
        return;
    bill_lines(v, def, id);
}
EXPORT iptr bill_create(void *v, uptr a, uptr b, uptr c) {
    iptr result = bill_original(v, 0x36670, a, b, c);
    if ((int)result >= 0)
        append_readings(v, BILL_CELL, BILL_COUNT - BILL_CELL, BILL_END - BILL_CELL);
    return result;
}
EXPORT iptr bill_layout(void *v, uptr a, uptr b, uptr c) {
    iptr result = bill_original(v, 0x36210, a, b, c);
    if ((int)result >= 0)
        construction_costs(v);
    return result;
}
EXPORT iptr bill_select(void *v, uptr a, uptr b, uptr c) {
    int selected = (u32)a == 1 && c && *(void **)c == v;
    iptr result = bill_original(v, 0x35e10, a, b, c);
    if (selected)
        construction_costs(v);
    return result;
}
