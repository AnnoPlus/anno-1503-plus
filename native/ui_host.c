/* Offline widget recorder. Only the game-owned data and calls are fixtures.
   No Windows DLLs, game process, save files or build artifacts are involved. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "economy.c"
#include "household.h"
#include "food_stands.h"

typedef struct {
    uptr value;
} Value;
typedef struct {
    int x, y, width, height;
    u32 texture, good, arrow, visible_cells;
    char label[64], tip[64];
} View;
static View views[96];
static u16 fixture_job[CITY_BYTES / 2];
static u32 building, enabled, values[5], upgrades;
static const char *names[64];
static u32 resource(void *v, const char *key) {
    for (u32 i = 1; i < 64; ++i) {
        if (!names[i])
            names[i] = key;
        if (!strcmp(names[i], key))
            return i * 1000;
    }
    return 0;
}
static View *widget(void *v, u32 index) {
    if (index >= sizeof views / sizeof *views) {
        fputs("Preview widget capacity exceeded", stderr);
        abort();
    }
    return &views[index];
}
static int origin(void *v, u32 key) { return 0; }
static void number(View *w, u32 key, u32 n) {
    if (key == 0x198)
        w->texture = n;
    if (key == 0x1b4)
        w->visible_cells = n;
    if (key == 0x190)
        w->arrow = 1 + n;
}
static void text(View *w, u32 key, const char *s) {
    snprintf(key == 0x1c4 ? w->label : w->tip, sizeof(w->label), "%s", s);
}
static char *decimal(char *p, u32 n) { return p + sprintf(p, "%u", n); }
static char *append(char *p, const char *s) { return p + sprintf(p, "%s", s); }
static u32 fixture(u32 key, u32 i) {
    switch (key) {
    case 0x88:
        return building;
    case 0x198:
        return values[i];
    case 0x1c8:
        return values[0];
    case 0x1d0:
        return values[2 + i];
    case 0x150:
    case 0x180:
        return 320;
    case 0x1a0:
        return values[4];
    default:
        return 0;
    }
}
static iptr record(void *o, u32 method, uptr a, uptr b, uptr c) {
    View *w = o;
    switch (method) {
    case 0xc0:
        w->x = (int)a;
        w->y = (int)b;
        break;
    case 0xa8:
        w->width = a;
        w->height = b;
        break;
    case 0xf0:
    case 0x38:
    case 0xe8:
        return (iptr)fixture_job;
    case 0x1a0:
        return values[b - 41] * 256;
    case 0xe0:
        if (a == UPGRADE_HOME && b == (building - 500) / 20 && c == (uptr)fixture_job)
            upgrades++;
        return 0;
    case 0x1c0:
    case 0x148:
        return enabled;
    }
    return 0;
}
#define clear(p, n) memset(p, 0, n)
#define manual_home(h) 1
#define full_home(h, n) 1
#define unlocks(h) (enabled ? ~0u : 0u)
#define original view_original
#define ptr(p, k) ((void *)fixture_job)
#define control(o, key, i) fixture(key, i)
#define call record
#include "ui_production.h"
#include "residence.h"
#include "construction_view.h"

/* Exercise the same caption formatter that is used by the LAN selector. */
static void **widgets(unsigned char *s) {
    static void *buttons[8];
    return buttons;
}
static void caption(void **w, int i, const char *s) { text(views + i, 0x1c4, s); }
#include "ui_captions.h"

int main(void) {
    for (u32 i = 1; i < sizeof(good_names) / sizeof(*good_names); ++i)
        if (good_names[i]) printf("good\t%u\t%s\n", i, good_names[i]);
    char kind;
    while (scanf(" %c%u%u%u%u%u%u%u", &kind, &building, &enabled, values, values + 1, values + 2,
                 values + 3, values + 4) == 8) {
        memset(views, 0, sizeof views);
        memset(fixture_job, 0, sizeof fixture_job);
        fixture_job[0x28 / 2] = 320;
        fixture_job[0x2e / 2] = 64;
        fixture_job[0x30 / 2] = enabled ? 32 << 6 : 0;
        puts("scene");
        if (kind == 'W') {
            page = building;
            world = defaults;
            humans = last = 0;
            sea = enabled % 8;
            if (enabled) {
                world.seed = 4294967295ul;
                world.islands = 16 + 8 * (enabled % 3);
                world.layout = enabled % 4;
                world.climate = enabled % 3;
                world.rank = world.food = world.events = enabled % 3;
                world.ai = enabled % 4;
                world.gold = (unsigned[]){15000, 30000, 50000}[(enabled - 1) / 3 % 3];
                humans = (unsigned[]){0, 2, 3, 4}[enabled % 4];
                last = (enabled - 1) / 4 % 2;
            }
            if (page == 0 && enabled) {
                desired = enabled % 2 ? TRIAL_HOST : 2;
                if (enabled <= 2)
                    searching(NULL, desired);
                else
                    search_failed(NULL, (enabled - 1) / 2);
            } else
                describe(NULL);
            for (int i = 0; i < 8; i += 2)
                printf("button\t%s\n", views[i].label);
            continue;
        }
        if (kind == 'P') {
            if (building >= sizeof bills / sizeof *bills)
                return 2;
            const Bill *b = bills + building;
            if (supply_for(building).first) {
                fixture_job[0x2c / 2] = 512;
                fixture_job[0x2e / 2] = 256;
            }
            if (building == 1054 || building == 1056) {
                fixture_job[0x30 / 2] = 100;
                views[8].width = 50;
                views[8].height = 18;
            }
            if (third_input(building))
                fixture_job[0x36 / 2] = 256;
            u32 start = is_coop(building) || building == 1054 || building == 1056 ? 11
                        : b->other        ? (b->second ? 16 : 13)
                        : b->raw          ? (b->second ? 14 : 11)
                                          : (b->second ? 15 : 10);
            FlowRates r;
            if (!production_rates(&r, building, values[0], values[1], values[0], values[2],
                                  values[3]))
                return 2;
            printf("flow\t%u\t%u\t%u\t%u\t%u\t%u\n", r.in[0].good,
                   is_coop(building) ? STRAW : r.in[1].good, r.in[2].good, r.out[0].good, r.out[1].good,
                   r.out[2].good);
            /* Creation initializes these static pictures before the first update. */
            views[start + CLOCK_FRAME].texture = resource(NULL, "PLUS_CYCLE");
            views[start + CLOCK].texture = resource(NULL, "PLUS_HOURGLASS");
            if (is_coop(building)) {
                ((u8 *)fixture_job)[0x35] = 101;
                views[8].width = 50;
                views[8].height = 18;
            }
            if (enabled && (building == 820 || building == 827))
                fixture_job[0x34 / 2] = building == 820 ? 24 << 11 : 8 << 7;
            /* The portrait and its shadow are drawn by building_views. */
            u32 portrait = start==10 ? 5 : start==15 ? 4 : start == 11 ? 6 : start == 16 ? 14 : 8;
            show_rates(NULL, start);
            if (r.in[0].good) {
                if (views[portrait].y != 168 || views[portrait + 1].y != 158)
                    return 2;
            }
            views[portrait].x = views[portrait].y = 0;
            views[portrait + 1].x = views[portrait + 1].y = 0;
        } else if (kind == 'J') {
            /* The original view supplies and formats these two labels. */
            views[9].width = 145;
            views[9].height = 20;
            decimal(views[9].label, values[4]);
            decimal(views[10].label, enabled);
            bill_lines(NULL, fixture_job, building);
        } else if (kind == 'S') {
            if (building >= FOOD_COUNTERS)
                return 2;
            for (u32 j = 0; j < offer_count(building); j++) {
                CounterCell cell = counter_cell(building, j);
                u32 good = menu[building][j].good;
                u32 price = counter_quote(building, good);
                if (!price)
                    return 2;
                for (u32 other=0; other<FOOD_COUNTERS; other++)
                    if (other != building && counter_receipt(other, good, 256))
                        return 2;
                /* Two purchases of any sizes totalling one tonne must
                   yield exactly the number on this product's frame. */
                for (u32 n = 0; n <= 256; n++)
                    if (counter_receipt(building, good, n) +
                            counter_receipt(building, good, 256 - n) != price * 256)
                        return 2;
                printf("offer\t%u\t%u\t%u\t%u\n", good, price, cell.x, cell.y);
            }
            continue;
        } else if (kind == 'T') {
            show_tavern(NULL, 13);
        } else {
            int hall = kind == 'M' || kind == 'L' || kind == 'I' || kind == 'A' || kind == 'F' || strchr("BCVQRNU",kind);
            u32 idx = (hall ? HALL_PART : HOME_PART) + 1;
            upgrade_row(NULL, fixture_job, hall);
            if (hall && kind != 'M') {
                u32 panel[530] = {0};
                Campaign *p=campaign(fixture_job);
                p->coverage=94;p->aristocrats=154;p->minutes=22;p->rivals=2;p->missed=LIGHTS;
                *port_cursor(panel) = kind == 'C' ? 253 : kind == 'V' ? 252 : kind == 'Q' ? 251 : kind == 'U' ? 248 : kind == 'N' ? 249 : kind == 'R' ? 250 : kind == 'B'  ? 254 : kind == 'A' ? 128 : (kind == 'I' ? 128 : 0) | TOOLS;
                *stock(fixture_job, TOOLS) = 45 * 256;
                *(u32 *)((u8 *)fixture_job + 0x768) = 100 * 256;
                *(u32 *)((u8 *)fixture_job + 0x750) = 7035;
                *(u32 *)((u8 *)fixture_job + 0x748) = 812;
                *building_payments(fixture_job) = 15724;
                *port_rules(fixture_job) = TOOLS | 15 << 7 | 17 << 12 | 31 << 17;
                if (kind == 'U')
                    shopping_row(panel, (Shopping){34, 2, 31, FISH, RECORDED});
                else if (kind == 'N')
                    district_row(panel, (DistrictCounts){21, 308, 288});
                else if (kind == 'F')
                    fleet_reading(panel, 2, 32, 24);
                else
                    port_draw(panel, fixture_job);
            } else if (hall) {
                u32 sold[PERISHABLE]={249,16,104}, spoiled[PERISHABLE]={10,0,1,7};
                top_flows(NULL,0,sold);
                top_flows(NULL,1,spoiled);
            } else {
                Diet d = {.tier = (building - 500) / 20};
                *(u8 *)fixture_job = d.tier;
                d.served = food_bit(FISH) | food_bit(POTATO);
                d.rating = enabled ? 128 : 96;
                d.variety = 2;
                d.groups = PROTEIN;
                if (enabled) {
                    for (u32 j = 0; j < DISHES; j++)
                        if (recipes[j].tier <= d.tier) {
                            d.dishes |= BIT(j);
                            d.groups |= recipes[j].groups;
                            d.variety++;
                        }
                    if (d.tier >= 2) {
                        d.served |= food_bit(BREAD);
                        d.groups |= BAKED;
                        d.variety++;
                    }
                }
                if (d.tier == 3) {
                    d.rating = 128;
                    d.served |= food_bit(GAME) | food_bit(BEEF) | food_bit(BREAD);
                    d.dishes = BIT(VEG) | BIT(EGGS) | BIT(MILK) | BIT(CHEESE) |
                               BIT(SALTED) | BIT(PASTRY) | (enabled ? BIT(FRUIT) : 0);
                    d.variety = 5;
                    d.groups = PROTEIN | BAKED | PROCESSED;
                    for (u32 j = 0; j < DISHES; j++)
                        if (d.dishes & BIT(j)) {
                            d.groups |= recipes[j].groups;
                            d.variety++;
                        }
                    d.target = 1;
                    if (!!score(d, 1) != !!enabled)
                        return 2;
                }
                /* Native list meters write directly to the display. They must
                   stay in bounds even when no cells should be visible. */
                u32 panel[0x810 / 4] = {0};
                panel[0x7f0 / 4] = 5;
                panel[0x7f4 / 4] = d.tier == 2 ? 5 : 4;
                home_panel(panel, d, 0);
                for (u32 j = FOOD_ROW; j < FOOD_END; j++)
                    hide_part(panel, j);
                home_panel(panel, d, 1);
                for (u32 j = 5; j <= 6; j++)
                    if (views[j].visible_cells || views[j].x < 0 || views[j].y < 0)
                        return 2;
                if (kind == 'H') {
                    for (u32 j = FOOD_ROW; j < FOOD_END; j++)
                        hide_part(panel, j);
                    home_panel(panel, d, 0);
                    if (views[5].visible_cells != 5 || views[6].visible_cells != panel[0x7f4 / 4])
                        return 2;
                }
                for (int x = 0; x < 245; x++)
                    for (int y = 0; y < 681; y++)
                        if (food_hit(x, y) != ((x >= 175 && x < 225 && y >= 149 && y < 199) ||
                                              (x >= 8 && x < 234 && y >= 539 && y < 580)))
                            return 2;
            }
            View w = views[idx];
            if (w.texture && (!hit(NULL, idx, w.x, w.y) || !hit(NULL, idx, w.x + 49, w.y + 49))) {
                puts("hit-error");
                continue;
            }
            if (w.texture && !hall) {
                upgrades = 0;
                house_mouse(NULL, 1, 0, w.x + 25, w.y + 25);
                if (upgrades != enabled)
                    return 2;
            }
            if (w.texture)
                for (int x = -1; x <= 50; x++)
                    for (int y = -1; y <= 50; y++)
                        if (hit(NULL, idx, w.x + x, w.y + y) !=
                            (x >= 0 && x < 50 && y >= 0 && y < 50))
                            puts("hit-error");
        }
        for (u32 i = 0; i < sizeof views / sizeof *views; i++) {
            View w = views[i];
            if (((kind == 'H' || kind == 'D') && i < HOME_PART) || (!w.x && !w.y) || w.x == -10000 || w.y == 514)
                continue;
            printf("widget\t%d\t%d\t%d\t%d\t%s\t%u\t%s\t%s\t%u\t%u\n", w.x, w.y, w.width, w.height,
                   w.texture ? names[w.texture / 1000] : "", w.texture % 1000, w.label, w.tip,
                   w.good, w.arrow);
        }
    }
    return 0;
}
