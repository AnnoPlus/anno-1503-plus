#pragma once

/* The generator assigns the same four seats on every client. Never use
   the local viewer to decide whether another player's houses can grow. */
static inline int manual_seat(u32 seat) {
    return seat == 0 || (seat >= 7 && seat <= 9);
}
static inline int manual_home(void *house) {
    void *city = ptr(house, 0x18);
    void *owner = city ? ptr(city, 0x28) : 0;
    return owner && manual_seat(*(u32 *)((u8 *)owner + 8));
}
/* The source tier determines the new framing and school supply costs.
   Both the display and the command use the same whole-ton quantities. */
static const u8 extras[] = {NAILS, BOOKS, CUT_STONE, GLASS, FURNITURE};
enum { EXTRA_COUNT = sizeof(extras) / sizeof(*extras) };
static inline u32 upgrade_extra(u32 tier, u32 good) {
    if (tier >= 4)
        return 0;
    if (good == NAILS)
        return tier;
    if (tier < 2)
        return 0;
    if (good == CUT_STONE)
        return tier;
    return good == BOOKS || good == GLASS || good == FURNITURE ? tier - 1 : 0;
}
enum { UPGRADE_HOME = 0x70 };
static inline int full_home(void *h, const u8 *needs) {
    return needs && needs[0] < 4 && word(h, 0x52) && word(needs, 0xc8) &&
           word(h, 0x50) >= 64u * word(needs, 0xc8);
}
