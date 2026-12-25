/* Input from the ignored generated_landfalls Rust test. Use real Plus lot
   dimensions and placement geology. Coast samples cannot prove slope,
   ownership, resource clearance or the final game placement decision. */
#include <stdio.h>
#include <string.h>
#include "../native/footprints.h"
typedef unsigned int u32;
static unsigned word(const void *p, unsigned at) {
    unsigned short n;
    memcpy(&n, (const char *)p + at, sizeof(n));
    return n;
}
static void *ptr(void *island, unsigned at) {
    return at == 0x20 ? island : NULL;
}
#include "../native/prospect.h"

enum { SIDE = 128 };
static char land[SIDE][SIDE + 1];

static int space(int x, int y, Lot lot) {
    /* Reserve a strip for roads around all sides. */
    if (x < 1 || y < 1 || x + lot.width >= SIDE || y + lot.height >= SIDE)
        return 0;
    for (int j = y - 1; j <= y + lot.height; ++j)
        for (int i = x - 1; i <= x + lot.width; ++i)
            if (land[j][i] != '#')
                return 0;
    return 1;
}
static int check(int left, int top, int py, int west) {
    unsigned short island[0x140 / 2] = {0};
    island[4] = left;
    island[5] = top;
    island[6] = island[7] = SIDE;
    island[0x134 / 2] = 0x1909; /* Northern starting island */
    int shore = west ? 0 : SIDE - 1;
    while (shore >= 0 && shore < SIDE && land[py][shore] != '#')
        shore += west ? 1 : -1;
    if (shore < 0 || shore >= SIDE)
        return 0;
    /* Look for two distinct lots near the landing. Six tiles between
       anchors on one axis leave a road between the two 3 by 4 lots. */
    int lo[2] = {SIDE, SIDE}, hi[2] = {-1, -1};
    for (int kind = 0; kind < 2; ++kind) {
        unsigned id = kind ? 1056 : 1054;
        for (int y = py - 24; y <= py + 24; ++y) {
            for (int x = shore - 24; x <= shore + 24; ++x) {
                int dx = x - shore, dy = y - py;
                if (dx*dx + dy*dy > 24*24 || !deposit(island, id, left + x, top + y))
                    continue;
                if (!space(x, y, lot_for(id, 0)) && !space(x, y, lot_for(id, 1)))
                    continue;
                if (kind) {
                    if (hi[0] >= 0 && (x <= hi[0]-6 || x >= lo[0]+6 ||
                                        y <= hi[1]-6 || y >= lo[1]+6))
                        return 1;
                } else {
                    if (x < lo[0]) lo[0] = x;
                    if (x > hi[0]) hi[0] = x;
                    if (y < lo[1]) lo[1] = y;
                    if (y > hi[1]) hi[1] = y;
                }
            }
        }
    }
    return 0;
}
int main(void) {
    int left, top, py, west, layout, seat, count = 0, misses = 0;
    unsigned seed;
    while (scanf("%u%d%d%d%d%d%d", &seed, &layout, &seat, &left, &top, &py, &west) == 7) {
        if (py < 0 || py >= SIDE)
            return 2;
        for (int r = 0; r < SIDE; ++r)
            if (scanf("%128s", land[r]) != 1 || strlen(land[r]) != SIDE)
                return 2;
        ++count;
        if (!check(left, top, py, west)) {
            ++misses;
            fprintf(stderr, "No pair near shore for seed %u layout %d seat %d\n", seed, layout, seat);
        }
    }
    printf("%d of %d landfalls have room for both sites.\n", count - misses, count);
    return !count || misses || !feof(stdin);
}
