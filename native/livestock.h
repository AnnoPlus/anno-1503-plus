#pragma once
/* Optional supplies move on a warehouse cart visit. A cart has to
   reach the farm and successfully collect a load. An offer, reservation,
   demolition or failed path never consumes a delivery. The counterparty
   is the cart's own city, as for Anno's sales stands. */
static void supply_herd(void *job, u32 id, void *city) {
    if (!city || ptr(job, 0x18) != city || (id != 820 && id != 827) || !((u8 *)job)[0x32])
        return;
    u16 *bin = lots(job, id);
    if (id == 827) {
        if (!(*bin >> 7) && *stock(city, STRAW) >= 512) {
            consume(city, STRAW, 256);
            *bin |= 8 << 7;
        }
        return;
    }
    u32 hay = bedding(*bin), grain = fodder(*bin);
    if (!grain && *stock(city, GRAIN) >= 5 * 256) {
        consume(city, GRAIN, 256);
        grain = 4;
    } else if (!hay && *stock(city, STRAW) >= 512) {
        consume(city, STRAW, 256);
        hay = 4;
    }
    *bin = (u16)((*bin & 2047) | ((grain + 5 * hay) << 11));
}
/* Work from the base harvest only. Each credit covers half a tonne.
   Additional milk and cattle stay in the producer's own output bins. */
static void herd_bonus(void *job, u32 id, u32 completed, u32 limit) {
    if (!completed)
        return;
    u16 *bin = lots(job, id), *primary = (u16 *)((u8 *)job + 0x28);
    u32 room_left = limit - smaller(limit, *primary);
    if (id == 827) {
        u32 n = smaller(*bin >> 7, smaller(completed, room_left / 32));
        *primary += (u16)(32 * n);
        *bin -= (u16)(n << 7);
        return;
    }
    u32 grain = fodder(*bin), hay = bedding(*bin);
    u32 n = smaller(grain, smaller(completed, room_left / 32));
    *primary += (u16)(32 * n);
    grain -= n;
    if (hay && ((*bin >> 7) & 15) < 15) {
        hay -= smaller(hay, completed);
        if (!hay)
            *bin += 128; /* 32 extra milk units per two tonnes of cattle */
    }
    *bin = (u16)((*bin & 2047) | ((grain + 5 * hay) << 11));
}
