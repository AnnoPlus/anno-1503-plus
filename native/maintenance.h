#pragma once
/* Recurring material costs only. Neither construction inputs nor the
   household needs of the town imply upkeep for a building. */
enum { SCHOOL_PERIOD = 4, REPAIR_PERIOD = 6, REPAIR_GROUP = 4 };
typedef struct { u8 books, repairs; } BuildingUpkeep;
static inline BuildingUpkeep building_upkeep(u32 id) {
    switch (id) {
    case 1346: /* School */
        return (BuildingUpkeep){.books = 1};
    case 1347: /* Upgraded school */
    case 1379: /* University */
        return (BuildingUpkeep){.books = 1, .repairs = 1};
    case 1321: /* Upgraded chapel */
    case 1325: /* Church */
    case 1330: /* Cathedral */
        return (BuildingUpkeep){.repairs = 1};
    default:
        return (BuildingUpkeep){0};
    }
}
static inline u32 repair_lots(u32 buildings) {
    return (buildings + REPAIR_GROUP - 1) / REPAIR_GROUP;
}
static inline u32 repair_pairs(void *city) {
    u32 boards = *stock(city, PLANKS), nails = *stock(city, NAILS);
    return (boards < nails ? boards : nails) / 256;
}
