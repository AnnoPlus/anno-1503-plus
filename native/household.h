#pragma once
#include "diet.h"

EXPORT u32 food_measure(const void *h, u32 mask, Diet *out) {
    if (!h || !out)
        return 0;
    *out = measure(h, mask);
    return out->target != 0;
}
