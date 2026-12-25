#pragma once
#include "food_stands.h"
#include "shopping.h"

/* Group selection maps native retail goods 26..40 onto bits 0..14.
   The four village counters each get a separate bit. Town, Grand and
   Aristocrats' markets share one bit. These keys are only used by the
   selection code, never by the shopping, inventory or save handlers. */
EXPORT u32 retail_selection(void *def) {
    u32 kind = counter_kind(def);
    if (kind >= RETAIL_KINDS)
        return control(def, 0x160, 0);
    return 41 + (kind < FOOD_COUNTERS ? kind : FOOD_COUNTERS);
}

/* Native shopping has three distinct stages. A route asks for a candidate
   (many times), the stand sells to the shopper, then WalkHomeZivilist
   hands the contents of up to three slots to the house. */
static inline u32 dish_index(u32 g) {
    for (u32 j = 0; j < DISHES; j++)
        if (recipes[j].ingredient == g)
            return j;
    return DISHES;
}
static inline u32 servings(const void *h) { return (word(h, 0x50) + 511u) / 512; }
static inline int can_shop(Diet d, u32 j) {
    return d.target && d.rating >= 90 && d.tier >= recipes[j].tier && !(d.dishes & BIT(j));
}
static void age_meals(u8 *h) {
    u32 state = history(h), count = meals(state);
    /* Fixed point decay as for raw food. Spread rounding over the
       household clock, including occasional removal of the final unit. */
    u32 phase = (word(h, 0xe) >> 2) & 127;
    if (phase < count)
        *(u32 *)(h + 0x74) = state - 4;
}
static void age_deliveries(u8 *h) {
    u32 state = history(h), out = state & STARTER;
    if (meal_record(state))
        out |= state & 511;
    for (u32 j = 0; j < DISHES; j++) {
        u32 n = life(state, j);
        if (meal_record(state) && recipes[j].life == 2 && (word(h, 0xe) & BATCH_PERIOD))
            n++;
        if (n)
            out |= delivery_bits(state, n - 1, j);
    }
    *(u32 *)(h + 0x74) = out;
}

EXPORT u32 home_receipt(u8 *h, u32 g, u32 amount) {
    u32 j = dish_index(g);
    if (j == DISHES) {
        u32 received = (u32)original(h, 0x88aa0)(h, g, amount, 0);
        if (received && staple(g))
            shopping_event(h, g, HOME_DELIVERY);
        return received;
    }
    const u8 *needs = ptr(h, 0x48);
    u32 state = history(h);
    if (!needs || !amount || needs[0] < recipes[j].tier || !servings(h) ||
        (amount < MEAL_UNIT && life(state, j)))
        return 0;
    /* A population change on the way home must not give a short delivery
       the lifetime of a complete order. */
    u32 target = servings(h);
    u32 cycles = (smaller(amount, target) * recipes[j].life + target - 1) / target;
    if (amount >= MEAL_UNIT) {
        u32 count = smaller(MAX_MEALS, meals(state) + amount / MEAL_UNIT);
        u32 packed = (state & STARTER) | (count << 2) | 3;
        for (u32 k = 0; k < DISHES; k++)
            if (k != j)
                packed |= delivery_bits(packed, life(state, k), k);
        state = packed;
    }
    *(u32 *)(h + 0x74) = state | delivery_bits(state, cycles, j);
    shopping_event(h, g, HOME_DELIVERY);
    return amount;
}

static void record_sale(void *city, u32 good, u32 amount) {
    for (u32 i = 0; i < PERISHABLE; i++)
        if (perishable[i].good == good) {
            u16 *n = &accounts(city)->current[i];
            *n = (u16)smaller(65535, *n + amount);
            break;
        }
}
/* Native building commands include the desired state. Replaying a
   command or receiving a delayed click cannot invert the selection. */
static void save_switches(void *job, u32 bits) {
    *(u16 *)((u8 *)job + 0x2e) = (u16)bits;
    u8 *tail = (u8 *)job + 0x2d;
    *tail = (*tail & 15) | ((bits >> 12) & 240);
}
EXPORT int can_set_offer(void *job, u32 action, u32 value) {
    u32 kind = market_kind(job), flag = kind < FOOD_COUNTERS ? 16 : 32;
    return action == SET_OFFER && value < 2 * flag && (value & (flag - 1)) < offer_count(kind);
}
EXPORT int set_offer(void *job, u32 action, u32 value) {
    if (!can_set_offer(job, action, value))
        return 0;
    u32 flag = market_kind(job) < FOOD_COUNTERS ? 16 : 32;
    u32 bit = BIT(value & (flag - 1));
    save_switches(job, (blocked_sales(job) & ~bit) | ((value & flag) ? bit : 0));
    return 1;
}

/* Small stands use their original two-byte format. Covered markets
   use 20 offer switches plus a pause bit, in three bytes. */
typedef iptr (*StandRead)(void *, void *, uptr, u32, u32 *);
EXPORT iptr read_counter(void *job, void *stream, uptr ctx, u32 size, u32 *used) {
    u32 kind = market_kind(job), bytes = kind < FOOD_COUNTERS ? 2 : 3;
    if (kind >= RETAIL_KINDS || (size == 1 && bytes == 2))
        return ((StandRead)((uptr)ptr(job, 0) - 0xf8b60 + 0x811b0))(job, stream, ctx, size, used);
    u32 bits = 0, pause = bytes == 2 ? 1024 : BIT(20);
    *used = 0;
    if (size != bytes)
        return 0;
    ((Method)ptr(ptr(stream, 0), 8))(stream, (uptr)&bits, bytes, (uptr)used);
    if (*used != bytes)
        return 0;
    if (bits & pause)
        for (u32 j = 0; j < 2; j++)
            ((Method)ptr(ptr(job, 0), 0x198))(job, control(job, 0x148, j), 0, 0);
    save_switches(job, bits & (pause - 1));
    return 1;
}
EXPORT iptr write_counter(void *job, void *stream, uptr ctx, uptr written) {
    u32 kind = market_kind(job);
    if (kind >= RETAIL_KINDS)
        return ((Method)((uptr)ptr(job, 0) - 0xf8b60 + 0x81280))(job, (uptr)stream, ctx, written);
    u32 bytes = kind < FOOD_COUNTERS ? 2 : 3, pause = bytes == 2 ? 1024 : BIT(20);
    u32 bits = (blocked_sales(job) & (pause - 1)) | (control(job, 0x190, 142) ? 0 : pause);
    ((Method)ptr(ptr(stream, 0), 0))(stream, (uptr)&bits, bytes, written);
    return 1;
}
EXPORT u32 stand_available(void *stand, u32 g) {
    void *city = ptr(stand, 0x18);
    if (!city)
        return 0;
    u32 kind = market_kind(stand);
    if (kind < RETAIL_KINDS) {
        if (!listed(stand, kind, g) || !control(stand, 0x190, 142))
            return 0;
        return dish_index(g) == DISHES ? *stock(city, g) : surplus(city, g);
    }
    if (g == LAMP_FUEL)
        return *stock(city, LAMP_FUEL) + *stock(city, CANDLES);
    return g < ONIONS ? control(city, 0x100, g) : 0;
}
EXPORT u32 stand_sale(void *stand, u32 g, u32 amount, u32 tier) {
    void *city = ptr(stand, 0x18);
    if (!city || !amount)
        return 0;
    u32 kind = market_kind(stand), j = dish_index(g);
    if (kind < RETAIL_KINDS) {
        if ((j < DISHES && tier < recipes[j].tier) || (g == BEEF && tier < 1) ||
            (g == BREAD && tier < 2))
            return 0;
        u32 available = stand_available(stand, g);
        if (!available || (j < DISHES && available < amount)) {
            if (counter_quote(kind, g))
                shopping_event(stand, g, SHORT_ORDER);
            return 0;
        }
        u32 sold = smaller(65535, smaller(available, amount));
        shopping_event(stand, g, sold == amount ? FILLED_ORDER : SHORT_ORDER);
        consume(city, g, sold);
        accounts(city)->revenue += counter_receipt(kind, g, (u16)sold);
        record_sale(city, g, sold);
        return sold;
    }
    /* Village counters (including 3311) still advertise the original
       NAHRUNG slot. Keep the native shopper, switch, withdrawal and price.
       Only Plus food stands are allowed to substitute other staples. */
    if (g == FISH && producer_id(stand) >= 3000 && producer_id(stand) < 4000 &&
        control(stand, 0x148, 0) == FISH && control(stand, 0x190, g)) {
        typedef iptr (*VillageSale)(void *, u32, u32, u32, u32);
        VillageSale sell = (VillageSale)ptr(ptr(city, 0), 0x118);
        u32 sold = (u32)sell(city, g, amount, tier, 1);
        if (sold)
            record_sale(city, g, sold);
        return sold;
    }
    if (g >= ONIONS || j != DISHES || staple(g) || g == SALT)
        return 0;
    typedef iptr (*Sale)(void *, u32, u32, u32, u32);
    Sale sell = (Sale)ptr(ptr(city, 0), 0x118);
    if (g == LAMP_FUEL) {
        /* Lighting is a single household need. The oil stand can fill
           the shortfall with candles and charges once for the combined lot. */
        if (!control(stand, 0x190, g))
            return 0;
        u32 oil = smaller(amount, *stock(city, g));
        u32 candles = smaller(amount - oil, *stock(city, CANDLES));
        consume(city, CANDLES, candles);
        consume(city, g, oil);
        return (u32)sell(city, g, oil + candles, tier, 0);
    }
    return (u32)sell(city, g, amount, tier, 1);
}
