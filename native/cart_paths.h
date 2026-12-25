#pragma once
#include "footprints.h"
static u32 plot_at(void *island, u32 x, u32 y) {
    u32 dx = x - word(island, 8), dy = y - word(island, 10);
    u32 width = word(island, 12);
    if (dx >= width || dy >= word(island, 14))
        return 0;
    return word(ptr(island, 16), 8 * (dx + width * dy));
}
static int street_tile(u32 id) {
    /* Bridge tiles keep neutral speed but still carry carts. */
    return (id >= 2500 && id <= 2515) || (id >= 2520 && id <= 2535);
}
static int road(void *island, u32 x, u32 y) {
    return street_tile(plot_at(island, x, y));
}
/* A street beside a workshop can be a dead end. Follow only nearby
   road tiles to an inland market before committing tools. Coastal
   warehouses alone left both workshop bins full in live games. Each
   tile enters the queue once. Human placements skip this search. */
typedef struct {
    u32 x, y, distance, dirt_x, dirt_y;
    int pave;
} CartRoute;
static int trace_street(void *island, u32 x, u32 y, u32 width, u32 height, int nearby, int survey, CartRoute *destination) {
    enum { R = 16, W = R * 2 + 1, N = W * W };
    int outside = 0;
    static const int step[] = {-1, 1, -W, W};
    u16 queue[N];
    /* 0 unvisited, 1..4 direction from predecessor, 5 loading point.
       Backtracking follows the same shortest street as the hall check. */
    u64 links[(N + 7) / 8];
    u8 *parent = (u8 *)links;
    for (int j = 0; j < (N + 7) / 8; ++j)
        ((volatile u64 *)links)[j] = 0;
    u32 head = 0, tail = 0;
    u32 mid_x = width / 2, mid_y = height / 2;
    x += mid_x;
    y += mid_y;
    u32 edge[] = {mid_x + 1, width - mid_x, mid_y + 1, height - mid_y};
    for (u32 j = 0; j < 4; j++) {
        int centre = R * W + R + step[j] * (int)edge[j];
        int length = j < 2 ? height : width;
        for (int n = 0; n < length; ++n) {
            int i = centre + (n - length/2) * (j < 2 ? W : 1);
            if (road(island, x + i % W - R, y + i / W - R)) {
                parent[i] = 5;
                queue[tail++] = (u16)i;
            }
        }
    }
    /* Coops and smokehouses have small bins. A nine-step road left
       a full coop untouched even though a cart could reach the hall.
       Count road tiles along the path, including bends. */
    u32 layer_end = tail, distance = 1;
    while (head < tail) {
        if (head == layer_end) {
            if (nearby && distance >= 5)
                break;
            distance++;
            layer_end = tail;
        }
        int at = queue[head++];
        for (u32 j = 0; j < 4; j++) {
            int i = at + step[j];
            if (i < 0 || i >= N || (j < 2 && i / W != at / W)) {
                outside = 1;
                continue;
            }
            if (!survey && (i % W < R-9 || i % W > R+9 || i / W < R-9 || i / W > R+9))
                continue;
            if (parent[i])
                continue;
            parent[i] = (u8)(j + 1);
            u32 id = plot_at(island, x + i % W - R, y + i / W - R);
            if (id == 1301 || id == 1303 || id == 1305) {
                if (destination) {
                    destination->x = x + i % W - R;
                    destination->y = y + i / W - R;
                    destination->distance = distance;
                    destination->pave = 0;
                    /* Start on the hall side where several trips may
                       share a road. Never propose replacing a bridge. */
                    for (int k = at;; k -= step[parent[k] - 1]) {
                        u32 rx = x + k % W - R, ry = y + k / W - R;
                        u32 tile = plot_at(island, rx, ry);
                        if (tile >= 2520 && tile <= 2535 && tile != 2529) {
                            destination->dirt_x = rx;
                            destination->dirt_y = ry;
                            destination->pave = 1;
                            break;
                        }
                        if (parent[k] == 5)
                            break;
                    }
                }
                return 1;
            }
            if (street_tile(id))
                queue[tail++] = (u16)i;
        }
    }
    /* A road leaving the survey may connect farther away. Avoid a
       false warning, but never approve an AI site on that evidence. */
    return survey && outside ? -1 : 0;
}
static inline int cart_path(void *island, u32 x, u32 y, u32 width, u32 height, int nearby) {
    return trace_street(island, x, y, width, height, nearby, 0, 0);
}
static inline int missing_road(void *job, u32 id) {
    void *city = ptr(job, 0x18);
    void *island = city ? ptr(city, 0x20) : 0;
    if (!island || !ptr(island, 16) || word(island, 12) > 256 || word(island, 14) > 256)
        return 0;
    Lot lot = lot_for(id, ((u8 *)job)[0x10]);
    return trace_street(island, word(job, 10), word(job, 12), lot.width, lot.height, 0, 1, 0) == 0;
}
