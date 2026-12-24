#pragma once
/* The active SCHIFF order is 3 on both legs, 1 for a manual waypoint
   and 0 after stopping. The route restore byte remains set after stopping. */
static int trading(void *ship) { return ((u8 *)ship)[0x278] == 3; }
/* Issue the same sea move as a right click. Anno validates water, computes
   the path and owns all motion and combat. Only take an idle hull. */
typedef iptr (*SailOrder)(void *, u32, const float *, uptr, u32);
static int sail_idle(void *ship, float x, float z) {
    if (!ptr(ship, 0x20) || !ptr(ship, 0) || !ptr(ptr(ship, 0), 0x1d0) || word(ship, 0x278) ||
        *(float *)((u8 *)ship + 0x34) || *(float *)((u8 *)ship + 0x3c))
        return 0;
    float destination[3] = {x, 0, z};
    return ((SailOrder)ptr(ptr(ship, 0), 0x1d0))(ship, 1, destination, 0, 0) != 0;
}
static int rally(void *guard, void *leader) {
    float x = *(float *)((u8 *)leader + 0x28), z = *(float *)((u8 *)leader + 0x30);
    float dx = *(float *)((u8 *)leader + 0x34), dz = *(float *)((u8 *)leader + 0x3c);
    return sail_idle(guard, x + 112 * dx, z + 112 * dz) || sail_idle(guard, x, z);
}
static int dispatch(void *leader, void *owner) {
    void *node = ptr(owner, 0x2e8);
    float x = *(float *)((u8 *)leader + 0x28), z = *(float *)((u8 *)leader + 0x30);
    for (u32 j = 0; node && j < 256; j++, node = ptr(node, 8)) {
        void *guard = ptr(node, 16);
        if (!guard || guard == leader || ptr(guard, 0) != ptr(leader, 0) || ptr(guard, 0x270) != owner ||
            !armed(guard) || distance2(guard, x, z) > 196 || *assignment(guard) == WITHDRAW)
            continue;
        if (*assignment(guard) == GUARD && word(guard, 0x278) && distance2(guard, x, z) <= 64)
            return 1;
        if (rally(guard, leader)) {
            *assignment(guard) = GUARD;
            return 1;
        }
    }
    return 0;
}
/* Only wait for a live escort closing the gap. A sinking, a blocked
   path or a retreat must never leave the player stranded in open water. */
static int closing_gap(void *ship, void *owner) {
    if (*assignment(ship) != CONVOY)
        return 0;
    float x = *(float *)((u8 *)ship + 0x28), z = *(float *)((u8 *)ship + 0x30);
    void *node = ptr(owner, 0x2e8);
    int closing = 0;
    for (u32 j = 0; node && j < 256; j++, node = ptr(node, 8)) {
        void *guard = ptr(node, 16);
        if (!guard || ptr(guard, 0x270) != owner || *assignment(guard) != GUARD || !armed(guard))
            continue;
        float dx = x - *(float *)((u8 *)guard + 0x28), dz = z - *(float *)((u8 *)guard + 0x30);
        float d = dx * dx + dz * dz;
        if (d <= 64)
            return 0;
        if (d <= 1024 && dx * *(float *)((u8 *)guard + 0x34) + dz * *(float *)((u8 *)guard + 0x3c) > 0)
            closing = 1;
    }
    return closing;
}
static int can_restock(void *ship, void *city) {
    Magazine *m = magazine(ship);
    return (m->shots || (available(city, IRON) && available(city, CHARCOAL))) &&
           (m->meals || available(city, SALTED_FISH) || available(city, SMOKED_MEAT) ||
            available(city, DRIED_FRUIT) || available(city, BREAD));
}
static void return_to_port(void *ship, void *owner) {
    void *world = ptr(ship, 0x20);
    if (!world)
        return;
    if (nearby_port(ship, 0)) {
        victual(ship, 0, 0);
        if (armed(ship)) {
            *assignment(ship) = INDEPENDENT;
            return;
        }
    }
    u32 count = *(u32 *)((u8 *)world + 0x6e40);
    float nearest = 1e8f, x = 0, z = 0;
    for (u32 j = 0; count <= 255 && j < count; j++) {
        void *island = ptr(world, 0x6648 + 8 * j);
        void *city = island ? ptr(island, 104) : 0;
        if (!city || !can_restock(ship, city) ||
            (ptr(city, 0x28) != owner && treaty(owner, ptr(city, 0x28)) != 1))
            continue;
        void **h = ptr(city, 0x310), **end = ptr(city, 0x318);
        if (!town_list(h, end, 1024))
            continue;
        for (; h != end; h++) {
            if (!*h || ptr(*h, 0x18) != city || !ptr(*h, 0x20))
                continue;
            u32 id = control(ptr(*h, 0x20), 0x88, 0);
            if (id != 1302 && id != 1304 && id != 1306)
                continue;
            float hx = word(*h, 10), hz = word(*h, 12), d = distance2(ship, hx, hz);
            if (d < nearest && !blockaded(owner, hx, hz)) {
                nearest = d;
                x = hx;
                z = hz;
            }
        }
    }
    if (nearest == 1e8f)
        return;
    /* A pier's building tile can be dry. Ask the game about the surrounding sea. */
    const signed char offsets[][2] = {{0, -6}, {6, 0}, {0, 6}, {-6, 0}, {6, 6}, {-6, -6}, {6, -6}, {-6, 6}};
    for (u32 j = 0; j < 8; j++)
        if (sail_idle(ship, x + offsets[j][0], z + offsets[j][1]))
            break;
}
static void follow_convoy(void *ship) {
    u8 *task = assignment(ship);
    if (*task == CONVOY) {
        if (!trading(ship))
            *task = INDEPENDENT;
        return;
    }
    void *owner = ptr(ship, 0x270);
    if (!owner || !((u8 *)ship)[0xce] || trading(ship)) {
        *task = INDEPENDENT;
        return;
    }
    if (!armed(ship))
        *task = WITHDRAW;
    if (*task == WITHDRAW) {
        return_to_port(ship, owner);
        return;
    }
    void *node = ptr(owner, 0x2e8), *leader = 0;
    float best = 1e8f;
    for (u32 i = 0; node && i < 256; i++, node = ptr(node, 8)) {
        void *s = ptr(node, 16);
        if (!s || ptr(s, 0x270) != owner || *assignment(s) != CONVOY || !word(s, 0xc0) || !trading(s))
            continue;
        float d = distance2(ship, *(float *)((u8 *)s + 0x28), *(float *)((u8 *)s + 0x30));
        if (d < best) {
            best = d;
            leader = s;
        }
    }
    if (!leader)
        *task = WITHDRAW;
    else if (best > 16)
        rally(ship, leader);
}
