#pragma once
enum { CLAY_RICH, STONE_RICH, MIXED_GROUND };
/* The six world palettes can have grain enabled independently.
   Unknown scenarios retain the original mixed distribution. */
static inline u32 mineral_mask(u32 mask) {
    switch (mask & 0xffe) {
    case 0x062: case 0x06a: /* Prairie */
    case 0x698: case 0x6b8: /* Jungle */
        return CLAY_RICH;
    case 0x000: case 0x008: /* Polar and tundra */
    case 0x044: case 0x04c: /* Steppe */
        return STONE_RICH;
    default:
        return MIXED_GROUND;
    }
}
