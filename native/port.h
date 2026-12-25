#pragma once
/* Last settlement's bill for town accounts. Recalculated before use in
   each settlement, so the four bytes after Campaign need no save data. */
static inline u32 *last_avenue_cost(void *city) { return (u32 *)((u8 *)city + 0x339c); }
/* WAREN records 29..54 each have 24 free bits. Three five-bit values
   and a seven-bit good ID plus two departure bits fit beside the original stock fraction. */
enum { KEEP, REFILL, MAKE, DEPART, PORT_SLOTS = 26, SET_PORT = 0x72 };
enum { FREE_SAIL, ESCORT, ANCHOR };
/* WAREN 55 saves the cumulative gold paid for building placement. */
static inline u32 *building_payments(void *city) { return (u32 *)((u8 *)city + 0x3388); }
static const u16 steps[] = {0,1,2,3,4,5,6,7,8,9,10,11,12,15,20,25,
                            30,35,40,45,50,60,70,80,90,100,120,150,200,250,350,500};
static inline u32 *port_rules(void *city) { return (u32 *)((u8 *)city + 0x3320); }
static inline u32 *port_rule(void *city, u32 good, int create) {
    u32 *first = 0, *rules = port_rules(city);
    for (u32 i = 0; i < PORT_SLOTS; i++) {
        if ((rules[i] & 127) == good)
            return rules + i;
        if (!rules[i] && !first)
            first = rules + i;
    }
    return create ? first : 0;
}
static inline u32 port_code(u32 rule, u32 kind) { return (rule >> (7 + 5 * kind)) & (kind == DEPART ? 3 : 31); }
static inline u32 port_limit(void *city, u32 good, u32 kind) {
    const u32 *r = port_rule(city, good, 0);
    return r ? steps[port_code(*r, kind)] * 256u : 0;
}
static inline int selectable_good(u32 g) {
    return (g && g <= BEEF && g != 5 && g != 6) ||
           (g >= FRESH_MILK && valid_cargo_id(g));
}
