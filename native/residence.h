#include "advancement.h"
#include "construction.h"
#include "campaign.h"

#define HOUSE_VIEW_VTABLE 0xb1758u
#define HALL_VIEW_VTABLE 0xafef8u
typedef iptr (*Mouse)(void *, u32, u32, int, int);
typedef iptr (*Build)(void *, u32, void *, u32, void *, u32);

static iptr original(void *v, u32 rva, uptr a, uptr b, uptr c) {
    return ((Method)((uptr)ptr(v, 0) - HOUSE_VIEW_VTABLE + rva))(v, a, b, c);
}
static iptr hall_original(void *v, u32 rva, uptr a, uptr b, uptr c) {
    return ((Method)((uptr)ptr(v, 0) - HALL_VIEW_VTABLE + rva))(v, a, b, c);
}
/* Append controls after each view’s original child vector.
   The production panel helper creates six pictures and then labels. */
enum { HOME_PART = 7, HALL_PART = 4, UPGRADE_PARTS = 11, HOME_EXTRA = 2 * EXTRA_COUNT };
_Static_assert(HALL_STATS == HALL_PART + UPGRADE_PARTS + HOME_EXTRA, "Hall bill overlaps ledger");
#include "house_panel.h"
static void clear_upgrade(void *v, u32 start) {
    for (u32 j = 1; j < UPGRADE_PARTS + HOME_EXTRA; j++)
        hide_part(v, start + j);
}

typedef struct {
    u16 id, x, y, direction, flags;
} Placement;
_Static_assert(sizeof(Placement) == 10, "Native building command record");

static u32 building_id(void *job) { return control(ptr(job, 0x20), 0x88, 0); }
static void *definition(void *job, u32 id) {
    void *world = ptr(ptr(ptr(job, 0x18), 0x20), 0x38);
    void *defs = (void *)call(world, 0x38, 0, 0, 0);
    return (void *)call(defs, 0xe8, id, 0, 0);
}
static void *commands(void *v) { return (void *)call(ptr(v, 0x7e8), 0x140, 0, 0, 0); }
static int upgrade_home(void *v, void *job, int apply) {
    const u8 *needs = ptr(job, 0x48);
    if (!manual_home(job) || !full_home(job, needs) || !call(job, 0x1c0, UPGRADE_HOME, needs[0], 0))
        return 0;
    if (apply)
        call(commands(v), 0xe0, UPGRADE_HOME, needs[0], (uptr)job);
    return 1;
}
static int upgrade_market(void *v, void *job, int apply) {
    u32 id = building_id(job);
    if ((id != 1301 && id != 1303) || !(unlocks(job) & BIT(id == 1301 ? 5 : 12)))
        return 0;
    void *city = ptr(job, 0x18);
    Placement p = {id + 2, word(job, 10), word(job, 12), control(job, 0xd0, 0), 0};
    /* The preview computes placement quality at +8. The command then
       rechecks the placement with bit 24 and that computed value. */
    if (!call(city, 0x148, (uptr)&p, 0, 0) || p.id != id + 2)
        return 0;
    if (apply) {
        void *client = commands(v);
        ((Build)ptr(ptr(client, 0), 0xb0))(client, 6, &p, 1, city, 0);
    }
    return 1;
}
static void upgrade_row(void *v, void *job, int hall) {
    u32 start = hall ? HALL_PART : HOME_PART;
    if (!widget(v, start + UPGRADE_PARTS - 1 + HOME_EXTRA))
        return;
    clear_upgrade(v, start);
    if (!job || !manual_home(job))
        return;
    u32 id = building_id(job);
    if (hall ? (id != 1301 && id != 1303) : (id < 500 || id >= 580))
        return;
    u32 next = hall ? id + 2 : 20 * (id / 20 + 1);
    void *def = definition(job, next);
    if (!def)
        return;
    int ready = hall ? upgrade_market(v, job, 0) : upgrade_home(v, job, 0);
    u32 cell = hall ? (id == 1301 ? 6 : 10) : 0;
    void *button = widget(v, start + 1);
    number(button, 0x198, resource(v, "THUMBNAILDIVERSES") + 3 * cell + (ready ? 0 : 2));
    text(button, 0x1c9, hall ? "Upgrade main market building" :
        unmet(ptr(job,0x18),(id-500)/20) ? service_name(unmet(ptr(job,0x18),(id-500)/20)) : "Upgrade house");
    place(v, start + 1, hall ? 14 : UPGRADE_X, hall ? 532 : UPGRADE_Y);
    if (hall) {
        u32 price = control(def, 0x1a0, 1);
        char buf[16];
        append(decimal(buf, price), " G");
        label(v, start + 10, 5, 584, 62, buf);
    }
    u32 count = 0;
    u32 costs[4 + EXTRA_COUNT] = {0};
    for (u32 j = 0; j < 4; j++) {
        costs[j] = (u32)call(def, 0x1a0, 0, 41 + j, 0);
        count += costs[j] != 0;
    }
    if (hall) {
        Masonry b = masonry(next);
        u8 extra[] = {b.nails, b.planks, b.stone, b.glass, b.furniture};
        for (u32 j = 0; j < EXTRA_COUNT; j++) {
            costs[4 + j] = 256 * extra[j];
            count += !!extra[j];
        }
    } else {
        u32 tier = (id - 500) / 20;
        for (u32 j = 0; j < EXTRA_COUNT; j++) {
            costs[4 + j] = 256 * upgrade_extra(tier, extras[j]);
            count += !!costs[4 + j];
        }
    }
    int compact = count > 4, split = count > (hall ? 5 : 6);
    int columns = split ? (count + 1) / 2 : count;
    int size = split ? 22 : compact ? 27 : hall ? 50 : 39;
    int step = split ? 34 : compact ? 29 : hall ? 55 : 42;
    int left = hall ? 150 - columns * step / 2 : 94 - columns * step / 2 + (split ? 6 : 0);
    count = 0;
    for (u32 j = 0; j < 4 + EXTRA_COUNT; j++) {
        u32 amount = costs[j];
        if (!amount)
            continue;
        int x = left + step * (count % columns);
        /* Anno repaints the hall ledger through y=523. Two 42px rows
           fit between that clip and the flow counters starting at 611. */
        int y = hall ? (split ? 527 + 42 * (count / columns) : 532)
                     : split ? 597 + 41 * (count / columns) : compact ? 616 : 610;
        count++;
        u32 picture = start + (j < 4 ? 2 + j : UPGRADE_PARTS + j - 4);
        u32 quantity = start + (j < 4 ? 6 + j : UPGRADE_PARTS + EXTRA_COUNT + j - 4);
        void *icon = widget(v, picture);
        call(icon, 0xa8, size, size, 0);
        u32 g = j < 4 ? 41 + j : hall && j == 5 ? PLANKS : extras[j - 4];
        if (hall && g == PLANKS && !compact) {
            /* The 50px icon is part of Anno's regular goods atlas. */
            extra_image(v, picture, g);
        } else {
            const char *atlas = split ? "PLUS_MASONRY" : compact ? "PLUS_COST" :
                                hall ? "WARENICONS_BAUMATERIAL" : "PLUS_MATERIAL";
            number(icon, 0x198, g == PLANKS ? resource(v, split ? "PLUS_BOARD_SMALL" : "PLUS_JOINERY")
                                            : resource(v, atlas) + j);
        }
        text(icon, 0x1c9, good_names[g]);
        place(v, picture, x, y);
        char buf[16];
        decimal(buf, (amount + 255) / 256);
        label(v, quantity, x, hall ? y + size : split ? y + 22 : 652, size, buf);
    }
}
static int hit(void *v, u32 idx, int x, int y) {
    void *w = widget(v, idx);
    return w && (u32)(x - origin(v, 0x6f8) - (idx == HOME_PART + 1 ? UPGRADE_X : 14)) < 50 &&
           (u32)(y - origin(v, 0x6fc) - (idx == HOME_PART + 1 ? UPGRADE_Y : 532)) < 50;
}
static void redraw_house(void *v);
EXPORT iptr stand_mouse(void *v, u32 event, u32 flags, int x, int y) {
    void *job = ptr(v, 0x7f8);
    if (event == 1 && job && widget(v, COUNTER_END - 1) && market_kind(job) < RETAIL_KINDS) {
        int left = x - origin(v, 0x6f8), top = y - origin(v, 0x6fc) - 4;
        u32 kind = market_kind(job), page = counter_page(v, kind);
        if (kind >= TOWN_MARKET && top >= 526 && top < 584 && left >= 12 &&
            left < 240 && (left - 12) % 57 < 50) {
            *market_page(v) = (left - 12) / 57;
            stand_food(v, job);
            redraw_house(v);
            return 0;
        }
        for (u32 j = 0; j < offer_count(page); j++) {
            CounterCell cell = counter_cell(page, j);
            if ((u32)(left - cell.x) < 50 && (u32)(top - cell.y) < 50) {
                u32 slot = offer_slot(kind, page, j);
                u32 value = slot | ((blocked_sales(job) & BIT(slot)) ? 0 : (kind < FOOD_COUNTERS ? 16 : 32));
                call(commands(v), 0xe0, SET_OFFER, value, (uptr)job);
                return 0;
            }
        }
    }
    return ((Mouse)((uptr)ptr(v, 0) - 0xa6b20 + 0x52e50))(v, event, flags, x, y);
}
/* Use the same dirty rectangle as Anno's own house refresh. Its native
   path only repaints when the number of goods or services changes. The
   details toggle changes the whole grid without changing those counts. */
static void redraw_house(void *v) {
    int x = origin(v, 0x6f8), y = origin(v, 0x6fc);
    int area[4] = {x, y, x + origin(v, 0x704), y + origin(v, 0x708)};
    call(ptr(v, 0x6c8), 0x120, (uptr)area, 1, 1);
}
EXPORT iptr house_mouse(void *v, u32 event, u32 flags, int x, int y) {
    if (event == 1 && food_hit(x - origin(v, 0x6f8), y - origin(v, 0x6fc)) &&
        widget(v, FOOD_END - 1) && ptr(v, 0x808)) {
        *expanded(v) ^= 1;
        home_food(v, ptr(v, 0x808));
        redraw_house(v);
        return 0;
    }
    if (event == 1 && hit(v, HOME_PART + 1, x, y)) {
        void *h = ptr(v, 0x808);
        if (h)
            upgrade_home(v, h, 1);
        return 0;
    }
    return ((Mouse)((uptr)ptr(v, 0) - HOUSE_VIEW_VTABLE + 0x42d90))(v, event, flags, x, y);
}
#include "port_view.h"
EXPORT iptr hall_mouse(void *v, u32 event, u32 flags, int x, int y) {
    if (event == 1 && edit_port(v, ptr(v, 0x7f8), x - origin(v, 0x6f8), y - origin(v, 0x6fc)))
        return 0;
    if (event == 1 && hit(v, HALL_PART + 1, x, y)) {
        void *job = ptr(v, 0x7f8);
        if (job)
            upgrade_market(v, job, 1);
        return 0;
    }
    return ((Mouse)((uptr)ptr(v, 0) - HALL_VIEW_VTABLE + 0x77400))(v, event, flags, x, y);
}
EXPORT void food_position(void *v) {
    hide_part(v, HOME_PART);
    place(v, 3, 172, 67);
    place(v, 4, 172, 102);
}
static void hide(void *v) { clear_upgrade(v, HOME_PART); home_food(v,0); }
EXPORT void food_refresh(void *v) {
    food_position(v);
    void *h = ptr(v, 0x808);
    if (h)
        original(v, 0x804a0, (uptr)h, 0, 0);
    upgrade_row(v, h, 0);
    home_food(v,h);
}
EXPORT iptr food_create(void *v, uptr a, uptr b, uptr c) {
    iptr result = original(v, 0x80ee0, a, b, c);
    if ((int)result >= 0) {
        add_children(v, HOME_PART, UPGRADE_PARTS);
        /* Native count fields are 55 px wide and left-aligned by default. */
        for (u32 i = 3; i <= 4; i++)
            if (widget(v, i))
                number(widget(v, i), 0x1c6, 2);
        *expanded(v) = 0;
        append_readings(v, HOME_PART + UPGRADE_PARTS, EXTRA_COUNT, HOME_EXTRA);
        append_readings(v, FOOD_ROW, FOOD_VARIETY - FOOD_ROW, FOOD_END - FOOD_ROW);
    }
    return result;
}
EXPORT iptr hall_create(void *v, uptr a, uptr b, uptr c) {
    iptr result = hall_original(v, 0x77560, a, b, c);
    if ((int)result >= 0) {
        add_children(v, HALL_PART, UPGRADE_PARTS);
        append_readings(v, HALL_PART + UPGRADE_PARTS, EXTRA_COUNT, HOME_EXTRA);
        append_readings(v, HALL_STATS, STATS_IMAGES, STATS_PARTS);
        append_readings(v, GOODS_TAB, 4, SURVEY_FIRST - GOODS_TAB);
        append_readings(v, SURVEY_FIRST, SURVEY_CELLS, SURVEY_CELLS);
        *port_cursor(v) = 0;
    }
    return result;
}
EXPORT iptr hall_select(void *v, uptr a, uptr b, uptr c) {
    int selected = select_building(v, (void *)a);
    if (!selected && !ptr(v, 0x7f8))
        *(void **)((u8 *)v + 0x800) = 0;
    iptr result = hall_original(v, 0x772c0, a, b, c);
    *port_cursor(v) = 0;
    port_draw(v, selected ? (void *)a : 0);
    if (selected) {
        upgrade_row(v, (void *)a, 1);
        redraw_house(v);
    } else
        clear_upgrade(v, HALL_PART);
    return result;
}
EXPORT iptr hall_update(void *v, uptr a, uptr b, uptr c) {
    if (!ptr(v, 0x7f8))
        return 0;
    iptr result = hall_original(v, 0x77170, a, b, c);
    upgrade_row(v, ptr(v, 0x7f8), 1);
    port_draw(v, ptr(v, 0x7f8));
    return result;
}

/* A world broadcast precedes the first selection after a reload.
   The original setter forwards the world but retains the previous home.
   Both native refresh paths assume the home is still alive. */
EXPORT iptr food_set_house(void *v, uptr a, uptr b, uptr c) {
    u32 kind = a ? control((void *)a, 0x30, 0) : 0;
    int changed = kind != 0x1a00 || ptr(v, 0x808) != (void *)a;
    if (changed)
        *expanded(v) = 0;
    if (!a || kind == 0x1000)
        *(void **)((u8 *)v + 0x808) = 0;
    iptr result = a ? original(v, 0x804a0, a, b, c) : 0;
    if (kind == 0x1a00) {
        food_refresh(v);
        if (changed)
            redraw_house(v);
    } else
        hide(v);
    return result;
}
EXPORT iptr food_tick(void *v, uptr a, uptr b, uptr c) {
    if (a == 1 && !ptr(v, 0x808))
        return original(v, 0x22110, a, b, c);
    iptr result = original(v, 0x80460, a, b, c);
    if (a == 1)
        food_refresh(v);
    return result;
}
EXPORT iptr food_update(void *v, uptr a, uptr b, uptr c) {
    if (!ptr(v, 0x808))
        return 0;
    iptr result = original(v, 0x80490, a, b, c);
    food_refresh(v);
    return result;
}
