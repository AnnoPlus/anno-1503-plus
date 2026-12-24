#pragma once

/* The original goods list owns the satisfaction bars, progression tint
   and tooltips for all non-food goods. Services have a separate list. */
EXPORT const u8 *house_need(const u8 *needs, u32 good, u32 mask) {
    if (staple(good) || good >= 96)
        return 0;
    const u8 *records = ptr(needs, 0x118);
    if (!records)
        return 0;
    const u8 *record = records + 26 * good;
    return record[2] < 32 && (mask & BIT(record[2])) ? record : 0;
}

enum {
    FOOD_ROW = HOME_PART + UPGRADE_PARTS + HOME_EXTRA,
    FOOD_TOGGLE,
    FOOD_TRACK,
    SERVICE_DIVIDER,
    COST_DIVIDER,
    FOOD_ICONS,
    FOOD_MARKS = FOOD_ICONS + 5 + DISHES,
    FOOD_VARIETY = FOOD_MARKS + 5 + DISHES,
    FOOD_END,
    HUNGER_X = 175, HUNGER_Y = 149, TRACK_Y = 549,
    UPGRADE_X = 182, UPGRADE_Y = 613
};
/* The view's four alignment bytes between the last texture ID (0x800)
   and the selected home (0x808) are local to this sidebar instance. */
static u8 *expanded(void *v) { return (u8 *)v + 0x804; }
static int food_hit(int x, int y) {
    return ((u32)(x - HUNGER_X) < 50 && (u32)(y - HUNGER_Y) < 50) ||
           ((u32)(x - 8) < 226 && (u32)(y - (TRACK_Y - 10)) < 41);
}
static void house_image(void *v, u32 slot, int x, int y, int w, int h, const char *name, u32 frame) {
    void *part = widget(v, slot);
    call(part, 0xa8, w, h, 0);
    number(part, 0x198, resource(v, name) + frame);
    place(v, slot, x, y);
}
static void home_tile(void *v, u32 i, u32 good, int served, int missing, int x, int y) {
    reading(v, FOOD_ICONS + i, x, y, 50, offer_icon(v, good, !served), good_names[good]);
    if (missing && !served)
        house_image(v, FOOD_MARKS + i, x, y, 50, 50, "PLUS_GROUP", 0);
}
static void food_grid(void *v, Diet d) {
    static const u8 order[] = {VEG, ONION, GREENS, EGGS, CHICKEN, MILK, SALTED, SMOKED,
                               CHEESE, FRUIT, PEAR, DRIED, SPICED, PASTRY};
    static const u8 basics[] = {FISH, GAME, POTATO, BEEF, BREAD};
    u32 count = d.tier == 0 ? 3 : d.tier == 1 ? 4 : 5;
    u32 missing = group_goal[next_tier(d)] & ~d.groups;
    u32 slot = 0;
    for (u32 i = 0; i < count; i++) {
        u32 g = basics[i];
        home_tile(v, slot++, g, d.served & food_bit(g), missing & staple_groups(g),
                  (count == 3 ? 43 : 15) + 55 * (i % 4), 247 + 59 * (i / 4));
    }
    for (u32 i = 0; i < DISHES; i++) {
        u32 j = order[i];
        if (d.tier < recipes[j].tier)
            continue;
        int x = d.tier == 1 ? 43 + 55 * (i % 3) : 15 + 55 * (slot % 4);
        int y = d.tier == 1 ? 306 + 59 * (i / 3) : 247 + 59 * (slot / 4);
        if (!d.tier) {
            x = 15 + 55 * (slot - count);
            y = 306;
        }
        home_tile(v, slot++, recipes[j].ingredient, d.dishes & BIT(j),
                  missing & recipes[j].groups, x, y);
    }
}
static void home_panel(void *v, Diet d, int detail) {
    u32 target = next_tier(d), goal = variety_goal[target], filled = smaller(goal, d.variety);
    /* Each tier's track has one frame for each count, including zero. */
    u32 frame = filled;
    for (u32 i = 1; i < target; i++)
        frame += variety_goal[i] + 1;
    house_image(v, FOOD_ROW, HUNGER_X, HUNGER_Y, 50, 50, "PLUS_HUNGER",
                (smaller(d.rating, 128) * 48 + 64) / 128);
    house_image(v, FOOD_TOGGLE, 8, TRACK_Y - 6, detail ? 26 : 28, 37,
                detail ? "SLIDER_MINUS" : "SLIDER_PLUS", 0);
    house_image(v, FOOD_TRACK, 36, TRACK_Y, 153, 23, "PLUS_VARIETY", frame);
    char buf[16];
    decimal(append(decimal(buf, filled), "/"), goal);
    label(v, FOOD_VARIETY, 189, TRACK_Y + 1, 49, buf);
    if (detail) {
        /* Native meters draw directly to the screen. Suppress the cells
           instead of moving a populated list outside the panel. */
        number(widget(v, 5), 0x1b4, 0);
        number(widget(v, 6), 0x1b4, 0);
        food_grid(v, d);
    } else {
        u32 goods = *(const u32 *)((u8 *)v + 0x7f0);
        u32 services = *(const u32 *)((u8 *)v + 0x7f4);
        place(v, 5, 15, 279);
        place(v, 6, 15, services > 4 ? 424 : 448);
        number(widget(v, 5), 0x1b4, goods);
        number(widget(v, 6), 0x1b4, services);
        house_image(v, SERVICE_DIVIDER, 35, 407, 174, 13, "VIEWINFOSCHIFFMAIN_SEPERATOR", 0);
    }
    if (d.tier < 4)
        house_image(v, COST_DIVIDER, 35, 584, 174, 13, "VIEWINFOSCHIFFMAIN_SEPERATOR", 0);
}
static void home_food(void *v, void *h) {
    if (!widget(v, FOOD_END - 1))
        return;
    for (u32 j = FOOD_ROW; j < FOOD_END; j++)
        hide_part(v, j);
    if (!h)
        return;
    const u8 *needs = ptr(h, 0x48);
    if (!needs || needs[0] > 4)
        return;
    Diet d = measure(h, unlocks(h));
    d.tier = needs[0]; /* Empty houses have no delivery history yet. */
    home_panel(v, d, *expanded(v));
    u32 missing=unmet(ptr(h,0x18),d.tier);
    if (missing && !*expanded(v)) {
        u32 i=0;
        while (i<5 && !(missing & (1u<<i))) i++;
        house_image(v,FOOD_ICONS,106,398,27,27,"PLUS_CIVIC",i);
        text(widget(v,FOOD_ICONS),0x1c9,service_name(missing));
    }
}
