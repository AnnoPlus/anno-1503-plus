#pragma once
#include "shopping.h"
/* A local snapshot around the selected hall. Overlapping districts can
   include the same house. This view never assigns a buyer to a market. */
typedef struct { u32 homes, people, fed; } DistrictCounts;
static inline DistrictCounts district_census(void *city, void *hub) {
    DistrictCounts d = {0};
    void **first = ptr(city, 0x2b0), **end = ptr(city, 0x2b8);
    if (!town_list(first, end, 8192))
        return d;
    for (; first != end; first++) {
        void *h = *first;
        if (!h || ptr(h, 0x18) != city || !ptr(h, 0x48))
            continue;
        if (!near_hall(word(h, 10), word(h, 12), word(hub, 10), word(hub, 12)))
            continue;
        u32 count = word(h, 0x50) / 64;
        if (!count)
            continue;
        d.homes++;
        d.people += count;
        Diet diet = measure(h, ~0u);
        if (diet.rating >= 109 && balanced(diet, diet.tier))
            d.fed += count;
    }
    return d;
}
