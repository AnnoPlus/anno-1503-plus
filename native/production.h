#include "rates.h"

static void place(void *v, u32 i, int x, int y) {
    void *w = widget(v, i);
    if (w)
        call(w, 0xc0, x + origin(v, 0x6f8), y + origin(v, 0x6fc), 0);
}
static void hide_part(void *v, u32 i) { place(v, i, -10000, -10000); }

/* All children belong to the same native view. The extra images are
   read-only: a Plus inventory ID must never reach a vanilla order button. */
enum {
    STONE,
    EXTRA,
    EXTRA2,
    FIELD,
    ARROW,
    ARROW2,
    HERD_ARROW,
    FEED,
    BEDDING,
    CLOCK,
    PROGRESS = CLOCK + 5,
    INPUT_RATE = PROGRESS + 3,
    OUTPUT_RATE = INPUT_RATE + 2,
    LOCAL = OUTPUT_RATE + 3,
    PARTS = LOCAL + 4
};
static void add_children(void *v, u32 start, u32 count) {
    if (widget(v, start) || (start && !widget(v, start - 1)))
        return;
    for (u32 j = 0; j < count; j++) {
        void *w = (void *)0;
        u32 i = start + j;
        /* Homes and halls share the first six image slots only. */
        int image = j < (count == PARTS ? INPUT_RATE : 6);
        if ((int)call(v, 0x178, image ? 0xb17 : 0xb1c, (uptr)&w, (uptr)ptr(v, 0x6c8)) < 0 || !w ||
            (u32)call(v, 0x50, (uptr)w, i, 0) != i)
            return;
        call(w, 0x80, i, 0, 0);
        call(w, 0x58, (uptr)ptr(v, image ? 0x710 : 0x730), 0, 0);
        Value owner;
        clear(&owner, sizeof(owner));
        owner.value = (uptr)v;
        call(w, 0xa0, 0x19d, (uptr)&owner, 0);
        if (image) {
            const char *name = "WARENICONS_BEDARF";
            int width = 50, height = 50;
            if (j == STONE) {
                name = "SIDE_BAR_TILEABLE";
                width = 245;
                height = 681;
            } else if (j >= PROGRESS) {
                name = "PLUS_PROGRESS";
                width = 4;
                height = 44;
            } else if (j >= CLOCK) {
                name = "PLUS_HOURGLASS";
                width = 14;
                height = 16;
            } else if (j >= ARROW && j <= HERD_ARROW) {
                name = "PROD_INLEFT";
                width = 20;
                height = 47;
            }
            call(w, 0xa8, width, height, 0);
            number(w, 0x198, resource(v, name));
        } else
            number(w, 0x1c6, 2);
        hide_part(v, i);
    }
}
static void add_panel(void *v, u32 start) { add_children(v, start, PARTS); }
static void clear_panel(void *v, u32 start) {
    place(v, start + STONE, 0, 514);
    for (u32 i = 1; i < PARTS; i++)
        hide_part(v, start + i);
}
static void label(void *v, u32 i, int x, int y, int width, const char *s) {
    void *w = widget(v, i);
    call(w, 0xa8, width, 20, 0);
    text(w, 0x1c4, s);
    place(v, i, x, y);
}
static void extra_image(void *v, u32 i, u32 good) {
    u32 icon = good >= FRESH_MILK ? resource(v, "WARENICONS_BEDARF") + 15 + material_index(good) - FRESH_MILK
               : good == WOOD     ? resource(v, "WARENICONS_BAUMATERIAL") + 1
                                  : resource(v, "WARENICONS_ROHSTOFF") + good - 1;
    number(widget(v, i), 0x198, icon);
}

typedef struct {
    u32 in[3], out[3], efficiency;
} Slots;

/* Keep the stock arrows and quantity buttons. Each additional output has
   its own copy of the native arrow and a read-only quantity label. */
static int center(u32 n, u32 i) { return n == 1 ? 124 : n == 2 ? 69 + 110 * i : 44 + 80 * i; }
/* Allow the whole arrow to show between the portrait and the stock
   button. Stock controls paint over any shared edge in the engine. */
enum { INPUT_TOP = 52, OUTPUT_TOP = 334, WORKSHOP_DROP = 15 };
static void flow(void *v, u32 start, const Item *items, const u32 *icons, u32 arrow, u32 arrows,
                 int output, int workshop, u32 boosted) {
    u32 count = items[2].good ? 3 : items[1].good ? 2 : !!items[0].good;
    for (u32 j = 0; j < count; j++) {
        int x = center(count, j);
        /* The coop needs one extra arrow above AND below the portrait. */
        u32 a = j < arrows ? arrow + j : start + (output ? ARROW : ARROW2) + j - arrows;
        void *w = widget(v, a);
        number(w, 0x190, !workshop);
        number(w, 0x198, resource(v, "PROD_INLEFT") + !workshop);
        int height = workshop ? 32 : 47;
        call(w, 0xa8, 20, height, 0);
        place(v, a, x - 10, output ? OUTPUT_TOP - height : 121);
        place(v, icons[j], x - 25, output ? OUTPUT_TOP : INPUT_TOP);
        char buf[16];
        format_rate(buf, items[j].rate, output && (boosted & BIT(j)));
        u32 slot = !output && j == 2 ? 4 : (output ? 2 : 0) + j;
        int y = output ? OUTPUT_TOP + 81 : 112;
        place(v, start + CLOCK + slot, x - 26, y - 8);
        label(v, start + INPUT_RATE + slot, x - 12, y - 10, 40, buf);
    }
}

/* Native production backgrounds are painted before any child widgets.
   Use the same texture set and drawing surface for the four workshop views.
   Keep the shared farm, market and tavern backdrop unchanged. */
#ifdef _WIN32
typedef void *(*SurfaceCast)(void *, int, uptr, uptr, int);
static iptr workshop_panel(void *v, uptr base) {
    u32 id = resource(v, "PLUS_WORKSHOP");
    SurfaceCast cast = (SurfaceCast)(base + 0x9efb1);
    void *surface = cast(ptr(v, 0x6c8), 0, base + 0xcc208, base + 0xcc230, 0);
    if (!surface || id == 0xffffffffu)
        return 0;
    iptr image = call(ptr(v, 0x710), 0xa8, id, 0, 0);
    call(surface, 0, image, 0, 0);
    call(surface, 0x10, 0, 55, 0);
    return 0;
}
#endif

static void local_stock(void *v, u32 i, int x, int y, u32 n) {
    char buf[16];
    decimal(buf, n / 256);
    label(v, i, x + 1, y + 31, 16, buf);
}

static void show_rates(void *v, u32 start) {
    void *job = ptr(v, 0x7f8);
    if (!widget(v, start + PARTS - 1))
        return;
    void *def = job ? (void *)call(job, 0xf0, 0, 0, 0) : 0;
    u32 id = def ? control(def, 0x88, 0) : 0;
    FlowRates r;
    clear_panel(v, start);
    if (!def ||
        !production_rates(&r, id, control(def, 0x198, 0), control(def, 0x198, 1),
                          control(def, 0x1c8, 0), control(def, 0x1d0, 0), control(def, 0x1d0, 1)))
        return;
    Slots slots;
    u32 arrow;
    switch (start) {
    case 10:
        slots = (Slots){{0}, {3}, 4};
        arrow = 2;
        break;
    case 15:
        slots = (Slots){{0}, {6, 7}, 8};
        arrow = 2;
        break;
    case 11:
        slots = (Slots){{4}, {5}, 8};
        arrow = 2;
        break;
    case 14:
        slots = (Slots){{5}, {6, 7}, 10};
        arrow = 2;
        break;
    case 13:
        slots = (Slots){{2, 3}, {4}, 10};
        arrow = 5;
        break;
    case 16:
        slots = (Slots){{2, 3}, {4, 5}, 10};
        arrow = 6;
        break;
    default:
        return;
    }
    u32 inputs = slots.in[1] ? 2 : !!slots.in[0];
    u32 outputs = slots.out[1] ? 2 : 1;
    int herd=id==820 || id==827;
    u32 portrait = start==10 ? 5 : start==15 ? 4 : start == 11 ? 6 : start == 16 ? 14 : 8;
    int shift = (inputs || herd) ? WORKSHOP_DROP:0;
    place(v,portrait,60,153+shift);
    place(v,portrait+1,55,143+shift);
    /* The carrier definition has one nominal input. Extraction uses
       soil, so remove both the carrier slot and its supply arrow. */
    if (id == 1054 || id == 1056) {
        hide_part(v, slots.in[0]);
        hide_part(v, arrow);
        arrow += inputs;
        inputs = 0;
        char buf[16];
        append(decimal(buf, smaller(word(job, 0x30), 100)), "%");
        text(widget(v, slots.efficiency), 0x1c4, buf);
    }
    int custom = is_coop(id) || prepared_good(id);
    u32 boosted = is_coop(id) && straw_bin(job) >= 32 ? 3 : 0;
    if (herd) {
        u16 bins=word(job,0x34);
        u32 feed[2]={id==820?fodder(bins):bins>>7,id==820?bedding(bins):0};
        for(u32 j=0;j<(id==820?2u:1u);j++) {
            u32 g=r.in[j].good;
            u32 icon=start+FEED+j;
            slots.in[j]=icon;
            u32 texture = g==GRAIN ?
                resource(v,feed[j]?"WARENICONS_ROHSTOFF":"WARENICONS_ROHSTOFF_GREY")+GRAIN-1 :
                resource(v,feed[j]?"WARENICONS_BEDARF":"WARENICONS_BEDARF_GREY")+15+STRAW-FRESH_MILK;
            number(widget(v,icon),0x198,texture);
            text(widget(v,icon),0x1c9,good_names[g]);
            if (feed[j])
                boosted |= BIT(j);
        }
    }
    if (custom)
        hide_part(v, slots.out[0]);
    for (u32 j = 0; j < 3; j++) {
        u32 g = r.in[j].good;
        if (g < PLANKS && g != TALLOW && !(id == 1059 && j == 2))
            continue;
        if (slots.in[j])
            hide_part(v, slots.in[j]);
        slots.in[j] = start + (j == 1 ? FEED : j == 2 ? BEDDING : FIELD);
        u32 n = word(job, j == 2 ? 0x36 : 0x2c + 2 * j);
        number(widget(v, slots.in[j]), 0x198,
               resource(v, n ? "WARENICONS_BEDARF" : "WARENICONS_BEDARF_GREY") +
               (g == 33 ? 7 : 15 + material_index(g) - FRESH_MILK));
        text(widget(v, slots.in[j]), 0x1c9, good_names[g]);
        local_stock(v, start + LOCAL + (j == 1 ? 1 : j == 2 ? 3 : 2), center(r.in[2].good ? 3 : inputs, j) - 25, INPUT_TOP, n);
    }
    for (u32 j = 0; j < 3 && r.out[j].good; j++) {
        u32 good = r.out[j].good;
        int x = center(r.out[2].good ? 3 : r.out[1].good ? 2 : 1, j) - 25;
        u32 stock;
        if (slots.out[j] && !custom) {
            /* Match the native stock number, including reserved freight. */
            stock = control(job, 0x150, good) + control(job, 0x168, good);
        } else {
            u32 icon = start + EXTRA + (custom ? j : j - 1);
            slots.out[j] = icon;
            extra_image(v, icon, good);
            text(widget(v, icon), 0x1c9, good_names[good]);
            stock = custom ? word(job, j ? 0x2e : 0x28) : local_yield(job, id, good);
            local_stock(v, start + LOCAL + j, x, OUTPUT_TOP, stock);
        }
        u32 bar = start + PROGRESS + j;
        number(widget(v, bar), 0x198, resource(v, "PLUS_PROGRESS") + progress_frame(stock));
        place(v, bar, x + 45, OUTPUT_TOP + 3);
    }
    if (is_coop(id)) {
        slots.in[1] = start + FIELD;
        u32 n = straw_bin(job);
        number(widget(v, slots.in[1]), 0x198,
               resource(v, n ? "WARENICONS_BEDARF" : "WARENICONS_BEDARF_GREY") + 15 + STRAW - FRESH_MILK);
        text(widget(v, slots.in[1]), 0x1c9, "Straw");
        local_stock(v, start + LOCAL + 2, center(2, 1) - 25, INPUT_TOP, n);
        r.in[1] = (Item){STRAW, 125};
        char buf[16];
        append(decimal(buf, coop_efficiency(job)), "%");
        text(widget(v, slots.efficiency), 0x1c4, buf);
    }
    flow(v, start, r.in, slots.in, arrow, inputs, 0, inputs || herd, 0);
    flow(v, start, r.out, slots.out, arrow + inputs, outputs, 1, inputs || herd, boosted);
    for (u32 j = 0; j < outputs; ++j)
        place(v, slots.efficiency + j, center(outputs, j) - 25, OUTPUT_TOP + 50);
    /* Keep Anno's Build fields button and callback. No crop is stock. */
}

/* The sidebar normally clips all building children to the original 768px
   canvas. Let Anno size its nested native windows for the current display. */
EXPORT iptr sidebar_layout(void *v, uptr a, uptr b, uptr c) {
    Method layout = (Method)((uptr)ptr(v, 0) - 0xa9c90 + 0x3b400);
    void *screen = (void *)call(ptr(v, 0x6c0), 0x100, 0, 0, 0);
    u32 h = (u32)call(screen, 0xb8, 0, 0, 0);
    float *size = (float *)b;
    if (h > 768 && h <= 8192 && size[1] < h)
        size[1] = (float)h;
    iptr result = layout(v, a, b, c);
    if ((int)result >= 0 && widget(v, 7))
        place(v, 7, 0, 524);
    return result;
}
EXPORT iptr sidebar_create(void *v, uptr a, uptr b, uptr c) {
    Method create = (Method)((uptr)ptr(v, 0) - 0xa9c90 + 0x3b860);
    iptr result = create(v, a, b, c);
    if ((int)result >= 0)
        add_children(v, 7, 1);
    return result;
}

/* Info is itself a native window, shared by every building. Cover its
   unused lower area when Anno swaps to a shorter child, e.g. a house. */
EXPORT iptr info_create(void *v, uptr a, uptr b, uptr c) {
    Method create = (Method)((uptr)ptr(v, 0) - 0xa9e50 + 0x3df90);
    iptr result = create(v, a, b, c);
    if ((int)result >= 0)
        add_children(v, 0, 1);
    return result;
}
EXPORT iptr info_layout(void *v, uptr a, uptr b, uptr c) {
    Method layout = (Method)((uptr)ptr(v, 0) - 0xa9e50 + 0x3dc30);
    iptr result = layout(v, a, b, c);
    if ((int)result >= 0)
        place(v, 0, 0, 524);
    return result;
}

/* E0 broadcasts a world object during reload. At this point the last
   building is no longer valid. The Food market reads the saved pointer
   inside its original E0 handler, so clear it before dispatch. */
static int select_building(void *v, void *object) {
    u32 kind = object ? control(object, 0x30, 0) : 0;
    if (!object || kind == 0x1000)
        *(void **)((u8 *)v + 0x7f8) = (void *)0;
    return kind == 0x1a00;
}

#include "retail_view.h"
static iptr stand_dispatch(void *v, u32 method, uptr a, uptr b, uptr c) {
    return ((Method)((uptr)ptr(v, 0) - 0xa6b20 + method))(v, a, b, c);
}
EXPORT iptr stand_create(void *v, uptr a, uptr b, uptr c) {
    iptr result = stand_dispatch(v, 0x4aa20, a, b, c);
    if ((int)result >= 0)
        append_readings(v, COUNTER_ICONS, 2 * COUNTER_SIZE, 4 * COUNTER_SIZE);
    return result;
}
EXPORT iptr stand_select(void *v, uptr a, uptr b, uptr c) {
    if (!select_building(v, (void *)a))
        return stand_dispatch(v, 0x1efc0, a, b, c);
    iptr result = stand_dispatch(v, 0x54300, a, b, c);
    if ((int)result >= 0)
        stand_food(v, (void *)a);
    return result;
}
EXPORT iptr stand_tick(void *v, uptr a, uptr b, uptr c) {
    if (!ptr(v, 0x7f8))
        return 0;
    iptr result = stand_dispatch(v, 0x54440, a, b, c);
    stand_food(v, ptr(v, 0x7f8));
    return result;
}
EXPORT iptr stand_layout(void *v, uptr a, uptr b, uptr c) {
    iptr result = stand_dispatch(v, 0x4a910, a, b, c);
    stand_food(v, ptr(v, 0x7f8));
    return result;
}
EXPORT iptr stand_update(void *v, uptr a, uptr b, uptr c) {
    if (!ptr(v, 0x7f8))
        return 0;
    iptr result = stand_dispatch(v, 0x4ab90, a, b, c);
    if ((int)result >= 0)
        stand_food(v, ptr(v, 0x7f8));
    return result;
}

EXPORT iptr empty_create(void *v, uptr a, uptr b, uptr c) {
    Method create = (Method)((uptr)ptr(v, 0) - 0xab6f0 + 0x1530);
    iptr result = create(v, a, b, c);
    if ((int)result >= 0)
        add_children(v, 0, 1);
    return result;
}
EXPORT iptr empty_layout(void *v, uptr a, uptr b, uptr c) {
    Method layout = (Method)((uptr)ptr(v, 0) - 0xab6f0 + 0x4af20);
    iptr result = layout(v, a, b, c);
    if ((int)result >= 0)
        place(v, 0, 0, 524);
    return result;
}

static void show_tavern(void *v, u32 start) {
    if (!widget(v, start + PARTS - 1))
        return;
    clear_panel(v, start);
    void *job = ptr(v, 0x7f8);
    if (!job)
        return;
    place(v, 4, 19, 58);
    for (u32 j = 0; j < 2; j++) {
        u32 g = j ? RUM : BEER, icon = start + EXTRA + j;
        extra_image(v, icon, g);
        text(widget(v, icon), 0x1c9, good_names[g]);
        int x = 99 + 80 * j;
        place(v, icon, x, 58);
        local_stock(v, start + LOCAL + j, x, 58, control(job, 0x180, g));
    }
}
