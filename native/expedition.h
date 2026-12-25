#pragma once
/* An expedition is reconstructed from the hull, its holds and owned
   ports. No saved pointer, hidden cargo, timer or teleport between towns. */
typedef struct { u8 good, slot; u16 tons, price, unused; } Shipment;
static const u8 expedition_goods[] = {WOOD, TOOLS, BRICKS, PLANKS};
static const u8 expedition_load[] = {23, 13, 9, 3};
static void *trade_port(void *city) {
    void **first = ptr(city, 0x310), **end = ptr(city, 0x318);
    if (!town_list(first, end, 1024))
        return 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 id = producer_id(*first);
        if (id == 1302 || id == 1304 || id == 1306)
            return *first;
    }
    return 0;
}
static u32 tropical_crop(void *island) {
    u32 climate = *(u32 *)((u8 *)island + 0x134);
    return climate & BIT(2) ? 812 : climate & BIT(1) ? 813 : 0;
}
/* Lakes use the same tile as the sea. Require an open, three-tile
   channel from a berth to the edge of the island rectangle. Only
   consider a straight approach here. The ship still plots its voyage. */
static int open_berth(void *island, int x, int y, int *tx, int *ty) {
    static const int dx[] = {-1,1,0,0}, dy[] = {0,0,-1,1};
    int ox = word(island,8), oy = word(island,10);
    int w = word(island,12), h = word(island,14);
    for (int r = 5; r <= 8; ++r)
        for (int i = 0; i < 4; ++i) {
            int a = x + 2 + r*dx[i], b = y + 2 + r*dy[i];
            if (plot_at(island,a,b) != 11)
                continue;
            int u = a, v = b;
            for (; u >= ox && u < ox+w && v >= oy && v < oy+h; u += dx[i], v += dy[i]) {
                if (plot_at(island,u,v) != 11 || plot_at(island,u+dy[i],v+dx[i]) != 11 ||
                    plot_at(island,u-dy[i],v-dx[i]) != 11)
                    break;
            }
            if (u < ox || u >= ox+w || v < oy || v >= oy+h) {
                *tx = a;
                *ty = b;
                return 1;
            }
        }
    return 0;
}
static int colony_beach(void *island, Site *site) {
    int w = word(island, 12), h = word(island, 14);
    if (w < 24 || h < 24 || w > 256 || h > 256 || !ptr(island, 16))
        return 0;
    Method preview = (Method)ptr(ptr(island, 0), 0xe0);
    int ox = word(island, 8), oy = word(island, 10);
    /* Only offer coastal pads to the game's full warehouse validator.
       Score the inland approach so the new port can support a hall. */
    int best = 0;
    for (int y = oy + 4; y < oy + h - 7; ++y)
        for (int x = ox + 4; x < ox + w - 7; ++x) {
            if (plot_at(island, x+1, y+1) == 11 ||
                (plot_at(island, x+1, y-2) != 11 && plot_at(island, x+1, y+5) != 11 &&
                 plot_at(island, x-2, y+1) != 11 && plot_at(island, x+5, y+1) != 11))
                continue;
            for (int facing = 0; facing < 4; ++facing) {
                Site p = {1302, (u16)x, (u16)y, (u16)facing, 0};
                if (!preview(island, (uptr)&p, BIT(25), 0) || p.id != 1302 || (u8)p.quality != 0x30)
                    continue;
                int tx, ty;
                if (!open_berth(island, x, y, &tx, &ty))
                    break;
                int score = 1;
                for (int j = -8; j <= 10; j += 2)
                    for (int i = -8; i <= 10; i += 2) {
                        u32 t = plot_at(island, x+i, y+j);
                        score += t == 1 || t == 2 || (t >= 350 && t < 425);
                    }
                if (score > best) {
                    *site = p;
                    best = score;
                }
                break;
            }
        }
    return best > 0;
}
static int sail_to(void *ship, void *island, int x, int y) {
    int tx, ty;
    return open_berth(island, x, y, &tx, &ty) && sail_idle(ship, tx+0.5f, ty+0.5f);
}
static u32 hold_tons(void *ship, u32 slot) {
    return word(ship, 0x152 + slot * 24) / 256;
}
static u32 manifest(void *ship, u32 slot) {
    return ((u8 *)ship)[0x150 + slot * 24];
}
static int freight_order(void *ship, void *city, u32 slot, u32 good, u32 tons, int unload) {
    void *owner = ptr(ship, 0x270);
    if (!tons || !owner || ptr(city, 0x28) != owner || city != nearby_port(ship, 0) ||
        blockaded(owner, *(float *)((u8 *)ship+0x28), *(float *)((u8 *)ship+0x30)))
        return 0;
    Shipment order = {(u8)good, (u8)slot, (u16)tons, 0, 0};
    void *world = ptr(ship, 0x20);
    /* A domestic construction shipment uses the same warehouse order
       as a manual load. An outstanding offer to buy tools is a market
       target, not a reservation against the owner's own construction. */
    if (!unload && (good == WOOD || good == TOOLS || good == BRICKS || good == PLANKS)) {
        u32 keep = rival_floor(city, good), have = *stock(city, good);
        if (have < keep + 256)
            return 0;
        order.tons = (u16)smaller(tons, (have - keep) / 256);
        return ((Transfer)ptr(ptr(world,0),0x208))(world, (u8 *)&order, ship, 0, city) > 0;
    }
    return route_transfer(world, (u8 *)&order, ship, unload, city) > 0;
}
/* Stage surplus independently. A competing cart, sale, or building
   purchase can consume one stockpile while the next is replenished. */
static u32 kit_index(u32 good) {
    for (u32 j = 0; j < 4; ++j)
        if (good == expedition_goods[j])
            return j;
    return 4;
}
/* Anno packs the first available hold, regardless of the requested
   slot. Re-read the manifest after every command, including unloads. */
static u32 kit_slot(void *ship, u32 good) {
    u32 empty = 4;
    for (u32 j = 0; j < 4; ++j) {
        if (hold_tons(ship, j)) {
            if (manifest(ship, j) == good)
                return j;
        } else if (empty == 4)
            empty = j;
    }
    return empty;
}
enum { FOREIGN_LOAD = -1, WAIT_FOR_STOCK, LOAD_SURPLUS, PROVISIONED };
static int provision_status(void *city, void *ship) {
    u32 aboard[4] = {0};
    for (u32 slot = 0; slot < 4; ++slot) {
        u32 n = hold_tons(ship, slot);
        if (!n)
            continue;
        u32 j = kit_index(manifest(ship, slot));
        if (j == 4 || aboard[j] || n > expedition_load[j])
            return FOREIGN_LOAD;
        aboard[j] = n;
    }
    int state = PROVISIONED;
    for (u32 j = 0; j < 4; ++j) {
        if (aboard[j] == expedition_load[j])
            continue;
        u32 good = expedition_goods[j];
        if (*stock(city, good) >= rival_floor(city, good) + 256)
            return LOAD_SURPLUS;
        state = WAIT_FOR_STOCK;
    }
    return state;
}
static int load_expedition(void *city, void *ship) {
    if (provision_status(city, ship) == LOAD_SURPLUS)
        for (u32 j = 0; j < 4; ++j) {
            u32 good = expedition_goods[j], slot = kit_slot(ship, good);
            if (slot >= 4)
                return 0;
            u32 need = expedition_load[j] - hold_tons(ship, slot);
            if (need)
                freight_order(ship, city, slot, good, need, 0);
        }
    return provision_status(city, ship) == PROVISIONED;
}
static void *merchant_hull(void *owner, void *world) {
    void *node = ptr(owner, 0x2e8);
    for (u32 j = 0; node && j < 256; j++, node = ptr(node, 8)) {
        void *ship = ptr(node, 16);
        if (!ship || ptr(ship, 0x270) != owner || ptr(ship, 0x20) != world ||
            !word(ship, 0xc0) || ((u8 *)ship)[0xce] || *assignment(ship) || !ptr(ship, 0x10))
            continue;
        u32 count = control(ptr(ship, 0x10), 0x118, 0);
        if (count < 4 || count > 8 || control(ptr(ship, 0x10), 0x110, 0) < 23*256)
            continue;
        for (u32 i = 4; i < count; ++i)
            if (hold_tons(ship, i))
                return 0;
        if (word(ship, 0x278) || *(float *)((u8 *)ship + 0x34) || *(float *)((u8 *)ship + 0x3c))
            return 0;
        return ship;
    }
    return 0;
}
/* A new town's residence vector often contains a single null slot. */
static int production_outpost(void *city) {
    void **first = ptr(city, 0x2b0), **end = ptr(city, 0x2b8);
    if (!town_list(first, end, 8192))
        return 0;
    for (; first != end; ++first)
        if (*first)
            return 0;
    return 1;
}
static void land_supplies(void *ship, void *away) {
    for (u32 j = 4; j-- > 0;) {
        u32 n = hold_tons(ship, j);
        if (n && kit_index(manifest(ship,j)) < 4)
            freight_order(ship, away, j, manifest(ship,j), n, 1);
    }
}
static void found_port(void *ship, Site site, u32 seat) {
    site.quality = 0;
    if (!((Method)ptr(ptr(ship,0),0x180))(ship, (uptr)&site, BIT(25), 0) || site.id != 1302)
        return;
    ((Method)ptr(ptr(ship,0),0x188))(ship, (uptr)&site, seat, 0);
    void *away = nearby_port(ship, 0);
    if (away && ptr(away,0x28) == ptr(ship,0x270) && production_outpost(away))
        land_supplies(ship, away);
}
/* The original trade planner can send an idle ship elsewhere before
   the town's next planning pass. Check the last few tiles of a founding
   voyage against its exact berth and manifest. Leave other ships alone. */
static void check_landfall(void *ship) {
    void *owner = ptr(ship,0x270), *world = ptr(ship,0x20);
    u32 seat = owner ? *(u32 *)((u8 *)owner+8) : 0;
    if (!world || seat < 1 || seat > 3 || ((u8 *)ship)[0xce] || !ptr(ship,0x10))
        return;
    float x = *(float *)((u8 *)ship+0x280), y = *(float *)((u8 *)ship+0x284);
    if (!(x > 0 && x < 65535 && y > 0 && y < 65535) ||
        distance2(ship,x,y) > 16 || control(ptr(ship,0x10),0x118,0) < 4)
        return;
    for (u32 j = 0; j < 4; ++j) {
        u32 slot = kit_slot(ship, expedition_goods[j]);
        if (slot == 4 || hold_tons(ship, slot) != expedition_load[j])
            return;
    }
    u32 count = *(u32 *)((u8 *)world+0x6e40);
    if (count > 255)
        return;
    for (u32 i = 0; i < count; ++i) {
        void *island = ptr(world,0x6648+8*i);
        if (!island || ptr(island,104) || !tropical_crop(island) ||
            !ptr(island,16) || plot_at(island,(u32)x,(u32)y) != 11)
            continue;
        Site site = {0};
        int tx, ty;
        if (colony_beach(island,&site) && open_berth(island,site.x,site.y,&tx,&ty) &&
            x == tx+0.5f && y == ty+0.5f && distance2(ship,site.x+2,site.y+2) <= 100)
            found_port(ship, site, seat);
        return;
    }
}
static void overseas(void *city, u32 seat, int cash) {
    void *port = trade_port(city), *owner = rival_owner(city);
    if (!port || !owner || !ptr(owner, 0x10))
        return;
    void *world = ptr(owner, 0x10);
    u32 count = *(u32 *)((u8 *)world + 0x6e40);
    if (!count || count > 255)
        return;
    void *ship = merchant_hull(owner, world);
    if (!ship)
        return;
    void *docked = nearby_port(ship, 0);
    int hx = word(port, 10), hy = word(port, 12);
    void *away = 0, *target = 0;
    u32 best = ~0u;
    for (u32 i = 0; i < count; i++) {
        void *island = ptr(world, 0x6648 + 8*i);
        if (!island || island == ptr(city, 0x20) || !tropical_crop(island))
            continue;
        void *other = ptr(island, 104);
        if (other) {
            if (ptr(other, 0x28) == owner && trade_port(other) && production_outpost(other)) {
                target = island;
                away = other;
                break;
            }
            continue;
        }
        int dx = word(island, 8) + word(island, 12)/2 - hx;
        int dy = word(island, 10) + word(island, 14)/2 - hy;
        u32 cost = (u32)(dx*dx + dy*dy) + (tropical_crop(island) == 812 ? 0 : 160000);
        if (cost < best) {
            target = island;
            best = cost;
        }
    }
    if (!target)
        return;
    int loaded = 0;
    for (u32 j = 0; j < 4; j++) {
        if (!hold_tons(ship, j))
            continue;
        u32 g = manifest(ship, j);
        if (g == SPICES || g == 11 || g == SALT) {
            if (docked != city) {
                sail_to(ship, ptr(city, 0x20), hx, hy);
                return;
            }
            freight_order(ship, city, j, g, hold_tons(ship, j), 1);
            if (hold_tons(ship,j))
                return;
        } else if (kit_index(g) < 4)
            loaded = 1;
        else
            return;
    }
    if (!away) {
        int state = provision_status(city, ship);
        if (state < 0 || (!loaded && (docked != city || cash < 5000 || !state)))
            return;
        if (state != PROVISIONED && docked != city) {
            sail_to(ship, ptr(city, 0x20), hx, hy);
            return;
        }
        if (!state)
            return;
        Site p = {0};
        if (!colony_beach(target, &p))
            return;
        if (state != PROVISIONED && !load_expedition(city, ship))
            return;
        if (distance2(ship, p.x+2, p.y+2) > 100) {
            sail_to(ship, target, p.x, p.y);
            return;
        }
        /* The ship checks its holds, funds, position and coast before
           paying for the new warehouse. Only the ship may found a town. */
        found_port(ship, p, seat);
        return;
    }
    if (docked != away) {
        void *pier = trade_port(away);
        /* A competing order can recall a ship before final unloading. */
        if (!loaded && docked == city && *stock(away, PLANKS) < 2*256 &&
            *stock(city, PLANKS) >= rival_floor(city, PLANKS) + 2*256)
            loaded = freight_order(ship, city, 0, PLANKS, 2, 0);
        if (loaded || *stock(away, SPICES) >= 256 || *stock(away, 11) >= 256 ||
            *stock(away, SALT) >= 5*256)
            sail_to(ship, target, word(pier, 10), word(pier, 12));
        return;
    }
    land_supplies(ship, away);
    if (hold_tons(ship, 0))
        return;
    if (freight_order(ship, away, 0, SPICES, 12, 0) ||
        freight_order(ship, away, 0, 11, 12, 0) ||
        freight_order(ship, away, 0, SALT, 8, 0))
        sail_to(ship, ptr(city, 0x20), hx, hy);
}
/* A producing island needs an inland cart before spending on fields.
   Seek room around the hall for a spur and a three-tile field farm. */
static int farm_ground(void *island, int x, int y) {
    u32 t = plot_at(island, x, y);
    return open_ground(island, x, y) || (t >= 350 && t <= 425);
}
static void establish_outpost(void *city, u32 seat, u32 crop, u32 farms, u32 turn) {
    void *island = ptr(city, 0x20), *port = trade_port(city);
    if (!port || repair_freight(city, seat, turn) || (farms & farms_present(crop)))
        return;
    void **first = ptr(city, 0x310), **end = ptr(city, 0x318);
    void *hall = 0;
    for (; first != end; first++) {
        if (!*first || ptr(*first, 0x18) != city)
            continue;
        u32 id = producer_id(*first);
        if (id == 1301 || id == 1303 || id == 1305) {
            hall = *first;
            break;
        }
    }
    if (!hall) {
        if (*stock(city, WOOD) < 7*256 || *stock(city, TOOLS) < 3*256)
            return;
        Site best = {0};
        int score = 0;
        for (int dy = -10; dy <= 10; dy++)
            for (int dx = -10; dx <= 10; dx++) {
                int x = word(port, 10) + dx, y = word(port, 12) + dy;
                if (!farm_ground(island,x,y) || dx*dx + dy*dy > 100)
                    continue;
                Site site = {1301, (u16)x, (u16)y, 0, 0};
                if (!valid_site(city, &site))
                    continue;
                int value = 0;
                for (int j = -4; j <= 6; ++j)
                    for (int i = -4; i <= 7; ++i)
                        value += farm_ground(island, x+i, y+j);
                if (value > score) {
                    score = value;
                    best = site;
                }
            }
        if (best.id)
            ((Method)ptr(ptr(city,0),0x160))(city, (uptr)&best, seat, 0);
        return;
    }
    if (*stock(city, BRICKS) < 8*256 || *stock(city, PLANKS) < 2*256 ||
        *stock(city, WOOD) < 3*256 || *stock(city, TOOLS) < 4*256)
        return;
    int hx = word(hall, 10), hy = word(hall, 12);
    Site spur = {0};
    for (int r = 1; r <= 7; r++)
        for (int dy = -r; dy <= r; dy++)
            for (int dx = -r; dx <= r; dx++) {
                if (dy != -r && dy != r && dx != -r && dx != r)
                    continue;
                int x = hx + dx, y = hy + dy;
                if (!farm_ground(island, x, y))
                    continue;
                if (industry_site(city, crop, x, y, seat))
                    return;
                if (spur.id)
                    continue;
                Site tile = {2520, (u16)x, (u16)y, 0, 0};
                if ((plot_at(island,x-1,y)==1301 || plot_at(island,x+1,y)==1301 ||
                     plot_at(island,x,y-1)==1301 || plot_at(island,x,y+1)==1301 ||
                     cart_path(island,x,y,1,1,1)) && valid_site(city, &tile))
                    spur = tile;
            }
    if (spur.id)
        ((Method)ptr(ptr(city,0),0x160))(city, (uptr)&spur, seat, 0);
}
