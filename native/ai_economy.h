#pragma once
#include "flows.h"
#include "maintenance.h"

/* Rebuilt from the same saved counters on every peer. Units below are
   1/256 tonnes, including rates per minute. A cart load is never stock. */
enum { HORIZON = 10 };
typedef struct {
    u16 output, alternate, raw, other;
    int upkeep;
} LineCost;
static const LineCost line_cost[] = {
#define LINE(id, out, alt, raw, other, paused, active) \
    [id] = {256*(out), 256*(alt), 256*(raw), 256*(other), active},
#include "industry.def"
#undef LINE
};
typedef struct {
    u32 made, used;
    u16 waiting, keep;
} FlowBalance;
typedef struct {
    FlowBalance goods[STOCK_END];
    u32 reserve, margin, priority;
} TownPlan;

static void start_plan(TownPlan *p, void *city, const SupplyPlan *supply) {
    for (u32 j = 0; j < sizeof(*p); j++)
        ((volatile u8 *)p)[j] = 0;
    u32 sales = *(u32 *)((u8 *)city + 0x750) / 7;
    u32 upkeep = *(u32 *)((u8 *)city + 0x748) + *(u32 *)((u8 *)city + 0x74c);
    p->reserve = 1500 + HORIZON * smaller(500, upkeep - smaller(upkeep, sales));
    p->margin = sales - smaller(sales, upkeep);
    Accounts *book = accounts(city);
    for (u32 j = 0; j < PERISHABLE; j++) {
        u32 sold = book->previous[j] + book->current[j];
        p->goods[perishable[j].good].used = sold * 30000 / (2 * BATCH_PERIOD);
    }
    p->goods[SPIRITS].used = supply->drink_rate;
    void **first = ptr(city, 0x250), **end = ptr(city, 0x258);
    u32 schools = 0, repairs = 0, church = 0;
    if (town_list(first, end, 1024))
        for (; first != end; first++) {
            if (!*first || ptr(*first, 0x18) != city || !ptr(*first, 0x20))
                continue;
            u32 id = producer_id(*first);
            BuildingUpkeep needs = building_upkeep(id);
            schools += needs.books;
            repairs += needs.repairs;
            church |= id == 1321 || id == 1325 || id == 1330;
        }
    p->goods[BOOKS].used += 256 * schools / SCHOOL_PERIOD;
    p->goods[PLANKS].used = p->goods[NAILS].used = 256 * repair_lots(repairs) / REPAIR_PERIOD;
    if (!schools || !church) {
        Masonry bill = masonry(schools ? 1325 : 1346);
        p->goods[PLANKS].keep = bill.planks * 256;
        p->goods[NAILS].keep = bill.nails * 256;
        p->goods[CUT_STONE].keep = bill.stone * 256;
        p->goods[GLASS].keep = bill.glass * 256;
        p->goods[BRICKS].keep = (schools ? 20 : 6) * 256;
    }
    p->goods[WOOD].keep = 16 * 256;
    p->goods[TOOLS].keep = 12 * 256;
}
static int planned_rates(u32 id, FlowRates *r) {
    if (id >= sizeof(line_cost)/sizeof(*line_cost))
        return 0;
    LineCost c = line_cost[id];
    return production_rates(r, id, c.output, c.alternate, c.output, c.raw, c.other);
}
static void count_line(TownPlan *p, u32 id, const FlowRates *r, u32 percent, u32 waiting) {
    FlowBalance *bin = &p->goods[r->out[0].good];
    bin->waiting = (u16)smaller(65535, bin->waiting + waiting);
    for (int j = 0; j < 3; j++) {
        Item out = r->out[j], in = r->in[j];
        if (out.good)
            p->goods[out.good].made += out.rate * 256 * percent / 100000;
        /* Feed on these farms is optional. Do not treat it as a shortage. */
        if (in.good && id != 820 && id != 827)
            p->goods[in.good].used += in.rate * 256 * percent / 100000;
    }
}
static void survey_line(TownPlan *p, void *job, u32 id) {
    FlowRates r;
    if (!ptr(job, 0) || (((u8 *)job)[16] & 0x30) || !planned_rates(id, &r))
        return;
    /* Same recent production history as the efficiency panel. Soil and
       coops use dedicated counters rather than the stock workshop word. */
    u32 percent = 0;
    if (control(job, 0x190, 0)) {
        if (is_coop(id))
            percent = coop_efficiency(job);
        else if (id == 1054 || id == 1056)
            percent = smaller(100, word(job, 0x30));
        else {
            u32 actual = control(job, 0x130, r.out[0].good);
            percent = 100 * smaller(actual, line_cost[id].output) / line_cost[id].output;
        }
    }
    count_line(p, id, &r, percent, word(job, 0x2a) ? 0 : word(job, 0x28));
}
static u32 projected_gap(const TownPlan *p, void *city, u32 g) {
    const FlowBalance *b = p->goods + g;
    u32 need = b->keep + HORIZON * b->used;
    u32 supply = *stock(city, g) + HORIZON * b->made;
    return need - smaller(need, supply);
}
static void plan_needs(TownPlan *p, void *city, u32 mask, const SupplyPlan *supply) {
    if (mask & BIT(4)) {
        p->goods[SALT].keep = 2*256;
        p->goods[33].keep = 3*256;
        p->goods[27].keep = 2*256;
        p->goods[CARROTS].keep = 512 - smaller(512, *stock(city, ONIONS) + *stock(city, CABBAGE));
        p->goods[SMOKED_MEAT].keep = 512 - smaller(512, *stock(city, SALTED_FISH) + *stock(city, CHEESE_WHEEL));
    }
    if (mask & BIT(6)) {
        p->goods[30].keep = 512 - smaller(512, *stock(city, SPICES));
        p->goods[NAILS].keep += 256 * smaller(8, supply->residents / 30);
    }
    if (mask & BIT(8))
        p->goods[BOOKS].keep = 3 * 256;
    if (mask & BIT(11))
        for (u32 j = 0; j < EXTRA_COUNT; j++)
            p->goods[extras[j]].keep += 2 * 256 * upgrade_extra(2, extras[j]);
    /* Follow the actual recipe backwards. Limit to four steps and take
       maxima so repeated visits cannot compound a shared ingredient. */
    for (int pass = 0; pass < 4; ++pass) {
        for (u32 i = 0; i < INDUSTRIES; ++i) {
            const Industry *line = industries + i;
            u32 g = line->result;
            if (!(mask & BIT(line->gate)) || !projected_gap(p, city, g) || p->goods[g].waiting >= 256)
                continue;
            FlowRates r;
            if (!planned_rates(line->id, &r))
                continue;
            for (int j = 0; j < 3; ++j) {
                u32 in = r.in[j].good;
                if (!in)
                    continue;
                u32 start = j == 0 ? line->minimum : j == 1 ? line->second : 1;
                u32 need = smaller(40*256, 256 * r.in[j].rate * 3 / 1000);
                if (need < 256 * start)
                    need = 256 * start;
                if (p->goods[in].keep < need)
                    p->goods[in].keep = (u16)need;
            }
        }
    }
}
/* Opportunity cost of an ingredient uses the town's export tariff.
   For an imported input use its bid instead. Unknown prices never mean
   free inputs. Costs cover operation, not a fictional free delivery. */
static u32 input_price(const TownPlan *p, void *city, u32 good) {
    const Quote *offer = standing_order(city, 1, good);
    if (offer)
        return offer->price;
    const Quote *bid = standing_order(city, 0, good);
    if (bid && !p->goods[good].made)
        return bid->price;
    if (*stock(city, good) < 256 && !p->goods[good].made)
        for (u32 j = 0; j < REQUESTS; ++j)
            if (relief[j].g == good)
                return relief[j].price;
    for (u32 j = 0; j < OFFERS; ++j)
        if (goods_for_sale[j].g == good)
            return goods_for_sale[j].price;
    return 0;
}
static u32 unit_cost(const TownPlan *p, void *city, u32 id) {
    FlowRates r;
    if (!planned_rates(id, &r) || line_cost[id].upkeep <= 0)
        return 0;
    u32 cost = 1000 * line_cost[id].upkeep;
    for (u32 j = 0; j < 3; j++) {
        if (!r.in[j].good)
            continue;
        u32 price = input_price(p, city, r.in[j].good);
        if (!price)
            return 0;
        cost += r.in[j].rate * price;
    }
    return (cost + r.out[0].rate - 1) / r.out[0].rate;
}
static u32 planned_workshop(const TownPlan *p, void *city, u32 mask, u32 built, u32 turn) {
    u32 best = 0, score = 0;
    for (u32 i = 0; i < INDUSTRIES; i++) {
        u32 j = (turn + i) % INDUSTRIES;
        const Industry *line = &industries[j];
        u32 id = line->id, g = line->result, gap = projected_gap(p, city, g);
        if (!gap || (built & BIT(j)) || p->goods[g].waiting >= 256 ||
            !can_supply_line(city, mask, line, 0))
            continue;
        u32 value = smaller(12, (gap+255)/256) + (!*stock(city, g) ? 6 : 0);
        if (g == SMOKED_MEAT || g == SALT || g == 30 || g == 27 || g == 33)
            value += 6;
        u32 cost = unit_cost(p, city, id);
        const Quote *bid = standing_order(city, 0, g);
        if (cost && bid) {
            /* A quote is not a delivery. Reconsider even an expensive
               local line when the town has run out. */
            if (cost > bid->price && *stock(city, g) >= 256)
                continue;
            if (cost < bid->price)
                value += 4;
        } else {
            for (u32 k = 0; cost && k < REQUESTS; k++)
                if (relief[k].g == g && cost < relief[k].price)
                    value += 4;
        }
        if (value > score) {
            score = value;
            best = id;
        }
    }
    return best;
}
static u32 forecast_bid(const TownPlan *p, void *city, u32 mask, u32 normal) {
    if (normal == 1 || normal == 2 || !(mask & BIT(4)))
        return normal;
    u32 best = 0, score = 0;
    for (u32 j = 0; j < REQUESTS; j++) {
        u32 g = relief[j].g;
        /* Respect the same progression gates as the rotating bids. */
        u32 gate = g == FURNITURE ? 11 : g == BOOKS ? 8 :
                   g == CUT_STONE || g == GLASS || g == SAND || g == QUARRIED_STONE ? 7 :
                   g == CLAY || g == NAILS || g == BARRELS || g == 30 ? 6 :
                   g == PLANKS ? 5 : g == SUGAR ? 12 : g == 17 ? 10 : 4;
        if (!(mask & BIT(gate)) || g == FISH || g == POTATO || g == SPIRITS || g == SPICES ||
            *stock(city, g) >= 256u * relief[j].tons || p->goods[g].waiting >= 256)
            continue;
        u32 gap = projected_gap(p, city, g);
        if (!gap || standing_order(city, 1, g))
            continue;
        u32 value = smaller(10, (gap+255)/256) + (!*stock(city, g) ? 6 : 0);
        for (u32 k = 0; k < INDUSTRIES; ++k)
            if (industries[k].result == g) {
                u32 cost = unit_cost(p, city, industries[k].id);
                if (cost && cost <= relief[j].price &&
                    (p->goods[g].made || p->priority == industries[k].id))
                    value = *stock(city, g) >= 256 + 2*p->goods[g].used ? 0 : value/3;
                break;
            }
        if (value > score) {
            score = value;
            best = j+1;
        }
    }
    return best ? best : normal;
}

/* Apply the normal full-bin rules to the first line. Pause redundant
   capacity early only if the other workshops can cover consumption. */
static void schedule_lines(const TownPlan *p, void *city) {
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    u32 seen = 0;
    for (; first != end; first++) {
        void *job = *first;
        if (!job || ptr(job, 0x18) != city || !ptr(job, 0x20))
            continue;
        u32 id = producer_id(job);
        int wanted = production_shift(city, id);
        u32 bit = has_industry(id);
        if (bit && id != 1054 && id != 1043 && id != 1040) {
            u32 g = bills[id].product;
            const FlowBalance *b = p->goods + g;
            if (projected_gap(p, city, g) && b->waiting < 256)
                wanted = 1;
            else if ((seen & bit) && b->made > b->used &&
                     *stock(city, g) >= b->keep + 4*256 + 3*b->used)
                wanted = 0;
            else if (line_cost[id].upkeep > 0 && b->waiting >= 3*256 && *stock(city, g) < 256)
                wanted = -1;
            seen |= bit;
        }
        apply_shift(city, job, wanted);
    }
}

/* Inspect a rotating batch. Improve one tile, paid through the standard
   build command, and re-read the world next pass. A stockpile in the
   warehouse is not a reason to accelerate a redundant delivery. */
static int pave_freight(const TownPlan *p, void *city, u32 seat, u32 mask, int cash, u32 turn) {
    if (!(mask & BIT(5)) || cash < (int)p->reserve + (p->margin ? 1000 : 2000) ||
        *stock(city, TOOLS) < 6*256 ||
        basic_food(city) < staple_reserve(city))
        return 0;
    void **first = ptr(city, 0x2e0), **end = ptr(city, 0x2e8);
    if (!first || first == end || !town_list(first, end, 8192))
        return 0;
    void *island = ptr(city, 0x20);
    u32 count = (u32)(end-first), score = 0;
    Site best = {0};
    for (u32 j = 0; j < smaller(count, 12); ++j) {
        void *job = first[(turn/3 + j) % count];
        if (!job || ptr(job, 0x18) != city || !ptr(job, 0x20) ||
            (((u8 *)job)[16] & 0x30) || word(job, 0x2a) || word(job, 0x28) < 2*256)
            continue;
        u32 id = producer_id(job);
        FlowRates r;
        if (!planned_rates(id, &r))
            continue;
        u32 g = r.out[0].good;
        if (*stock(city, g) + 256 > capacity(city) ||
            (*stock(city, g) >= 5*256 && !projected_gap(p, city, g)))
            continue;
        Lot lot = lot_for(id, ((u8 *)job)[16]);
        CartRoute route;
        if (trace_street(island, word(job, 10), word(job, 12), lot.width, lot.height, 0, 1, &route) != 1 ||
            route.distance < 5 || !route.pave)
            continue;
        u32 value = smaller(20, route.distance) + word(job, 0x28)/256 +
                    (projected_gap(p, city, g) ? 10 : 0);
        if (value <= score)
            continue;
        Site tile = {2500, (u16)route.dirt_x, (u16)route.dirt_y, 0, 0};
        if (valid_site(city, &tile)) {
            score = value;
            best = tile;
        }
    }
    if (!score)
        return 0;
    ((Method)ptr(ptr(city, 0), 0x160))(city, (uptr)&best, seat, 0);
    return 1;
}
