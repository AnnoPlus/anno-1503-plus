#pragma once
/* Anno charges timber, tools, bricks, marble and gold itself. Only the
   five additional lines go through the paid placement callback. */
typedef struct { u8 planks, nails, stone, glass, furniture; } Masonry;
static inline Masonry masonry(u32 id) {
    switch (id) {
#define BUILD(id, timber, boards, nails, stone, glass, furniture) \
    case id: return (Masonry){boards, nails, stone, glass, furniture};
#include "construction.def"
#undef BUILD
    default: return (Masonry){0};
    }
}
