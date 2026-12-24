#pragma once
/* Anno's three diplomacy columns are trade, alliance and war. A request
   or a one-sided offer is never permission to draw from a partner. */
static inline int treaty(void *a, void *b) {
    if (!a || !b || a == b)
        return 0;
    u32 i = *(u32 *)((u8 *)a + 8), j = *(u32 *)((u8 *)b + 8);
    if (i > 9 || j > 9 || i == j || i == 4 || i == 5 || i == 6 || (j >= 4 && j <= 6))
        return 0;
    u8 *ab = (u8 *)a + 0x1d8 + j * 6, *ba = (u8 *)b + 0x1d8 + i * 6;
    if (ab[2] >= 2 || ba[2] >= 2)
        return -1;
    return ab[1] == 3 && ba[1] == 3;
}
static inline float distance2(void *ship, float x, float z) {
    float dx = *(float *)((u8 *)ship + 0x28) - x, dz = *(float *)((u8 *)ship + 0x30) - z;
    return dx * dx + dz * dz;
}
static inline int armed(void *ship) {
    return word(ship, 0xc0) && ((u8 *)ship)[0xce] && ((u8 *)ship)[0x2b9] && ((u8 *)ship)[0x2ba];
}
/* Only loaded guns physically covering this harbour count. Trading
   partners, pirates and neutral shipping are outside the player ledger. */
static inline int blockaded(void *owner, float x, float z) {
    void *world = owner ? ptr(owner, 0x10) : 0;
    void *players = world ? ptr(world, 0x210) : 0;
    if (!players)
        return 0;
    int margin = 0;
    for (u32 j = 0; j <= 9; j++) {
        if (j >= 4 && j <= 6)
            continue;
        void *other = ptr(players, 8 + 8 * j);
        int side = owner == other ? 1 : treaty(owner, other);
        if (!side)
            continue;
        void *node = ptr(other, 0x2e8);
        for (u32 n = 0; node && n < 256; n++, node = ptr(node, 8)) {
            void *ship = ptr(node, 16);
            if (ship && ptr(ship, 0x270) == other && armed(ship) && distance2(ship, x, z) <= 144)
                margin += side * ((u8 *)ship)[0xce];
        }
    }
    return margin < 0;
}
