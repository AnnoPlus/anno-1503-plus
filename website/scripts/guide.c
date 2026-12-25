// Run the same pure rules as the installed panels. No game files or hooks.
#include <stdio.h>
#include "economy.c"
static char *decimal(char *p, u32 n) { return p + sprintf(p, "%u", n); }
#include "rates.h"

#define COUNT(a) (sizeof(a) / sizeof(*a))
static void flow(char tag, Item *items) {
    for (unsigned j = 0; j < 3; j++) {
        Item t = items[j];
        if (!t.good || !t.rate) continue;
        char buf[32];
        format_rate(buf, t.rate, 0);
        printf(" %c%u/%u/%s", tag, t.good, t.rate, buf);
    }
}
int main(void) {
    for (unsigned i = 1; i < COUNT(good_names); i++)
        if (good_names[i]) printf("G %u %s\n", i, good_names[i]);
    for (unsigned s = 0; s < COUNT(menu); s++)
        for (unsigned j = 0; j < COUNT(menu[s]); j++) {
            unsigned g = menu[s][j].good;
            if (g) printf("M %u %u %u\n", g, s, counter_quote(s, g));
        }
    for (unsigned j = 0; j < COUNT(recipes); j++) {
        Recipe r = recipes[j];
        printf("D %u %u %u %u\n", r.ingredient, r.tier, r.groups, r.life);
    }
    for (unsigned j = 0; j < COUNT(perishable); j++)
        printf("W %u %u\n", perishable[j].good, perishable[j].divisor);
    for (unsigned t = 0; t < COUNT(variety_goal); t++) {
        printf("T %u %u %u", t, variety_goal[t], group_goal[t]);
        if (t) for (unsigned j = 0; j < COUNT(extras); j++) {
            unsigned qty = upgrade_extra(t - 1, extras[j]);
            if (qty) printf(" %u/%u", extras[j], qty);
        }
        puts("");
    }
    printf("V %u %u\n", TARGET_POP, TARGET_MINUTES);
    printf("U %u %u %u\n", SCHOOL_PERIOD, REPAIR_PERIOD, REPAIR_GROUP);
    for (unsigned i = 1; i < 3000; ++i) {
        BuildingUpkeep upkeep = building_upkeep(i);
        if (upkeep.books || upkeep.repairs)
            printf("A %u %u %u\n", i, upkeep.books, upkeep.repairs);
    }
    unsigned id, primary, secondary, raw, other;
    while (scanf("%u %u %u %u %u", &id, &primary, &secondary, &raw, &other) == 5) {
        FlowRates r = {0};
        if (!production_rates(&r, id, primary, secondary, primary, raw, other)) {
            fprintf(stderr, "No recipe for building %u\n", id);
            return 1;
        }
        printf("B %u", id);
        flow('i', r.in);
        flow('o', r.out);
        puts("");
    }
    return 0;
}
