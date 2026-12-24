#pragma once
/* One nibble in each of 24 material records. The remaining twenty bits
   hold up to 4095 tonnes per good, well above the native town limit. */
typedef struct {
    u16 receipts, aristocrats;
    u8 pulse, minutes, missed, coverage, rivals, flags, grace, balance;
} Campaign;
_Static_assert(sizeof(Campaign) == 12, "WAREN campaign payload");
static inline Campaign *campaign(void *city) { return (Campaign *)((u8 *)city + 0x3390); }
enum { LEARNING = 1, FITTINGS = 2, LIGHTS = 4, FINERY = 8, REPAIRS = 16, IMPORTS = 32 };
enum { ENCOUNTER = 1, PROSPERITY = 2, CONQUEST = 4, TARGET_POP = 120, TARGET_MINUTES = 30 };
static inline u32 unmet(void *city, u32 tier) {
    if (!city || tier < 2)
        return 0;
    u32 needs = LEARNING | REPAIRS;
    if (tier >= 3)
        needs |= FITTINGS | LIGHTS | FINERY;
    if (tier >= 4)
        needs |= IMPORTS;
    return campaign(city)->missed & needs;
}
static inline const char *service_name(u32 missing) {
    return missing & LEARNING   ? "School books"
           : missing & LIGHTS   ? "Town lighting"
           : missing & FITTINGS ? "Furniture"
           : missing & FINERY   ? "Luxury goods"
           : missing & REPAIRS  ? "Building repairs"
           : missing & IMPORTS  ? "Spices"
                                : "Supplied";
}
