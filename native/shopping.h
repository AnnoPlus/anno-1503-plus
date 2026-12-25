#pragma once
/* Two one-minute windows, local to the city. Nothing here is saved or
   consulted by the simulation. The constructor clears just the header.
   A sale and a delivery are independent events, often in different places. */
enum { SHOP_LIMIT = 4096, SHOP_OFFSET = 0x33a0, CITY_BYTES = 0xf3b0 };
enum { FILLED_ORDER, SHORT_ORDER, HOME_DELIVERY };
typedef struct { u16 x, y; u8 good, type; } ShopEvent;
typedef struct {
    u32 active, complete, count[2];
    ShopEvent events[2][SHOP_LIMIT];
} ShopLog;
_Static_assert(SHOP_OFFSET + sizeof(ShopLog) == CITY_BYTES, "City shopping buffer");
static inline ShopLog *shopping_log(void *city) {
    return (ShopLog *)((u8 *)city + SHOP_OFFSET);
}
static inline void shopping_event(void *job, u32 good, u32 type) {
    void *city = ptr(job, 0x18);
    if (!city || good == SALT || good >= STOCK_END)
        return;
    ShopLog *log = shopping_log(city);
    u32 page = log->active & 1, n = log->count[page];
    if (n < SHOP_LIMIT)
        log->events[page][n] = (ShopEvent){word(job, 10), word(job, 12), (u8)good, (u8)type};
    if (n <= SHOP_LIMIT)
        log->count[page] = n + 1;
}
static inline void close_shopping_minute(void *city) {
    ShopLog *log = shopping_log(city);
    /* The time from loading a save until the first boundary can be short. */
    if (log->complete < 2)
        log->complete++;
    log->active = (log->active & 1) ^ 1;
    log->count[log->active] = 0;
}
static inline int near_hall(u32 x, u32 y, u32 hx, u32 hy) {
    int dx = (int)x - (int)hx, dy = (int)y - (int)hy;
    return dx >= -24 && dx <= 24 && dy >= -24 && dy <= 24 && dx*dx + dy*dy <= 24*24;
}
typedef struct { u32 filled, shortfall, home, busiest, state; } Shopping;
enum { COUNTING, RECORDED, OVERFLOWED };
typedef struct { u16 filled, shortfall; } ProductOrders;
/* Limit work to the selected hall or counter. One scan covers every good.
   A full buffer is flagged explicitly rather than reporting partial totals. */
static inline Shopping shopping_report(void *city, void *job, ProductOrders *counter) {
    Shopping r = {0};
    if (!city || !job)
        return r;
    const ShopLog *log = shopping_log(city);
    if (log->complete != 2)
        return r;
    u32 page = (log->active & 1) ^ 1, count = log->count[page];
    if (count > SHOP_LIMIT) {
        r.state = OVERFLOWED;
        return r;
    }
    r.state = RECORDED;
    u32 x = word(job, 10), y = word(job, 12);
    u16 sales[STOCK_END];
    for (u32 i = 0; i < STOCK_END; ++i)
        ((volatile u16 *)sales)[i] = 0;
    for (u32 j = 0; j < count; ++j) {
        ShopEvent e = log->events[page][j];
        if (e.good >= STOCK_END)
            continue;
        if (counter) {
            if (e.x != x || e.y != y || e.type == HOME_DELIVERY)
                continue;
            if (e.type == FILLED_ORDER)
                counter[e.good].filled++;
            else
                counter[e.good].shortfall++;
        } else if (near_hall(e.x, e.y, x, y)) {
            if (e.type == HOME_DELIVERY)
                r.home++;
            else if (e.type == SHORT_ORDER)
                r.shortfall++;
            else {
                r.filled++;
                sales[e.good]++;
                if (sales[e.good] > sales[r.busiest])
                    r.busiest = e.good;
            }
        }
    }
    return r;
}
