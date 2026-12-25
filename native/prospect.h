#pragma once
#include "geology.h"
static inline u32 mineral_region(void *island) {
    if (!island || word(island, 12) < 64 || word(island, 12) > 128)
        return MIXED_GROUND;
    return mineral_mask(word(island, 0x134));
}
static inline int deposit(void *city, u32 id, u32 x, u32 y) {
    if (id != 1054 && id != 1056)
        return 1;
    void *island = ptr(city, 0x20);
    u32 a = (x + 1) / 5, b = (y + 1) / 5;
    u32 kind = (a + 2 * b + (a / 3 ^ b / 3)) % 3;
    if (island && word(island, 12) <= 128 && word(island, 12) >= 64) {
        u32 left = word(island, 8), top = word(island, 10);
        if (x - left >= word(island, 12) || y - top >= word(island, 14))
            return 0;
        u32 mix = left * 7919u + top * 104729u + word(island, 12) * 389u;
        a = (x - left + 1) / 5;
        b = (y - top + 1) / 5;
        kind = (a + b + ((mix ^ (b * 31 + a / 3 * 137)) >> 2)) % 3;
        /* Add veins only in previously empty cells. Never move a deposit. */
        if (kind == 2 && ((mix ^ (a * 13 + b * 29)) & 1))
            kind = mineral_region(island);
    }
    return kind == (id == 1056);
}
