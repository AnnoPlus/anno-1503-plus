#pragma once
/* Native map tiles at orientation zero. Dimensions are also read by the
   catalogue builder, the renderer and the handbook (footprints.py). */
typedef struct { unsigned char width, height; } Lot;
static inline Lot lot_for(unsigned id, unsigned direction) {
    Lot lot;
    switch (id) {
#define LOT(key, w, h) case key: lot = (Lot){w, h}; break;
    LOT(801, 3, 3)  /* Forester’s hut */
    LOT(803, 3, 3)  /* Marble stonemason */
    LOT(804, 3, 3)  /* Stonemason */
    LOT(805, 3, 3)  /* Hunting lodge */
    LOT(807, 3, 3)  /* Sheep farm */
    LOT(808, 3, 3)  /* Hemp plantation */
    LOT(809, 3, 3)  /* Potato farm */
    LOT(810, 3, 4)  /* Fishing hut */
    LOT(811, 3, 3)  /* Grain farm */
    LOT(812, 3, 3)  /* Spice plantation */
    LOT(813, 3, 3)  /* Tobacco plantation */
    LOT(814, 3, 3)  /* Sugarcane plantation */
    LOT(815, 3, 3)  /* Hops farm */
    LOT(817, 3, 3)  /* Silk plantation */
    LOT(818, 3, 3)  /* Indigo plantation */
    LOT(819, 3, 3)  /* Cotton plantation */
    LOT(820, 3, 3)  /* Cattle farm */
    LOT(821, 4, 4)  /* Whaler */
    LOT(822, 3, 3)  /* Winery */
    LOT(823, 3, 3)  /* Medicinal herb plantation */
    LOT(824, 3, 3)  /* Trapper */
    LOT(825, 3, 3)  /* Vegetable farm */
    LOT(826, 3, 3)  /* Orchard */
    LOT(827, 3, 3)  /* Milk farm */
    LOT(1001, 3, 3)  /* Weaver’s hut */
    LOT(1002, 3, 3)  /* Mill */
    LOT(1004, 3, 3)  /* Bakery */
    LOT(1005, 3, 3)  /* Weaving mill */
    LOT(1006, 3, 3)  /* Bowyer */
    LOT(1008, 3, 3)  /* Tobacco manufactory */
    LOT(1009, 4, 3)  /* Dye works */
    LOT(1010, 4, 4)  /* Cannon workshop */
    LOT(1012, 4, 3)  /* Heavy weapons workshop */
    LOT(1013, 3, 3)  /* Rum distillery */
    LOT(1014, 3, 3)  /* Brewery */
    LOT(1017, 3, 3)  /* Ore smelter */
    LOT(1018, 3, 3)  /* Butcher’s shop */
    LOT(1019, 3, 3)  /* Smith */
    LOT(1020, 5, 5)  /* Shipyard */
    LOT(1021, 8, 8)  /* Shipyard */
    LOT(1022, 4, 3)  /* Salt works */
    LOT(1023, 3, 3)  /* Tannery */
    LOT(1027, 3, 3)  /* Tailor’s shop */
    LOT(1028, 3, 3)  /* Whale oil manufactory */
    LOT(1029, 3, 3)  /* Armourer */
    LOT(1030, 3, 3)  /* Rope maker */
    LOT(1034, 3, 3)  /* Large ore smelter */
    LOT(1035, 3, 3)  /* Charcoal burner */
    LOT(1036, 3, 3)  /* Axe and lance workshop */
    LOT(1037, 3, 3)  /* Swordsmith */
    LOT(1039, 3, 3)  /* Goldsmith */
    LOT(1038, 4, 4)  /* Cannon workshop */
    LOT(1040, 2, 2)  /* Chicken farm (earlier ID) */
    LOT(1041, 3, 3)  /* Dairy */
    LOT(1042, 3, 3)  /* Smokehouse */
    LOT(1043, 2, 2)  /* Chicken farm */
    LOT(1044, 3, 3)  /* Fish salter */
    LOT(1045, 3, 3)  /* Fruit dryer */
    LOT(1046, 3, 3)  /* Spice kitchen */
    LOT(1047, 3, 3)  /* Pastry shop */
    LOT(1048, 4, 3)  /* Sawmill */
    LOT(1049, 3, 3)  /* Cooper */
    LOT(1050, 3, 3)  /* Candle maker */
    LOT(1051, 3, 3)  /* Nail smithy */
    LOT(1052, 4, 3)  /* Paper mill */
    LOT(1053, 3, 3)  /* Printing press */
    LOT(1054, 3, 4)  /* Clay pit */
    LOT(1055, 4, 4)  /* Brickworks */
    LOT(1056, 3, 4)  /* Stone quarry */
    LOT(1057, 3, 3)  /* Masonry yard */
    LOT(1058, 4, 3)  /* Glassworks */
    LOT(1059, 3, 3)  /* Furniture workshop */
    LOT(1060, 3, 3)  /* Potato distillery */
    LOT(1203, 3, 4)  /* Salt mine */
    LOT(1205, 3, 4)  /* Ore mine */
    LOT(1206, 3, 4)  /* Gold mine */
    LOT(1210, 3, 4)  /* Ore mine II */
    LOT(1212, 3, 4)  /* Gold mine II */
    LOT(1214, 3, 4)  /* Gem mine */
    LOT(1216, 3, 4)  /* Large ore mine */
    LOT(1217, 3, 4)  /* Large ore mine II */
    LOT(1310, 1, 1)  /* Butcher & fishmonger */
    LOT(1311, 1, 1)  /* Greengrocer */
    LOT(1312, 1, 1)  /* Dairy stall */
    LOT(1319, 1, 1)  /* Baker's stall */
    LOT(1322, 4, 4)  /* Town market */
    LOT(1323, 4, 4)  /* Grand market */
    LOT(1324, 5, 5)  /* Aristocrats' market */
    LOT(1346, 5, 4)  /* School */
    LOT(1347, 5, 4)  /* Upgraded school */
    LOT(1379, 6, 5)  /* University */
    LOT(1315, 1, 1)  /* Tobacco and spice stand */
#undef LOT
    default: lot = (Lot){3, 3};
    }
    return direction & 1 ? (Lot){lot.height, lot.width} : lot;
}
