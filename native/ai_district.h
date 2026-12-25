#pragma once
/* A plan is local to one decision. Never keep building pointers across
   a purchase, or reserve tiles in the player's map or save data. */
typedef struct { int x, y; Lot size; } Plot;
typedef struct { Plot lots[6]; u32 count; } District;
static int fits_plan(const District *plan, Plot p) {
    for (u32 j = 0; j < plan->count; ++j) {
        Plot q = plan->lots[j];
        if (p.x < q.x + q.size.width && q.x < p.x + p.size.width &&
            p.y < q.y + q.size.height && q.y < p.y + p.size.height)
            return 0;
    }
    return 1;
}
static int open_ground(void *island, int x, int y) {
    u32 tile = plot_at(island, x, y);
    return tile == 1 || tile == 2 || (tile >= 68 && tile <= 73);
}
static int free_plot(void *island, Plot p) {
    for (int dy = 0; dy < p.size.height; ++dy)
        for (int dx = 0; dx < p.size.width; ++dx)
            if (!open_ground(island, p.x + dx, p.y + dy))
                return 0;
    return 1;
}
static int frontage(void *island, Plot p) {
    int w = p.size.width, h = p.size.height;
    for (int dx = (w - 1) / 2; dx <= w / 2; dx++)
        if (road(island, p.x + dx, p.y - 1) || road(island, p.x + dx, p.y + h))
            return 1;
    for (int dy = (h - 1) / 2; dy <= h / 2; dy++)
        if (road(island, p.x - 1, p.y + dy) || road(island, p.x + w, p.y + dy))
            return 1;
    return 0;
}
static Lot civic_lot(u32 id, int turn) {
    Lot size = id == 1325 ? (Lot){6, 7} : id == 1346 ? (Lot){5, 4} :
               id == 1335 || id == 1320 ? (Lot){4, 3} : (Lot){1, 1};
    return turn ? (Lot){size.height, size.width} : size;
}
/* Centre each footprint rather than its north corner. Hold space for
   missing facilities even before the player reaches the unlock. */
static void reserve_site(District *plan, void *island, u32 id, int cx, int cy) {
    if (plan->count == sizeof(plan->lots) / sizeof(*plan->lots))
        return;
    for (int r = 0; r <= 12; r++)
        for (int dy = -r; dy <= r; dy++)
            for (int dx = -r; dx <= r; dx++) {
                if (dx != -r && dx != r && dy != -r && dy != r)
                    continue;
                for (int turn = 0; turn <= (id >= 1320); ++turn) {
                    Lot s = civic_lot(id, turn);
                    Plot p = {cx + dx - s.width / 2, cy + dy - s.height / 2, s};
                    if (fits_plan(plan, p) && frontage(island, p) && free_plot(island, p)) {
                        plan->lots[plan->count++] = p;
                        return;
                    }
                }
            }
}
static void plan_services(District *plan, void *city, int cx, int cy) {
    void *island = ptr(city, 0x20);
    void **first = ptr(city, 0x250), **end = ptr(city, 0x258);
    if (!town_list(first, end, 1024))
        return;
    int tavern = 0, school = 0, church = 0, chapel = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 id = producer_id(*first);
        tavern |= id == 1335;
        school |= id == 1346 || id == 1347 || id == 1379;
        church |= id == 1325 || id == 1321;
        chapel |= id == 1320;
    }
    if (!tavern) reserve_site(plan, island, 1335, cx, cy);
    if (!chapel && !church) reserve_site(plan, island, 1320, cx, cy);
    if (!school) reserve_site(plan, island, 1346, cx, cy);
    if (!church) reserve_site(plan, island, 1325, cx, cy);
}

/* AnnoWelt's market search normally registers up to four worker origins.
   Carts instead stop just inside a walkable edge subcell. The callback
   resolves a producer from that tile, so registering the road itself would
   lose the job. No change to worker spawns, movement or cargo accounting. */
typedef void (*CartStop)(void *, float, float);
EXPORT void cart_stops(void *job, void *worker, u32 flags, void *search) {
    (void)worker;
    u32 state = ((u8 *)job)[0x10];
    if (((state & 0x10) && !(flags & 0x40)) || ((state & 0x20) && !(flags & 0x10)))
        return;
    void *city = ptr(job, 0x18);
    void *island = city ? ptr(city, 0x20) : 0;
    if (!island || !ptr(island, 16) || !ptr(job, 0x20))
        return;
    Lot lot = lot_for(producer_id(job), state);
    u32 x = word(job, 10), y = word(job, 12);
    CartStop stop = (CartStop)ptr(ptr(search, 0), 0xe8);
    const float inset = 1.0f / 6;
    for (u32 n = 0; n < lot.width; n++) {
        if (road(island, x+n, y-1))
            stop(search, x+n+0.5f, y+inset);
        if (road(island, x+n, y+lot.height))
            stop(search, x+n+0.5f, y+lot.height-inset);
    }
    for (u32 n = 0; n < lot.height; n++) {
        if (road(island, x-1, y+n))
            stop(search, x+inset, y+n+0.5f);
        if (road(island, x+lot.width, y+n))
            stop(search, x+lot.width-inset, y+n+0.5f);
    }
}

/* Start at every edge tile and work outwards. A path may turn, traverse
   existing dead ends and reach a hall directly. Never cross a building
   or crop, even when a preview would allow replacing it. The first
   paid tile is the one nearest the working road. Replan after each
   purchase since other controllers may build on the same street. */
static int connect_cart(void *city, u32 seat, Plot p) {
    void *island = ptr(city, 0x20);
    int w = p.size.width, h = p.size.height;
    if (cart_path(island, p.x, p.y, w, h, 0))
        return 0;
    /* A coastal road can turn twice before it clears planted crops.
       The island-23 tobacco route needs nine steps including five
       existing roads. Keep the same bounded survey and one-tile order. */
    enum { R = 10, W = 21, N = W * W, LIMIT = 12 };
    u16 queue[N];
    u8 seen[N];
    for (int k = 0; k < N; ++k)
        ((volatile u8 *)seen)[k] = 0;
    static const int step[] = {-1,1,-W,W};
    int ox = p.x + w / 2 - R, oy = p.y + h / 2 - R;
    int head = 0, tail = 0;
    for (int j = 0; j < 4; j++) {
        int edge = j < 2 ? h : w;
        for (int offset = 0; offset < edge; ++offset) {
            int x = p.x + (j < 2 ? (j ? w : -1) : offset);
            int y = p.y + (j < 2 ? offset : (j == 3 ? h : -1));
            int i = (y - oy) * W + x - ox;
            queue[tail++] = (u16)i;
            seen[i] = 1;
        }
    }
    while (head < tail) {
        int i = queue[head++], x = ox + i % W, y = oy + i / W;
        u32 terrain = plot_at(island, x, y);
        int empty = open_ground(island, x, y) || (terrain >= 350 && terrain <= 425);
        Site link = {2520, (u16)x, (u16)y, 0, 0};
        if (empty ? !valid_site(city, &link) : !road(island, x, y))
            continue;
        if (empty && cart_path(island, x, y, 1, 1, 0)) {
            ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&link, seat, 0);
            return 1;
        }
        if (seen[i] >= LIMIT)
            continue;
        for (int j = 0; j < 4; ++j) {
            int k = i + step[j];
            if (k < 0 || k >= N || (j < 2 && i / W != k / W) || seen[k])
                continue;
            int nx = ox + k % W, ny = oy + k / W;
            if (nx >= p.x && nx < p.x + w && ny >= p.y && ny < p.y + h)
                continue;
            u32 id = plot_at(island, nx, ny);
            if (empty && (id == 1301 || id == 1303 || id == 1305)) {
                ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&link, seat, 0);
                return 1;
            }
            seen[k] = seen[i] + 1;
            queue[tail++] = (u16)k;
        }
    }
    return 0;
}
/* Read facing from the live building. The low two bits rotate the lot.
   Check empty workshops as well as full ones. Rotate past an impossible
   site instead of permanently starving the rest of the town. */
static int repair_freight(void *city, u32 seat, u32 turn) {
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!first || first == end || !town_list(first, end, 8192))
        return 0;
    u32 count = (u32)(end - first);
    for (u32 j = 0; j < smaller(count, 8); j++) {
        void *job = first[(turn * 8 + j) % count];
        if (!job || ptr(job, 0x18) != city || !ptr(job, 0x20))
            continue;
        u32 id = producer_id(job);
        if (!((id >= 801 && id <= 827) || (id >= 1001 && id <= 1060) ||
              id == 1203 || id == 1205 || id == 1206 || id == 1210 ||
              id == 1212 || id == 1214 || id == 1216 || id == 1217))
            continue;
        Plot p = {word(job, 10), word(job, 12), lot_for(id, ((u8 *)job)[0x10])};
        if (connect_cart(city, seat, p))
            return 1;
    }
    return 0;
}

/* A second cart is worth the extra ten gold per minute only where
   multiple producers are waiting on this particular inland hall. Check
   the first reachable hall, not an overlapping circle on the map. */
static int strengthen_hall(void *city, void *hub, u32 seat, u32 mask, int treasury) {
    if (!(mask & BIT(5)) || treasury < 3000 || producer_id(hub) != 1301 ||
        *stock(city, WOOD) < 12*256 || *stock(city, TOOLS) < 8*256 ||
        *stock(city, PLANKS) < 10*256)
        return 0;
    u32 sales = *(u32 *)((u8 *)city + 0x750) / 7;
    u32 upkeep = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
    if (sales < upkeep + 20)
        return 0;
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!first || !town_list(first, end, 8192))
        return 0;
    u32 x = word(hub, 10), y = word(hub, 12), turn = ((u8 *)hub)[16] & 3;
    u32 width = turn & 1 ? 3 : 4, height = 7 - width, waiting = 0;
    for (; first != end; first++) {
        void *job = *first;
        if (!job || ptr(job, 0x18) != city || !ptr(job, 0x20) || (((u8 *)job)[16] & 0x30) ||
            word(job, 0x28) < 3*256 || word(job, 0x2a))
            continue;
        u32 px = word(job, 10), py = word(job, 12);
        if (px + 14 - x > 28 || py + 14 - y > 28)
            continue;
        u32 id = producer_id(job);
        u32 good = is_coop(id) ? FRESH_EGGS : prepared_good(id);
        if (!good)
            good = control(ptr(job, 0x20), 0x160, 0);
        if (!good || good >= STOCK_END || (good >= TAVERN && good < CLAY) ||
            *stock(city, good) >= 5*256 || *stock(city, good) + 256 > capacity(city))
            continue;
        Lot lot = lot_for(id, ((u8 *)job)[16]);
        CartRoute hall;
        if (!trace_street(ptr(city, 0x20), px, py, lot.width, lot.height, 0, 0, &hall) ||
            hall.x - x >= width || hall.y - y >= height || ++waiting < 3)
            continue;
        Site upgrade = {1303, (u16)x, (u16)y, (u16)turn, 0};
        if (!valid_site(city, &upgrade))
            return 0;
        ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&upgrade, seat, 0);
        return 1;
    }
    return 0;
}

/* Forecast the next minute in 1/256 tonnes. Tavern sales decay by
   1/32 every ten seconds. Sales alone underestimate a dry district,
   so budget one still per 125 residents as an initial estimate. */
typedef struct {
    u32 residents, drinks, drink_rate, stills, queued;
} SupplyPlan;
static void survey_demand(void *city, SupplyPlan *plan) {
    void **first = ptr(city, 0x2b0), **end = ptr(city, 0x2b8);
    if (town_list(first, end, 8192))
        for (; first != end; first++)
            if (*first && ptr(*first, 0x18) == city)
                plan->residents += word(*first, 0x50);
    plan->residents /= 64;
    plan->drinks = *stock(city, SPIRITS) + *stock(city, BEER) + *stock(city, RUM);
    first = ptr(city, 0x250);
    end = ptr(city, 0x258);
    if (!town_list(first, end, 1024))
        return;
    for (; first != end; first++)
        if (*first && ptr(*first, 0x18) == city && producer_id(*first) == 1335) {
            plan->drinks += tavern_stock(*first, TAVERN);
            plan->drink_rate += word(*first, 0x2a) * 6u / 32;
        }
}
static u32 still_target(const SupplyPlan *plan) {
    u32 rate = (plan->residents * 128 + 124) / 125;
    if (rate < plan->drink_rate)
        rate = plan->drink_rate;
    return smaller(4, (rate + 127) / 128);
}
static int expand_spirits(void *city, u32 mask, u32 farms, const SupplyPlan *plan, int cash) {
    u32 n = plan->stills;
    if (!(mask & BIT(1)) || !n || n >= still_target(plan) || cash < 4000 ||
        plan->drinks >= 2 * 256 || plan->queued >= 256 || farms * 3 < 2 * (n + 1))
        return 0;
    /* One still uses 1 t/min. Keep the last shopping cycle and four
       minutes of input for every line, including the proposed one. */
    return *stock(city, POTATO) >= 4 * (n + 1) * 256 + accounts(city)->previous[1] &&
           *stock(city, WOOD) >= 16 * 256 && *stock(city, TOOLS) >= 8 * 256;
}
/* Work back from the next missing bill. Rotate past a candidate if
   a quarry lacks a legal deposit or an input is still on the road. */
static u32 priority_workshop(void *city, u32 mask, u32 built, u32 turn) {
    static const u16 needs[] = {1048, 1035, 1054, 1055, 1051, 1049, 1056, 1057, 1058, 1042, 1022};
    enum { COUNT = sizeof(needs) / sizeof(*needs) };
    for (u32 i = 0; i < COUNT; i++) {
        u32 id = needs[(i + turn) % COUNT];
        u32 bit = has_industry(id);
        if (!bit || (built & bit))
            continue;
        if (id == 1056 && *stock(city, CUT_STONE) >= 4 * 256)
            continue;
        if (id == 1054 && *stock(city, BRICKS) >= 20 * 256 && *stock(city, GLASS) >= 2 * 256)
            continue;
        if (choose_industry(city, mask, ~bit, 1) == id)
            return id;
    }
    return 0;
}
/* A paid workshop can idle while a stockpile lasts. Use the original
   on/off command so Anno charges its paused rate. Different stop and
   resume thresholds prevent repeated changes between cart arrivals. */
static int production_shift(void *city, u32 id) {
    u32 g, low, high;
    switch (id) {
    case 1019: g = TOOLS; low = 30; high = 52; break;
    case 1022: g = SALT; low = 6; high = 14; break;
    case 1035: g = CHARCOAL; low = 8; high = 18; break;
    case 1048: g = PLANKS; low = 12; high = 22; break;
    case 1049: g = BARRELS; low = 4; high = 10; break;
    case 1051: g = NAILS; low = 6; high = 12; break;
    case 1052: g = PAPER; low = 8; high = 16; break;
    case 1053: g = BOOKS; low = 4; high = 10; break;
    case 1054:
        if (*stock(city, CLAY) <= 6*256 || *stock(city, SAND) <= 4*256)
            return 1;
        return *stock(city, CLAY) >= 20*256 && *stock(city, SAND) >= 12*256 ? 0 : -1;
    case 1055: g = BRICKS; low = 30; high = 48; break;
    case 1056: g = QUARRIED_STONE; low = 6; high = 15; break;
    case 1057: g = CUT_STONE; low = 8; high = 18; break;
    case 1058: g = GLASS; low = 6; high = 14; break;
    case 1060: g = SPIRITS; low = 4; high = 10; break;
    default: return -1;
    }
    u32 n = *stock(city, g);
    return n >= high*256 ? 0 : n <= low*256 ? 1 : -1;
}
static void apply_shift(void *city, void *job, int wanted) {
    if (wanted < 0 || !ptr(job,0) || (((u8 *)job)[0x10] & 0x30))
        return;
    uptr base = (uptr)ptr(city,0) - 0xfc678;
    if ((uptr)ptr(job,0) != base + 0xf6df8 && (uptr)ptr(job,0) != base + 0xf8428)
        return;
    if (control(job, 0x190, 0) != (u32)wanted)
        ((Method)ptr(ptr(job,0),0x198))(job, 0, (uptr)wanted, 0);
}
