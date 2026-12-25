#pragma once
/* AnnoWelt stores a tile's island-local town in bits 25..28 of the
   second word. The high bit also changes with visibility. Ignore it. */
typedef struct {
    u16 id, facing;
    u32 terrain;
} RoadTile;
_Static_assert(sizeof(RoadTile) == 8, "Unexpected tile layout");
static inline u32 road_district(const RoadTile *t) { return (t->terrain >> 25) & 15; }
static inline int cobbles(u32 id) {
    return id >= 2500 && id <= 2515 && id != 2509;
}
static inline int adjacent_paving(const RoadTile *t, u32 district) {
    return cobbles(t->id) && road_district(t) == district;
}
/* An ordinary crossing or bend is not double width. Require a solid
   2x2 square, including the diagonal, in the same town. No saved flags. */
static inline int avenue(const RoadTile *t, u32 x, u32 y, u32 width, u32 height) {
    u32 district = road_district(t);
    if (district == 15 || !cobbles(t->id))
        return 0;
    int west = x && adjacent_paving(t - 1, district);
    int east = x + 1 < width && adjacent_paving(t + 1, district);
    if (!west && !east)
        return 0;
    if (y && adjacent_paving(t - width, district) &&
        ((west && adjacent_paving(t - width - 1, district)) ||
         (east && adjacent_paving(t - width + 1, district))))
        return 1;
    return y + 1 < height && adjacent_paving(t + width, district) &&
           ((west && adjacent_paving(t + width - 1, district)) ||
            (east && adjacent_paving(t + width + 1, district)));
}
static inline u32 freight_percent(const void *island, u32 x, u32 y) {
    if (!island || !ptr(island, 16))
        return 100;
    x -= word(island, 8);
    y -= word(island, 10);
    u32 w = word(island, 12), h = word(island, 14);
    if (x >= w || y >= h)
        return 100;
    const RoadTile *t = (const RoadTile *)ptr(island, 16) + y * w + x;
    if (t->id >= 2520 && t->id <= 2535 && t->id != 2529)
        return 90;
    if (!cobbles(t->id))
        return 100;
    return avenue(t, x, y, w, h) ? 135 : 115;
}
/* TRAEGER and MARKTLER in the English figure archive. Exclude residents,
   pasture animals, field workers, soldiers and boats sharing movement code. */
static inline int freight_figure(u32 id) {
    switch (id) {
    case 145: case 203: case 204: case 205: case 211: case 220: case 221: case 222:
    case 318: case 340: case 350: case 370: case 380: case 390: case 451: case 600: case 606:
        return 1;
    default:
        return 0;
    }
}
/* Scale only the elapsed distance budget for this update. Leave velocity,
   the simulation clock, route callbacks and the native endpoint clamp intact. */
EXPORT float road_interval(const void *worker, u32 elapsed) {
    float base = (float)elapsed * 0.2f;
    if (!elapsed || *(const float *)((const u8 *)worker + 0x5c) == 0.0f)
        return base;
    /* Only the land worker classes with the native job accessor. */
    const void *methods = ptr(worker, 0);
    if (!methods || (uptr)ptr(methods, 0x40) - (uptr)ptr(methods, 0xf0) != 0x13ab0 - 0xac20)
        return base;
    void *spec = ptr(worker, 0x20);
    if (!spec || !freight_figure(word(spec, 8)))
        return base;
    float x = *(const float *)((const u8 *)worker + 0x40);
    float y = *(const float *)((const u8 *)worker + 0x48);
    if (!(x >= 0 && y >= 0 && x < 65536 && y < 65536))
        return base;
    u32 rate = freight_percent(ptr(worker, 0x30), (u32)x, (u32)y);
    return rate == 100 ? base : base * (float)rate / 100.0f;
}
/* One scan per accounting minute, never per frame. Each tile contributes
   once, including at a wide junction. A different town pays its own bill. */
static u32 avenue_cost(const void *city) {
    const void *island = ptr(city, 0x20);
    if (!island || !ptr(island, 16))
        return 0;
    u32 w = word(island, 12), h = word(island, 14), tiles = 0;
    if (w < 2 || h < 2 || w > 1024 || h > 1024)
        return 0;
    const RoadTile *t = ptr(island, 16);
    for (u32 y = 0; y < h; ++y)
        for (u32 x = 0; x < w; ++x, ++t)
            if (cobbles(t->id) && road_district(t) != 15 &&
                ptr(island, 104 + 8 * road_district(t)) == city && avenue(t, x, y, w, h))
                ++tiles;
    return (tiles + 11) / 12;
}
