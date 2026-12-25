#pragma once

/* Porters use the stock WalkWare, TakeWare and WalkHomeProd jobs. A bin
   changes only when the worker reaches the source or returns home. */
static const u8 drinks[] = {SPIRITS, BEER, RUM};
enum { DRINK_LIMIT = 20 * 256, STRAW_LIMIT = 3 * 256 };
static u16 *drink_bin(void *job, u32 good) {
    u16 *bins = (u16 *)((u8 *)job + 0x28);
    return good == SPIRITS ? bins : good == BEER ? bins + 2 : good == RUM ? bins + 3 : 0;
}
EXPORT u32 tavern_input(void *job, u32 g) {
    u16 *bin = drink_bin(job, g ? g : SPIRITS);
    return bin ? *bin : 0;
}
EXPORT u32 tavern_stock(void *job, u32 g) {
    if (g && g != TAVERN)
        return tavern_input(job, g);
    return tavern_input(job, SPIRITS) + tavern_input(job, BEER) + tavern_input(job, RUM);
}
static u32 drink_order(void *job, u32 mask) {
    void *city = ptr(job, 0x18);
    u32 least = DRINK_LIMIT, selected = 0;
    for (u32 i = 0; i < 3; i++) {
        u32 g = drinks[i], held = tavern_input(job, g);
        if ((i == 1 && !(mask & BIT(10))) || (i == 2 && !(mask & BIT(12))))
            continue;
        if (held < least && (held < 256 || held < word(job, 0x2a) / 2) && *stock(city, g) >= 256) {
            selected = g;
            least = held;
        }
    }
    return selected;
}
static int warehouse(void *job, void *source) {
    return source && ptr(job, 0x18) && (void *)call(source, 0x38, 0) == ptr(job, 0x18) &&
           control(source, 0x148, 0) == 0x8e;
}
static int select_load(u32 good, u32 *out) {
    if (!good)
        return -1;
    if (out)
        *out = good;
    return 128;
}
EXPORT int tavern_source(void *job, void *source, u32 *out) {
    return warehouse(job, source) ? select_load(drink_order(job, unlock_mask(job)), out) : -1;
}
static int want_straw(void *job) {
    /* Grain is indispensable. Never delay a grain run to fetch bedding. */
    return word(job, 0x2c) >= 256 && straw_bin(job) < 128 && ptr(job, 0x18);
}
static int straw_source(void *job, void *source) {
    if (!source || (void *)call(source, 0x38, 0) != ptr(job, 0x18))
        return 0;
    u32 product = control(source, 0x148, 0);
    if (product == 0x8e)
        return *stock(ptr(job, 0x18), STRAW) >= 256;
    return product == GRAIN && producer_id(source) == 811 && offer_lots(source, 811, STRAW);
}
static int check_straw(void *job) {
    /* Limit searches when there is no straw nearby. Ordinary grain
       dispatch is independent and can also pick up available straw. */
    return want_straw(job) && (word(job, 0x30) & 63) % 10 == 0;
}
static Method workshop_method(void *job, u32 rva) {
    return (Method)((uptr)ptr(job, 0) - 0xf6df8 + rva);
}
/* The archive parser accepts only stock ingredients. Keep its two
   ordinary local bins and real production job, but carry the actual ID
   all the way from source selection through the return trip. */
typedef struct {
    u8 first, second, ratio;
} Supply;
static Supply supply_for(u32 id) {
    switch (id) {
    case 1049: return (Supply){PLANKS, NAILS, 4};
    case 1013: return (Supply){SUGAR, BARRELS, 8};
    case 1050: return (Supply){TALLOW, 16, 4};
    case 1055: return (Supply){CLAY, CHARCOAL, 4};
    case 1057: return (Supply){QUARRIED_STONE, 0, 1};
    case 1058: return (Supply){SAND, CHARCOAL, 2};
    case 1059: return (Supply){PLANKS, NAILS, 4};
    case 1053: return (Supply){PAPER, CHARCOAL, 8};
    default: return (Supply){0};
    }
}
static u32 industrial_slot(u32 id, u32 good) {
    if (good && good == third_input(id))
        return 0x36;
    Supply s = supply_for(id);
    return !good ? 0 : good == s.first ? 0x2c : good == s.second ? 0x2e : 0;
}
static int supplies(void *city, void *source, u32 product, u32 good) {
    if (product == 0x8e)
        return *stock(city, good) >= 256;
    if (good >= PLANKS) {
        if (prepared_good(producer_id(source)) != good && !(good == SAND && producer_id(source) == 1054))
            return 0;
    } else if (good == TALLOW) {
        if (product != BEEF || producer_id(source) != 1018)
            return 0;
    } else if (product != good || prepared_good(producer_id(source)))
        return 0;
    return control(source, 0x150, good) >= 256;
}
static int industrial_source(void *job, Supply s, void *source, u32 *out) {
    void *city = ptr(job, 0x18);
    if (!city || !source || (void *)call(source, 0x38, 0) != city)
        return -1;
    u32 product = control(source, 0x148, 0);
    u32 a = s.first, b = s.second;
    u32 first = word(job, 0x2c), second = word(job, 0x2e);
    /* Compare remaining production time, giving the scarcer input
       priority. A warehouse can supply either item. */
    int prefer_b = first > second * s.ratio;
    for (int pass = 0; pass < 2; pass++) {
        u32 good = (prefer_b ^ pass) ? b : a;
        if (!good || (good == a ? first >= 3 * 256 : second >= 256))
            continue;
        if (supplies(city, source, product, good))
            return select_load(good, out);
    }
    return -1;
}
static int reserve_staples(void *city, u32 id);
EXPORT int workshop_source(void *job, void *source, u32 *out) {
    u32 id = producer_id(job);
    if (output_satisfied(job, id))
        return -1;
    if ((id == 1042 || id == 1044 || id == 1046) && reserve_staples(ptr(job, 0x18), id))
        return -1;
    Supply s = supply_for(id);
    if (third_input(id) && !word(job, 0x36) && source && ptr(job, 0x18) &&
        (void *)call(source, 0x38, 0) == ptr(job, 0x18) &&
        supplies(ptr(job, 0x18), source, control(source, 0x148, 0), third_input(id)))
        return select_load(third_input(id), out);
    if (s.first)
        return industrial_source(job, s, source, out);
    if (is_coop(id) && want_straw(job) && straw_source(job, source))
        return select_load(STRAW, out);
    return (int)workshop_method(job, 0x84110)(job, (uptr)source, (uptr)out, 0);
}
static void *load_slot(void *job, u32 offset, u32 good) {
    for (u32 i = 0; i < 2; i++) {
        void *worker = ptr(job, offset + i * 8);
        if (!worker)
            continue;
        void *cargo = (void *)call(worker, 0x110, 0);
        if (cargo && control(cargo, 8, 0) == good && control(cargo, 0x10, 0))
            return cargo;
    }
    return 0;
}
static void unload(void *job, u32 offset, u32 good, u32 amount) {
    void *cargo = load_slot(job, offset, good);
    if (cargo && control(cargo, 0x10, 0) == amount)
        call(cargo, 0x28, 0);
}
EXPORT u32 workshop_deliver(void *job, u32 good, u32 amount) {
    u32 id = producer_id(job);
    if (id == 1054 || id == 1056)
        return 0;
    if (supply_for(id).first || (third_input(id) && good == third_input(id))) {
        u32 slot = industrial_slot(id, good);
        if (!slot || amount > (slot == 0x36 ? 256u : 65535u) - word(job, slot))
            return 0;
        *(u16 *)((u8 *)job + slot) += (u16)amount;
        unload(job, 0x38, good, amount);
        return amount;
    }
    if (good >= PLANKS || good == TALLOW)
        return 0;
    if (good != STRAW)
        return (u32)workshop_method(job, 0x778b0)(job, good, amount, 0);
    if (!is_coop(id))
        return 0;
    u32 add = smaller(amount, STRAW_LIMIT - smaller(STRAW_LIMIT, straw_bin(job)));
    *(u16 *)((u8 *)job + 0x30) += (u16)(add << 6);
    unload(job, 0x38, good, add);
    return add;
}
EXPORT u32 tavern_deliver(void *job, u32 g, u32 n) {
    u16 *bin = drink_bin(job, g);
    if (!bin)
        return 0;
    u32 add = smaller(n, DRINK_LIMIT - smaller(*bin, DRINK_LIMIT));
    *bin += (u16)add;
    unload(job, 0x30, g, add);
    return add;
}
EXPORT u32 collect_load(void *source, u32 good, u32 amount, void *worker) {
    Method take = (Method)ptr(ptr(source, 0), 0x158);
    if ((good==CATTLE || good==FRESH_MILK) && take==(Method)farm_pickup) {
        u32 id=producer_id(source);
        u32 picked=(u32)take(source,good,amount,0);
        if (picked && (id==820 || id==827)) {
            void *hub=(void *)call(worker,0x40,0);
            if (hub && warehouse(source,hub))
                supply_herd(source,id,ptr(source,0x18));
        }
        return picked;
    }
    if (good != BEER && good != RUM && good != STRAW && good != SPIRITS &&
        good < PLANKS && good != TALLOW && good != 33)
        return (u32)take(source, good, amount, 0);
    void *job = (void *)call(worker, 0x40, 0);
    if (!job)
        return 0;
    void *handler = ptr(ptr(job, 0), 0x188);
    if (handler == (void *)workshop_deliver &&
        (good >= PLANKS || good == TALLOW || (good == 33 && third_input(producer_id(job)) == 33))) {
        u32 slot = industrial_slot(producer_id(job), good);
        if (!slot || (slot == 0x36 && word(job, slot)))
            return 0;
        if (slot == 0x36)
            amount = smaller(256, amount);
        if (!warehouse(job, source))
            return (u32)take(source, good, amount, 0);
    } else if (good == STRAW && handler == (void *)workshop_deliver && is_coop(producer_id(job))) {
        if (!straw_source(job, source))
            return 0;
        amount = smaller(amount, STRAW_LIMIT - smaller(STRAW_LIMIT, straw_bin(job)));
        if (!warehouse(job, source))
            return (u32)take(source, good, amount, 0);
    } else if (handler == (void *)tavern_deliver) {
        if (!drink_bin(job, good) || !warehouse(job, source))
            return 0;
        amount = smaller(amount, DRINK_LIMIT - smaller(DRINK_LIMIT, tavern_input(job, good)));
    } else {
        /* This shared worker job also serves warehouse carts. The
           producer has its own reservation and withdrawal methods. */
        return (u32)take(source, good, amount, 0);
    }
    void *city = ptr(job, 0x18);
    return (u32)((Method)ptr(ptr(city, 0), 0x110))(city, good, amount, 0);
}
EXPORT int tavern_tick(u8 *job, u32 now) {
    if ((u16)(now - word(job, 0xe)) < 5000)
        return 0;
    *(u16 *)(job + 0xe) += 5000;
    *(u16 *)(job + 0x2a) = (u16)(word(job, 0x2a) * 31 / 32);
    void *def = ptr(job, 0x20);
    if (!def || !ptr(job, 0x18) || (job[0x10] & 0x30) || ptr(job, 0x30) || ptr(job, 0x38))
        return 0;
    u32 good = drink_order(job, unlock_mask(job));
    if (good && call(def, 0x178, 0)) {
        Method hire = (Method)((uptr)ptr(job, 0) - 0xf9a28 + 0x84500);
        void *porter = (void *)hire(job, 0x33, call(def, 0x170, 0), now);
        if (porter) {
            void *cargo = (void *)call(porter, 0x110, 0);
            if (cargo)
                call(cargo, 0, good);
        }
    }
    return 0;
}

/* Pioneers prefer spirits. Settlers share spirits and beer. Citizens
   and wealthier customers favour all three. Split a request among the
   available drinks, with substitution if a cask runs dry. */
static u32 serve_round(void *job, u32 request, u32 tier) {
    u32 first = smaller(tier, 2), left = request;
    for (u32 pass = 0; pass < 2 && left; pass++) {
        for (u32 i = 0; i < 3 && left; i++) {
            u32 index = (first + 3 - i) % 3;
            if (!pass && i > first)
                break;
            u16 *bin = drink_bin(job, drinks[index]);
            u32 need = pass ? left : (left + first - i) / (first + 1 - i);
            u32 sold = smaller(*bin, need);
            *bin -= sold;
            left -= sold;
        }
    }
    return request - left;
}
EXPORT u32 tavern_serve(void *job, u32 good, u32 request, u32 tier) {
    (void)good;
    u32 sold = serve_round(job, request, tier);
    if (sold) {
        *(u16 *)((u8 *)job + 0x2a) += (u16)sold;
        void *city = ptr(job, 0x18);
        /* City accounting sells the tavern service at its posted price.
           No retail statistics array is indexed by a cargo ID above 55. */
        typedef iptr (*Sale)(void *, u32, u32, u32, u32);
        ((Sale)ptr(ptr(city, 0), 0x118))(city, SPIRITS, sold, tier, 0);
    }
    return sold;
}
EXPORT void tavern_save(void *job, u16 *record) {
    record[0] = 0x504c;
    for (u32 i = 0; i < 3; i++) {
        void *cargo = load_slot(job, 0x30, drinks[i]);
        u32 n = tavern_input(job, drinks[i]) + (cargo ? control(cargo, 0x10, 0) : 0);
        record[i + 1] = (u16)smaller(DRINK_LIMIT, n);
    }
    record[4] = word(job, 0x2a);
}
EXPORT void tavern_load(void *job, const u16 *record) {
    for (u32 i = 0; i < 3; i++)
        *drink_bin(job, drinks[i]) =
            !i || record[0] == 0x504c ? (u16)smaller(record[i + 1], DRINK_LIMIT) : 0;
    *(u16 *)((u8 *)job + 0x2a) = record[4];
}
/* Production porters are transient. Snapshot only picked-up freight.
   WalkHomeProd clears that cargo after hand-in, preventing duplication. */
EXPORT void save_workshop(void *job, u16 *record) {
    record[0] = ((u8 *)job)[0x35] | ((u16)((u8 *)job)[0x34] << 8);
    record[1] = word(job, 0x28);
    record[2] = word(job, 0x2c);
    record[3] = word(job, 0x2e);
    record[4] = word(job, 0x30);
    u32 id = producer_id(job);
    if (supply_for(id).first || third_input(id)) {
        u32 barrels = third_input(id) ? word(job, 0x36) : 0;
        for (u32 i = 0; i < 2; i++) {
            void *worker = ptr(job, 0x38 + 8 * i);
            void *cargo = worker ? (void *)call(worker, 0x110, 0) : 0;
            u32 slot = cargo ? industrial_slot(id, control(cargo, 8, 0)) : 0;
            if (slot == 0x36)
                barrels += control(cargo, 0x10, 0);
            else if (slot)
                record[2 + (slot - 0x2c) / 2] += (u16)control(cargo, 0x10, 0);
        }
        /* The three normal bins are each below 32 t. Keep all nine
           bits of the one-ton barrel reserve in their unused high bits. */
        if (barrels) {
            record[0] |= 128;
            for (u32 j = 0; j < 3; j++)
                record[j + 1] |= (u16)(((barrels >> (3 * j)) & 7) << 13);
        }
        return;
    }
    if (!is_coop(id))
        return;
    void *cargo = load_slot(job, 0x38, STRAW);
    if (cargo) {
        u32 n = smaller(STRAW_LIMIT, straw_bin(job) + control(cargo, 0x10, 0));
        record[4] = (u16)((n << 6) | (record[4] & 63));
    }
}
#ifdef _WIN32
__asm__(".text\n.globl gather,snapshot,save_phase\n"
        "gather:\nmovq %rsi,%r9\njmp collect_load\n"
        "save_phase:\nmovq %r9,0x30(%rsp)\njmp save_workshop\n"
        "snapshot:\nmovq %r9,0x30(%rsp)\njmp tavern_save\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:gather -export:snapshot "
        "-export:save_phase\"\n.text\n");
#endif
