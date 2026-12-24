#pragma once
/* Compare goods by identifier. The promotion table belongs to the next
   rank, while the history and its rates belong to the current rank. */
static int factor(const u8 *table, u32 column, u32 satisfaction) {
    return (signed char)table[0xcf + column * 21 + (satisfaction + 4) / 8];
}
static int assess_home(void *house, u32 mask, int promotion) {
    const u8 *current = ptr(house, 0x48);
    u32 residents = word(house, 0x52);
    if (!current || !residents || current[0] > 4 || current[2] > 16 ||
        (promotion && (current[0] == 4 || (current[1] & 1))))
        return 0;
    const u8 *target = current + (promotion ? 0x120 : 0);
    u32 goods = target[0xcc], count = target[0xcd];
    if (goods > count || count > 16)
        return 0;
    u32 sum = 0, items = 0, services = 160;
    for (u32 j = 0; j < count; ++j) {
        const u8 *entry = target + 0x64 + j * 4;
        u32 good = entry[0];
        if (!entry[1] || good >= 96 || good == GAME || good == BREAD || good == FISH ||
            good == POTATO || good == BEEF)
            continue;
        u32 i = current[3 + good], value = 0;
        if (i < current[2] && current[0x64 + 4*i] == good) {
            u32 cost = residents * word(current, 0x66 + i * 4);
            if (cost)
                value = 1536u * word(house, 0x54 + i * 2) / cost;
        }
        if (j >= goods)
            services = smaller(services, smaller(value, promotion ? 128 : 160));
        if (j < goods || good == TAVERN) {
            sum += smaller(value, 128);
            ++items;
        }
    }
    int food = factor(target, 0, evaluate(house, mask, promotion));
    int supply = factor(target, 1, items ? sum / items : 128);
    int civic = factor(target, 2, services);
    if (promotion) {
        void *city = ptr(house, 0x18);
        return food > 0 && supply > 0 && civic > 0 && city && call(city, 0x130, (uptr)house);
    }
    if (food < 0 || supply < 0 || civic < 0) {
        int worst = food < supply ? food : supply;
        return worst < civic ? worst : civic;
    }
    u8 flags = ((u8 *)house)[0x10];
    if (flags & 0x30)
        return flags & 0x20 ? -2 : -1;
    return (food + supply + civic + 1) / 3;
}
EXPORT int plus_growth(void *h, u32 mask) { return assess_home(h, mask, 0); }
EXPORT int plus_permit(void *h, u32 mask) { return assess_home(h, mask, 1); }
