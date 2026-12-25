#pragma once
#include "naval.h"
typedef struct {
    u16 price, good;
    u32 target;
} Quote;
static Quote *port_entry(void *city, int sale, u32 j) {
    return (Quote *)((u8 *)city + (sale ? 0x130 : 0x60) + 16 * j);
}

/* The native offer already contains the desired stock in 1/256 tonnes.
   Read the active list, never the unused records left by a deleted order. */
static const Quote *standing_order(void *city, int sale, u32 good) {
    u32 count = ((u8 *)city)[sale ? 0x1a8 : 0x118];
    if (count > (sale ? SELL_SLOTS : BUY_SLOTS))
        return 0;
    for (u32 j = 0; j < count; j++) {
        const Quote *q = port_entry(city, sale, j);
        if (q->good == good && q->price)
            return q;
    }
    return 0;
}
/* The existing building command serializes the value as a WORD.
   Each edit assigns one field. Replays and interleaved edits are safe. */
EXPORT int can_set_port(void *hub, u32 action, u32 value) {
    u32 g = value & 127, mode = (value >> 7) & 3;
    if (action != SET_PORT || value >= (1u << 14) || !selectable_good(g) ||
        (mode == DEPART && (value >> 9) > ANCHOR) || !hub || !manual_home(hub))
        return 0;
    void *city = ptr(hub, 0x18);
    return port_rule(city, g, 1) != 0;
}
EXPORT int set_port(void *hub, u32 action, u32 value) {
    if (!can_set_port(hub, action, value))
        return 0;
    u32 g = value & 127, shift = 7 + 5 * ((value >> 7) & 3);
    u32 *r = port_rule(ptr(hub, 0x18), g, 1);
    u32 next = (*r & ~(31u << shift)) | ((value >> 9) << shift);
    *r = next >> 7 ? next | g : 0;
    return 1;
}
static int player_port(void *city) {
    void *owner = ptr(city, 0x28);
    return owner && manual_seat(*(u32 *)((u8 *)owner + 8));
}
/* Let workshops that still need to reach their target get the next
   input. Never recall a worker, remove a batch or block a house buyer. */
static int output_satisfied(void *job, u32 id) {
    void *city = ptr(job, 0x18);
    /* Leave raw food for Pioneers once there is a preserved reserve.
       A production outpost without residents can keep exporting. */
    if (city && (id == 1042 || id == 1044) &&
        ptr(city, 0x2b0) != ptr(city, 0x2b8) &&
        *stock(city, prepared_good(id)) >= 2 * 256 &&
        *stock(city, GAME) + *stock(city, FISH) + *stock(city, POTATO) < 4 * 256)
        return 1;
    if (city && rival_owner(city))
        return defer_processing(city, id);
    if (!city || !player_port(city))
        return 0;
    u32 g = prepared_good(id);
    void *def = ptr(job, 0x20);
    if (!g && def && !is_coop(id))
        g = control(def, 0x160, 0);
    if (!g || !valid_cargo_id(g))
        return 0;
    u32 cap = port_limit(city, g, MAKE);
    return cap && *stock(city, g) >= cap;
}
typedef iptr (*Transfer)(void *, u8 *, void *, uptr, void *);
EXPORT iptr route_transfer(void *world, u8 *action, void *ship, uptr unload, void *city) {
    u32 good = action[0];
    if (ship && ((u8 *)ship)[0x278]==3 && !((u8 *)ship)[0xce] &&
        blockaded(ptr(ship,0x270),*(float *)((u8 *)ship+0x28),*(float *)((u8 *)ship+0x30)))
        return 0;
    if (city && ship && good && valid_cargo_id(good) && ptr(ship, 0x270) == ptr(city, 0x28) &&
        (player_port(city) || rival_owner(city))) {
        u32 limit;
        if (player_port(city)) {
            limit = port_limit(city, good, unload ? REFILL : KEEP);
        } else {
            const Quote *bid = standing_order(city, 0, good);
            const Quote *ask = standing_order(city, 1, good);
            limit = bid ? bid->target : 0;
            if (!unload && ask && ask->target > limit)
                limit = ask->target;
            if (!unload) {
                u32 local = rival_floor(city, good);
                if (local > limit)
                    limit = local;
            }
        }
        /* Re-evaluate the receiving town after every hold, including a
           second ship unloading in the same step. Keep the route intact. */
        if (unload && capacity(city) && (!limit || capacity(city) < limit))
            limit = capacity(city);
        if (limit) {
            u32 have = *stock(city, good);
            u32 n = unload ? (limit > have ? limit - have : 0)
                           : (have > limit ? have - limit : 0);
            n = smaller(n / 256, word(action, 2));
            if (!n)
                return 0;
            /* This is the temporary per-hold command, never the saved route. */
            *(u16 *)(action + 2) = (u16)n;
        }
    }
    return ((Transfer)ptr(ptr(world, 0), 0x208))(world, action, ship, unload, city);
}

/* No wall clock, RNG, fractional holds or unsaved timers. Each moving
   hold samples the same staggered 2048-step cycle. Fresh fish loses
   about 1/64 per interval, cured fish about 1/1024. */
static u32 sea_loss(u32 good, u32 tonnes, u32 slot, u32 period) {
    if (!tonnes)
        return 0;
    for (u32 j = 0; j < PERISHABLE; j++) {
        if (good != perishable[j].good)
            continue;
        u32 divisor = perishable[j].divisor;
        u32 rate = (2560 + divisor / 2) / divisor;
        u32 phase = (period * 1265 + good * 347 + slot * 577) & 2047;
        return (tonnes * rate + phase) >> 11;
    }
    return 0;
}
#include "fleet.h"
/* Each player owns a linked list of sea vessels (also used by Anno's
   player serializer). Do not keep a ship pointer across simulation steps. */
#include "convoy.h"
static int sailing_guard(void *ship, void *owner) {
    float x = *(float *)((u8 *)ship + 0x28), z = *(float *)((u8 *)ship + 0x30);
    float vx = *(float *)((u8 *)ship + 0x34), vz = *(float *)((u8 *)ship + 0x3c);
    void *node = ptr(owner, 0x2e8);
    for (u32 j = 0; node && j < 256; node = ptr(node, 8), j++) {
        void *guard = ptr(node, 16);
        if (!guard || guard == ship || ptr(guard, 0) != ptr(ship, 0) ||
            ptr(guard, 0x270) != owner || !((u8 *)guard)[0xce] ||
            !word(guard, 0xc0) || !magazine(guard)->shots || !magazine(guard)->meals)
            continue;
        float dx = *(float *)((u8 *)guard + 0x28) - x, dz = *(float *)((u8 *)guard + 0x30) - z;
        float along = vx * *(float *)((u8 *)guard + 0x34) + vz * *(float *)((u8 *)guard + 0x3c);
        if (dx * dx + dz * dz <= 196 && along > 0)
            return 1;
    }
    return 0;
}
static int wait_for_convoy(void *ship) {
    /* Only automatic traders leaving harbour. Changing to manual sailing,
       arriving and turning back to the quay must always work. */
    if (!trading(ship)) {
        if (*assignment(ship) == CONVOY)
            *assignment(ship) = INDEPENDENT;
        return 0;
    }
    void *owner = ptr(ship, 0x270);
    if (!owner || !manual_seat(*(u32 *)((u8 *)owner + 8)))
        return 0;
    void *city = nearby_port(ship, 1);
    if (!city)
        return closing_gap(ship,owner);
    if (!((u8 *)ship)[0xce] && blockaded(owner, *(float *)((u8 *)ship+0x28), *(float *)((u8 *)ship+0x30)))
        return 1;
    u32 order = 0;
    for (u32 i = 0; i < 8; i++) {
        u8 *hold = (u8 *)ship + 0x148 + 24 * i;
        if (!hold[8] || word(hold, 10) < 256)
            continue;
        const u32 *r = port_rule(city, hold[8], 0);
        if (r && port_code(*r, DEPART) > order)
            order = port_code(*r, DEPART);
    }
    /* A free departure, including an empty return leg, must not strand
       the guard at the unloading quay. Stop the route to release it. */
    if (!((u8 *)ship)[0xce] && order != FREE_SAIL)
        *assignment(ship) = order == ESCORT ? CONVOY : INDEPENDENT;
    if (order == ANCHOR)
        return 1;
    if (order != ESCORT || ((u8 *)ship)[0xce] || sailing_guard(ship,owner)) return 0;
    return !dispatch(ship,owner);
}
static void age_voyage(void *ship, u32 now) {
    u32 delta = (u16)(now - word(ship, 0x56));
    if ((now & 8191) >= delta)
        return;
    /* At anchor Anno still advances a bobbing animation at speed
       0.01. Require a horizontal direction, ignoring signed zero. */
    u32 dx = *(u32 *)((u8 *)ship + 0x34), dz = *(u32 *)((u8 *)ship + 0x3c);
    int moving = ((dx | dz) & 0x7fffffff) && (*(u32 *)((u8 *)ship + 0x44) & 0x7fffffff);
    void *spec = ptr(ship, 0x10);
    u32 count = spec ? control(spec, 0x118, 0) : 0;
    /* This movement class also serves porters and carts. */
    if (count < 2 || count > 12 || control(spec, 0x110, 0) < 5 * 256)
        return;
    if (count > 8)
        return;
    victual(ship, 1 + (delta - 1 - (now & 8191)) / 8192, moving);
    if (!moving)
        return;
    for (u32 j = 0; j < count; j++) {
        void *hold = (u8 *)ship + 0x148 + 24 * j;
        u32 g = ((u8 *)hold)[8], n = word(hold, 10) >> 8;
        for (u32 elapsed = now & 8191; n && elapsed < delta; elapsed += 8192) {
            u32 loss = sea_loss(g, n, j, (now - elapsed) >> 13);
            if (loss) {
                call(hold, 0x20, loss * 256);
                n -= loss;
            }
        }
    }
}
static void check_landfall(void *ship);
EXPORT iptr voyage_tick(void *ship, uptr now, uptr a, uptr b) {
    if ((now & 511) < (u16)(now - word(ship,0x56))) {
        if (*assignment(ship))
            follow_convoy(ship);
        else if (word(ship,0x278) == 257)
            check_landfall(ship);
    }
    if (wait_for_convoy(ship)) {
        *(u16 *)((u8 *)ship + 0x56) = (u16)now;
    } else {
        age_voyage(ship, (u32)now);
    }
    Method move = (Method)((uptr)ptr(ship, 0) - 0xee000 + 0x1c5d0);
    return move(ship, now, a, b);
}
