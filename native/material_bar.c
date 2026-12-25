/* AnnoFrame refreshes this panel only after checking island visibility.
   Never retain a game object across frames or change city inventory. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef __UINTPTR_TYPE__ uptr;
typedef uptr (*Method)(void *, uptr, uptr, uptr);
#define EXPORT __declspec(dllexport)
int _DllMainCRTStartup(void *m, u32 why, void *reserved) {
    (void)m; (void)why; (void)reserved;
    return 1;
}
#include "geology.h"
/* The original map-visibility checks happen before the fertility row.
   A full mineral icon marks additional sites, never an extraction rate. */
EXPORT u32 mineral_icon(u32 mask, u32 climate) {
    if (climate >= 6)
        return 0;
    u32 region = mineral_mask(mask);
    return region == CLAY_RICH ? 84 : region == STONE_RICH ? 85 : 0;
}
static void *ptr(void *obj, u32 at) { return *(void **)((u8 *)obj + at); }
static Method method(void *obj, u32 at) { return (Method)ptr(ptr(obj, 0), at); }
static uptr frame_base(void *bar) { return (uptr)method(bar, 0x28) - 0x85910; }
typedef struct {
    void *icons[6];  /* +340 */
    void *padding[3];
    void *labels[6]; /* +388 */
    void *costs[6];  /* +3b8 */
    u32 tons[6];     /* +3e8 */
    u32 visible, previous, mode;
    u8 wide;         /* +40c, set when choosing the background */
} Materials;
_Static_assert(sizeof(Materials) <= 0xd0, "Bar owner too small");
static Materials *materials(void *bar) { return (Materials *)((u8 *)bar + 0x340); }
/* Infrastructure bits use the same order as BGRUPPEN. The first
   stonemason supplies bricks before the industrial brickworks. */
static const u8 goods[] = {41,42,43,44,70,73,92,94,75,95};
static const u8 gates[] = {0,0,5,13,5,6,7,7,8,11};
EXPORT void material_counts(void *city, int *values, void *bar) {
    void *profile = (void *)method(city, 0x40)(city, 0, 0, 0);
    uptr state[16] = {0};
    if (profile)
        method(profile, 0x98)(profile, 0x21, (uptr)state, 0);
    u32 mask = (u32)state[1], visible = 3;
    Materials *m = materials(bar);
    for (u32 j = 0; j < 10; ++j) {
        u32 n = (u32)method(city, 0x100)(city, goods[j], 0, 0) / 256;
        if (j < 4)
            values[j+1] = (int)n;
        else
            m->tons[j-4] = n;
        if (mask & (1u << gates[j]))
            visible |= 1u << j;
    }
    m->visible = visible;
}
typedef void *(*Text)(void *, u32, uptr, uptr, int);
typedef void (*Toggle)(void *, int);
/* Use the frame's stock scaling and positions. The wrapper owns the
   hit rectangle, while the child draws the image. Move both together. */
static void position_icon(void *icon, int x) {
    if (!icon)
        return;
    int *rect = (int *)((u8 *)icon + 0x18);
    void *child = ptr(icon, 0x48);
    if (rect[0] != x && child) {
        rect[0] = x;
        method(child, 0xb0)(child, x, rect[1], 0);
    }
}
static void position_text(void *label, int x, int y) {
    if (label)
        method(label, 0xb0)(label, x, y, 0);
}
EXPORT void refresh_materials(void *bar, int *values, u32 mode) {
    method(bar, 0x28)(bar, (uptr)values, mode, 0);
    if (((u8 *)bar)[0x1c8])
        return;
    Materials *m = materials(bar);
    uptr base = frame_base(bar);
    /* Mode 5 is the local town. Bit 1 alone also occurs on a foreign
       island where only the population can be inspected. */
    u32 show = (mode & 5) == 5 ? m->visible : 0;
    /* A selected plan must show its outstanding native construction
       costs, including imported stone even before a local quarry. */
    if ((mode & 7) == 7)
        for (u32 j = 0; j < 4; ++j)
            if (values[7+j] > 0)
                show |= 1u << j;
    int layout = m->mode != mode + 1 || show != m->previous;
    float scale = *(float *)((u8 *)bar + 0x1c0);
    int baseline = *(int *)((u8 *)bar + 0x194) + *(int *)((u8 *)bar + 0x1b4) / 2;
    /* Reserve the full three widest digits even for empty stock. */
    u32 count = 0;
    for (u32 bits = show; bits; bits &= bits - 1)
        ++count;
    int compact = count > 8;
    int next = m->wide ? 136 : compact ? 104 : 132;
    int pitch = m->wide ? 74 : compact ? 56 : 60;
    int label_dx = m->wide ? 34 : 30;
    /* HelpNormal numerals occupy rows 2..16 of a 35px strip. */
    int centre = baseline + (int)(8 * scale);
    if (layout && !(mode & 2))
        position_text(ptr(bar, 0x278), 35, centre);
    for (u32 j = 0; j < 10; j++) {
        void *icon = j < 4 ? ptr(bar, 0x238+8*j) : m->icons[j-4];
        void *label = j < 4 ? ptr(bar, 0x280+8*j) : m->labels[j-4];
        if (!icon || !label)
            continue;
        int on = (show >> j) & 1;
        if (layout) {
            ((Toggle)(base + 0x88040))(icon, !on);
            method(label, 0xf0)(label, 4, !on, 0);
            /* Flag 4 hides a widget. Native cost labels occupy the
               second row only while placing a building. */
            void *cost = j < 4 ? ptr(bar, 0x2b0+8*j) : m->costs[j-4];
            if (cost)
                method(cost, 0xf0)(cost, 4, j >= 4 || !on || !(mode & 2), 0);
            if (on) {
                int x = (int)((next + label_dx) * scale);
                position_icon(icon, (int)(next * scale));
                position_text(label, x, (mode & 2) ? baseline - 1 : centre);
                if (j < 4 && (mode & 2))
                    position_text(cost, x, baseline + 13);
                next += pitch;
            }
        }
        if (j < 4 || !on)
            continue;
        u32 n = m->tons[j-4];
        char buf[12], *p = buf + 11;
        *p = 0;
        do {
            *--p = (char)('0' + n % 10);
            n /= 10;
        } while (n);
        void *text = ((Text)(base + 0x99bf0))(label, 0, base + 0xc5ba0, base + 0xc5c20, 0);
        method(text, 0x10)(text, (uptr)p, 0, 0);
    }
    if (layout && (mode & 1)) {
        int gap = m->wide ? 20 : compact ? 8 : 28;
        int population_dx = m->wide ? 40 : 36;
        position_icon(ptr(bar, 0x230), (int)((next + gap) * scale));
        position_text(ptr(bar, 0x2a0), (int)((next + gap + population_dx) * scale), centre);
    }
    m->previous = show;
    m->mode = mode + 1;
    m->visible = 0;
}
static void release(void *part) {
    if (part)
        method(part, 0x18)(part, 0, 0, 0);
}
EXPORT void release_materials(void *bar) {
    Materials *m = materials(bar);
    for (u32 i = 0; i < 6; i++) {
        void *icon = m->icons[i];
        if (icon) {
            release(ptr(icon, 0x48));
            release(ptr(icon, 0x50));
            ((Toggle)(frame_base(bar) + 0x978ec))(icon, 0x58);
        }
        release(m->labels[i]);
        release(m->costs[i]);
        m->icons[i] = m->labels[i] = m->costs[i] = 0;
    }
    m->mode = m->previous = m->visible = 0;
}
