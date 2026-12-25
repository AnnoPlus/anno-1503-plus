//! Read-only single-player instrumentation for this exact Plus build on Proton.
//! Follow the simulation's island list. No hooks, input, or writes to the game.
use anno_1503_plus::sha;
use anyhow::{Context, Result, ensure};
use std::{
    collections::BTreeMap,
    fs::{self, File},
    io::{BufWriter, Write},
    os::unix::{
        ffi::OsStrExt,
        fs::{FileExt, OpenOptionsExt},
    },
    path::{Path, PathBuf},
    thread,
    time::{Duration, SystemTime, UNIX_EPOCH},
};
const WORLD: u64 = 0xff650;
const ISLAND: u64 = 0xf37a0;
const CITY: u64 = 0xfc678;
const PLAYER: u64 = 0xfabe0;
const FOODS: [usize; 19] = [
    26, 40, 24, 25, 45, 54, 55, 7, 8, 56, 57, 58, 59, 60, 62, 63, 64, 65, 66,
];
const N: usize = 96;
type Goods = [u32; N];
fn word(d: &[u8], i: usize) -> u16 {
    u16::from_le_bytes(d[i..i + 2].try_into().unwrap())
}
fn num(d: &[u8], i: usize) -> u32 {
    u32::from_le_bytes(d[i..i + 4].try_into().unwrap())
}
fn ptr(d: &[u8], i: usize) -> u64 {
    u64::from_le_bytes(d[i..i + 8].try_into().unwrap())
}
type World = (u64, u32, Vec<(usize, u64, u64)>);
struct Game {
    file: File,
    base: u64,
    logic: u64,
    process: PathBuf,
}
impl Game {
    fn open(root: &Path) -> Result<Self> {
        let mut procs = fs::read_dir("/proc")?
            .flatten()
            .map(|p| p.path())
            .filter(|p| fs::read(p.join("comm")).is_ok_and(|s| s == b"Anno1503.exe\n"));
        let process = procs
            .next()
            .context("Start Anno 1503 Plus through Steam first")?;
        ensure!(procs.next().is_none(), "Expected one running game");
        let maps = fs::read_to_string(process.join("maps"))?;
        let profile: serde_json::Value =
            serde_json::from_str(include_str!("../native/profile.json"))?;
        let module = |name: &str| -> Result<u64> {
            let path = root.join(name);
            ensure!(
                Some(sha(&fs::read(&path)?).as_str()) == profile["files"][name]["plus"].as_str(),
                "Unknown Plus version of {name}"
            );
            let line = maps
                .lines()
                .find(|line| {
                    line.as_bytes().ends_with(path.as_os_str().as_bytes())
                        && line.split_whitespace().nth(2) == Some("00000000")
                })
                .with_context(|| format!("Waiting for {name}. Open a Plus continuous game."))?;
            Ok(u64::from_str_radix(line.split('-').next().unwrap(), 16)?)
        };
        Ok(Self {
            file: File::open(process.join("mem"))
                .context("Proton process does not allow read-only access")?,
            base: module("AnnoWelt.dll")?,
            logic: module("CompLogic.dll")?,
            process,
        })
    }
    fn read<const L: usize>(&self, address: u64) -> Result<[u8; L]> {
        ensure!(
            (0x10000..0x800000000000 - L as u64).contains(&address),
            "Unavailable game object"
        );
        let mut b = [0; L];
        self.file.read_exact_at(&mut b, address)?;
        Ok(b)
    }
    fn pointer(&self, p: u64) -> Result<u64> {
        Ok(u64::from_le_bytes(self.read(p)?))
    }
    fn world(&self) -> Result<World> {
        let w = self.pointer(self.logic + 0x93770)?;
        ensure!(
            self.pointer(w)? == self.base + WORLD,
            "No active Plus world"
        );
        let tick = u32::from_le_bytes(self.read(w + 0x1f8)?);
        let islands = self.read::<2048>(w + 0x6648)?;
        let count = num(&islands, 2040) as usize;
        ensure!((1..=255).contains(&count), "No active islands");
        let mut cities = Vec::new();
        for i in 0..count {
            let island = ptr(&islands, i * 8);
            if island == 0 {
                continue;
            }
            let info = self.read::<112>(island)?;
            if ptr(&info, 0) != self.base + ISLAND || ptr(&info, 56) != w {
                continue;
            }
            let city = ptr(&info, 104);
            if city != 0 {
                cities.push((i, island, city));
            }
        }
        Ok((w, tick, cities))
    }
    fn city(&self, w: u64, island: u64, c: u64) -> Result<Sample> {
        self.inspect_city(w, island, c, |_, _| {})
    }
    fn inspect_city(
        &self,
        w: u64,
        island: u64,
        c: u64,
        mut visit: impl FnMut((u16, u16), bool),
    ) -> Result<Sample> {
        let data = self.read::<0x33a0>(c)?;
        ensure!(
            ptr(&data, 0) == self.base + CITY && ptr(&data, 0x208) == c && ptr(&data, 32) == island,
            "Expired city"
        );
        let owner = self.read::<0x9c>(ptr(&data, 40))?;
        ensure!(
            ptr(&owner, 0) == self.base + PLAYER && ptr(&owner, 16) == w && num(&owner, 8) <= 3,
            "Non-settler"
        );
        let mut s = Sample {
            identity: c,
            seat: num(&owner, 8),
            cash: num(&owner, 0x98) as i32,
            stamp: word(&data, 14),
            orders: port_orders(&data),
            sales: num(&data, 0x750),
            upkeep: num(&data, 0x748).saturating_add(num(&data, 0x74c)),
            avenue_upkeep: num(&data, 0x339c),
            civic_pulse: data[0x3394],
            capacity: num(&data, 0x768),
            ..Sample::empty()
        };
        #[cfg(feature = "lab")]
        s.lab.observe_campaign(&data);
        for (g, quantity) in s.stock.iter_mut().enumerate().skip(1) {
            *quantity = num(
                &data,
                if g < 56 {
                    0x478 + 12 * g
                } else if g >= 90 {
                    0x32b8 + 4 * (g - 90)
                } else if g >= 76 {
                    continue;
                } else if g >= 70 {
                    0x32a0 + 4 * (g - 70)
                } else {
                    0x3260 + 4 * (g - 56)
                },
            );
        }
        for (i, &g) in FOODS.iter().enumerate() {
            s.current[g] = word(&data, 0x32d4 + 2 * i) as u32;
            s.last[g] = word(&data, 0x32d4 + 2 * (FOODS.len() + i)) as u32;
        }
        for offset in [0x220, 0x250, 0x280, 0x2b0, 0x2e0, 0x310] {
            let begin = ptr(&data, offset);
            let end = ptr(&data, offset + 8);
            ensure!(
                end >= begin && end - begin <= 8192 * 8 && (end - begin).is_multiple_of(8),
                "Invalid building list"
            );
            if begin == end {
                continue;
            }
            let mut list = vec![0; (end - begin) as usize];
            self.file.read_exact_at(&mut list, begin)?;
            for pos in (0..list.len()).step_by(8) {
                let address = ptr(&list, pos);
                if address == 0 {
                    continue;
                }
                let job = self.read::<0x38>(address)?;
                if ptr(&job, 24) != c {
                    continue;
                }
                let id = u16::from_le_bytes(self.read(ptr(&job, 32) + 8)?);
                *s.buildings.entry(id).or_default() += 1;
                if offset == 0x2b0 && ptr(&job, 0) == self.base + 0xf9ee8 {
                    let house = self.read::<0x78>(address)?;
                    let needs = self.read::<0xa4>(ptr(&house, 0x48))?;
                    let tier = needs[0] as usize;
                    if tier < 5 {
                        s.population[tier] += word(&house, 0x50) as u32;
                        if word(&house, 0x50) > 0 {
                            let hungry = underfed(&house, &needs);
                            s.hungry += u32::from(hungry);
                            if word(&house, 0x50) >= 64 {
                                visit((word(&house, 10), word(&house, 12)), hungry);
                            }
                            if tier == 1 {
                                s.settlers.observe(&house, &needs);
                            }
                        }
                    }
                }
                if offset == 0x250 && id == 1335 {
                    // Same three bins as drink_bin in native/agriculture.h.
                    for (n, at) in [0x28, 0x2c, 0x2e].into_iter().enumerate() {
                        s.drinks[n] += word(&job, at) as u32;
                    }
                }
                if offset == 0x2e0 {
                    let contents = bins(id, &job);
                    s.bins.insert((address, id), contents);
                    #[cfg(feature = "lab")]
                    s.lab.observe(id, &job, &contents);
                }
            }
        }
        ensure!(
            self.pointer(island + 104)? == c && u16::from_le_bytes(self.read(c + 14)?) == s.stamp,
            "City changed while sampling"
        );
        Ok(s)
    }
}
// Mirror diet.h. Milk never lasted three batches in the legacy format.
fn meal_history(state: u32) -> u64 {
    if state & 3 == 3 {
        u64::from((state >> 2) & 127) * 8 * 16
    } else {
        0
    }
}

fn delivered_dish(state: u32, dish: usize) -> bool {
    if state & 3 == 3 {
        let shift = [9, 10, 13, 16, 19, 20, 21, 22, 24, 26, 27, 28, 29, 31][dish];
        let mask = match dish {
            1..=3 => 7,
            7 | 8 => 3,
            _ => 1,
        };
        (state >> shift) & mask != 0
    } else {
        let extra = match dish {
            1 => 1 << 28,
            2 => 1 << 29,
            3 => 1 << 31,
            _ => 0,
        };
        state & (extra | (3 << (2 * dish))) != 0
    }
}

// Same coverage threshold as the hunger test. All foods share one target.
fn underfed(h: &[u8], n: &[u8]) -> bool {
    let mut total = 0;
    let mut target = 0;
    for g in [26, 40, 24, 25, 45] {
        let i = n[3 + g] as usize;
        if i < 16 && i < n[2] as usize && n[0x64 + 4 * i] as usize == g && word(n, 0x66 + 4 * i) > 0
        {
            total += word(h, 0x54 + 2 * i) as u64;
            target = word(h, 0x52) as u64 * word(n, 0x66 + 4 * i) as u64;
        }
    }
    (total + meal_history(num(h, 0x74))) * 24 < target
}
// Count occupied settler houses with a live delivery. A nonzero
// service history does not mean the home qualifies for promotion.
#[derive(Default, Clone, Copy, serde::Serialize, serde::Deserialize)]
#[serde(default)]
struct SettlerHomes {
    occupied: u32,
    salt: u32,
    preserved: u32,
    school: u32,
    luxuries: u32,
    church: u32,
    tavern: u32,
    chapel: u32,
    vegetables: u32,
    cloth: u32,
    leather: u32,
    citizen_diet: u32,
}
// Compare the visible deliveries with diet.h. The recorder cannot check
// the engine's unlock mask, happiness, or permission to upgrade a home.
fn citizen_food(h: &[u8], n: &[u8], state: u32) -> bool {
    let mut total = meal_history(state);
    let mut target = 0;
    let mut variety = 0;
    let mut protein = false;
    let mut processed = false;
    let mut vegetables = false;
    for good in [26, 40, 24, 25, 45] {
        let i = usize::from(n[3 + good]);
        if i >= usize::from(n[2]).min(16) || usize::from(n[0x64 + 4 * i]) != good {
            continue;
        }
        let rate = u64::from(word(n, 0x66 + 4 * i));
        if rate == 0 {
            continue;
        }
        target = u64::from(word(h, 0x52)) * rate;
        let amount = u64::from(word(h, 0x54 + 2 * i));
        total += amount;
        if amount * 144 >= target && !(good == 26 && state & (1 << 30) != 0) {
            variety += 1;
            protein |= matches!(good, 26 | 24 | 45);
            processed |= good == 25;
        }
    }
    for dish in [0, 1, 2, 3, 4, 5, 10, 11, 13] {
        if delivered_dish(state, dish) {
            variety += 1;
            protein |= matches!(dish, 0 | 2 | 3 | 4 | 13);
            processed |= matches!(dish, 1..=3);
            vegetables |= matches!(dish, 5 | 10 | 11);
        }
    }
    target > 0 && total * 1536 >= target * 109 && variety >= 5 && protein && processed && vegetables
}
impl SettlerHomes {
    fn observe(&mut self, h: &[u8], n: &[u8]) {
        let delivered = |good| {
            (0..usize::from(n[2]).min(16)).any(|i| {
                n[0x64 + 4 * i] == good && word(n, 0x66 + 4 * i) > 0 && word(h, 0x54 + 2 * i) > 0
            })
        };
        let state = num(h, 0x74);
        let preserved = (1..=3).any(|j| delivered_dish(state, j));
        self.vegetables += u32::from([5, 10, 11].into_iter().any(|j| delivered_dish(state, j)));
        self.cloth += u32::from(delivered(33));
        self.leather += u32::from(delivered(27));
        self.citizen_diet += u32::from(citizen_food(h, n, state));
        self.occupied += 1;
        self.preserved += u32::from(preserved);
        self.salt += u32::from(delivered(28));
        self.school += u32::from(delivered(80));
        self.luxuries += u32::from(delivered(30) || delivered(31));
        self.church += u32::from(delivered(83));
        self.tavern += u32::from(delivered(76));
        self.chapel += u32::from(delivered(82));
    }
}

type Bins = [(usize, u16); 6];
// Output balances include reserved loads until physical collection. The
// last three slots are inputs. Do not treat reservations as consumption.
fn bins(id: u16, j: &[u8]) -> Bins {
    let (a, b, x, y) = match id {
        801 => (42, 0, 0, 0),
        803 => (44, 0, 0, 0),
        804 => (43, 0, 0, 0),
        805 => (24, 18, 0, 0),
        807 | 819 => (9, 0, 0, 0),
        808 => (16, 0, 0, 0),
        809 => (40, 0, 0, 0),
        1060 => (29, 0, 40, 0),
        810 => (26, 0, 0, 0),
        811 => (13, 0, 0, 0),
        812 => (31, 0, 0, 0),
        813 => (11, 0, 0, 0),
        814 => (10, 0, 0, 0),
        815 => (17, 0, 0, 0),
        817 => (20, 0, 0, 0),
        818 => (21, 0, 0, 0),
        820 => (12, 0, 0, 0),
        821 => (22, 0, 0, 0),
        822 => (39, 0, 0, 0),
        823 => (32, 0, 0, 0),
        824 => (38, 0, 0, 0),
        825 => (7, 0, 0, 0),
        826 => (8, 0, 0, 0),
        827 => (54, 0, 0, 0),
        1001 | 1005 => (33, 0, 9, 0),
        1002 => (14, 0, 13, 0),
        1004 => (25, 0, 14, 0),
        1006 => (47, 48, 42, 19),
        1008 => (30, 0, 11, 0),
        1009 => (34, 0, 20, 21),
        1012 => (49, 53, 42, 15),
        1013 => (69, 0, 10, 71),
        1014 => (68, 0, 17, 13),
        1017 => (15, 0, 1, 42),
        1018 => (45, 0, 12, 0),
        1019 => (41, 0, 15, 42),
        1022 => (28, 0, 3, 0),
        1023 => (27, 0, 18, 0),
        1027 => (36, 0, 33, 38),
        1028 => (35, 0, 22, 0),
        1029 => (50, 0, 27, 15),
        1030 => (19, 0, 16, 0),
        1034 => (15, 0, 1, 23),
        1035 => (23, 0, 42, 0),
        1036 => (52, 51, 42, 15),
        1037 => (46, 0, 15, 23),
        1039 => (37, 0, 2, 4),
        1040 | 1043 => (59, 60, 13, 0),
        1041 => (55, 0, 54, 28),
        1042 => (62, 0, 24, 42),
        1044 => (63, 0, 26, 28),
        1045 => (64, 0, 8, 42),
        1046 => (65, 0, 45, 31),
        1047 => (66, 0, 14, 10),
        1048 => (70, 0, 42, 0),
        1049 => (71, 0, 70, 73),
        1050 => (72, 0, 61, 16),
        1051 => (73, 0, 15, 23),
        1052 => (74, 0, 42, 33),
        1053 => (75, 0, 74, 23),
        1054 => (90, 93, 0, 0),
        1055 => (43, 0, 90, 23),
        1056 => (91, 0, 0, 0),
        1057 => (92, 0, 91, 0),
        1058 => (94, 0, 93, 23),
        1059 => (95, 0, 70, 73),
        1203 => (3, 0, 0, 0),
        1205 | 1210 | 1216 | 1217 => (1, 0, 0, 0),
        1206 | 1212 => (2, 0, 0, 0),
        1214 => (4, 0, 0, 0),
        _ => return [(0, 0); 6],
    };
    let mut out = [
        (a, word(j, 40)),
        (
            b,
            word(
                j,
                if matches!(id, 1040 | 1043 | 1054) {
                    46
                } else {
                    42
                },
            ),
        ),
        (0, 0),
        (x, word(j, 44)),
        (y, word(j, 46)),
        (0, 0),
    ];
    let packed = word(j, if id == 1018 { 46 } else { 52 });
    let (first, second) = ((packed >> 7) & 15, packed >> 11);
    match id {
        811 => out[1] = (67, first * 64),
        820 => out[1] = (54, first * 32),
        825 => {
            out[1] = (57, first * 64);
            out[2] = (56, second * 32)
        }
        826 => out[1] = (58, first * 64),
        1018 => {
            out[1] = (18, first * 32);
            out[2] = (61, second * 16)
        }
        1059 => out[5] = (33, word(j, 54)),
        1014 | 1042 | 1044 => out[5] = (71, word(j, 54)),
        1040 | 1043 => out[4] = (67, word(j, 48) >> 6),
        _ => (),
    }
    out
}
// Port orders come from the same town read as the stock ledger.
// An order records intent. Only a separate stock movement can indicate delivery.
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
struct PortOrder {
    sale: bool,
    slot: u8,
    good: u16,
    price: u16,
    target: u32,
}

fn port_orders(data: &[u8]) -> Vec<PortOrder> {
    let mut list = Vec::new();
    for (sale, count, limit, start) in [
        (false, data[0x118], 12, 0x60),
        (true, data[0x1a8], 8, 0x130),
    ] {
        if count > limit {
            continue;
        }
        for slot in 0..count {
            let at = start + 16 * usize::from(slot);
            let good = word(data, at + 2);
            if good == 0 || usize::from(good) >= N || (76..90).contains(&good) {
                continue;
            }
            list.push(PortOrder {
                sale,
                slot,
                good,
                price: word(data, at),
                target: num(data, at + 4),
            });
        }
    }
    list
}

// Store tile coordinates rather than process addresses. Zero quantities still
// matter: they distinguish a missing ingredient from a missing workshop.
#[cfg(feature = "lab")]
#[derive(Default, Clone, serde::Serialize, serde::Deserialize)]
struct Diagnostics {
    elapsed_ms: u64,
    read_us: u64,
    workshops: Vec<Workshop>,
    // Earlier recordings have no municipal data. Zero means measured and supplied.
    #[serde(default)]
    overdue: Option<u8>,
    #[serde(default)]
    coverage: Option<u8>,
}

#[cfg(feature = "lab")]
#[derive(Clone, serde::Serialize, serde::Deserialize)]
struct Workshop {
    id: u16,
    x: u16,
    y: u16,
    outputs: Vec<(usize, u16)>,
    inputs: Vec<(usize, u16)>,
}

#[cfg(feature = "lab")]
impl Diagnostics {
    fn observe_campaign(&mut self, data: &[u8; 0x33a0]) {
        // Campaign.missed and Campaign.coverage in native/campaign.h
        self.overdue = Some(data[0x3396]);
        self.coverage = Some(data[0x3397]);
    }

    fn observe(&mut self, id: u16, job: &[u8], b: &Bins) {
        if b[0].0 != 0 {
            let present =
                |items: &[(usize, u16)]| items.iter().copied().filter(|v| v.0 != 0).collect();
            self.workshops.push(Workshop {
                id,
                x: word(job, 10),
                y: word(job, 12),
                outputs: present(&b[..3]),
                inputs: present(&b[3..]),
            });
        }
    }
}

struct Sample {
    #[cfg(feature = "lab")]
    lab: Diagnostics,
    orders: Vec<PortOrder>,
    identity: u64,
    island: u32,
    seat: u32,
    cash: i32,
    stamp: u16,
    sales: u32,
    upkeep: u32,
    avenue_upkeep: u32,
    civic_pulse: u8,
    capacity: u32,
    population: [u32; 5],
    drinks: [u32; 3],
    hungry: u32,
    settlers: SettlerHomes,
    buildings: BTreeMap<u16, u32>,
    bins: BTreeMap<(u64, u16), Bins>,
    stock: Goods,
    current: Goods,
    last: Goods,
}
impl Sample {
    fn empty() -> Self {
        Self {
            #[cfg(feature = "lab")]
            lab: Diagnostics::default(),
            orders: Vec::new(),
            identity: 0,
            island: 0,
            seat: 0,
            cash: 0,
            stamp: 0,
            sales: 0,
            upkeep: 0,
            avenue_upkeep: 0,
            civic_pulse: 0,
            capacity: 0,
            population: [0; 5],
            drinks: [0; 3],
            hungry: 0,
            settlers: SettlerHomes::default(),
            buildings: BTreeMap::new(),
            bins: BTreeMap::new(),
            stock: [0; N],
            current: [0; N],
            last: [0; N],
        }
    }
}
// Quantities stay in Anno's units. Convert only at the display boundary.
// Each good contains [town stock, output, workshop input used, food sold].
#[derive(serde::Serialize, serde::Deserialize)]
struct Row {
    tick: u32,
    #[cfg(feature = "lab")]
    #[serde(default)]
    lab: Diagnostics,
    seat: u32,
    island: u32,
    cash: i32,
    population64: [u32; 5],
    drinks: Option<[u32; 3]>,
    settlers: Option<SettlerHomes>,
    hungry: u32,
    buildings: BTreeMap<u16, u32>,
    capacity: u32,
    upkeep: u32,
    sales_rate: u32,
    income: Option<u32>,
    expense: Option<u32>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    orders: Vec<PortOrder>,
    goods: BTreeMap<usize, [u32; 4]>,
}

struct History {
    tick: u32,
    s: Sample,
    made: Goods,
    used: Goods,
}
impl History {
    fn new(tick: u32, s: Sample) -> Self {
        Self {
            tick,
            s,
            made: [0; N],
            used: [0; N],
        }
    }
    fn update(&mut self, tick: u32, s: Sample, out: &mut impl Write) -> Result<()> {
        for (k, now) in &s.bins {
            if let Some(old) = self.s.bins.get(k) {
                for (i, &(g, n)) in now.iter().enumerate() {
                    if g == 0 || g != old[i].0 {
                        continue;
                    }
                    if i < 3 {
                        self.made[g] += n.saturating_sub(old[i].1) as u32;
                    } else {
                        self.used[g] += old[i].1.saturating_sub(n) as u32;
                    }
                }
            }
        }
        let elapsed = s.stamp.wrapping_sub(self.s.stamp);
        if elapsed == 0 {
            self.s.bins = s.bins;
            return Ok(());
        }
        let gap = tick - self.tick > 4000 || !(2000..4000).contains(&elapsed);
        let reset = self.s.stamp % 32768 < 2000;
        let mut bought = [0; N];
        if !gap {
            for g in FOODS {
                let total = s.current[g] + if reset { s.last[g] } else { 0 };
                bought[g] = total.saturating_sub(self.s.current[g]);
            }
        }
        let income = s
            .sales
            .saturating_sub((self.s.sales as u64 * 104 / 105) as u32);
        self.tick = tick;
        self.s = s;
        self.emit(out, (!gap).then_some(income), &bought)?;
        self.made.fill(0);
        self.used.fill(0);
        Ok(())
    }
    fn emit(&self, out: &mut impl Write, income: Option<u32>, bought: &Goods) -> Result<()> {
        let s = &self.s;
        let mut goods = BTreeMap::new();
        for g in 1..N {
            let row = [s.stock[g], self.made[g], self.used[g], bought[g]];
            if row != [0; 4] {
                goods.insert(g, row);
            }
        }
        let row = Row {
            #[cfg(feature = "lab")]
            lab: s.lab.clone(),
            tick: self.tick,
            seat: s.seat,
            island: s.island,
            cash: s.cash,
            population64: s.population,
            drinks: Some(s.drinks),
            settlers: Some(s.settlers),
            hungry: s.hungry,
            buildings: s.buildings.clone(),
            capacity: s.capacity,
            upkeep: s.upkeep.saturating_add(s.avenue_upkeep),
            sales_rate: s.sales / 7,
            income,
            // The town pays for paved avenues once every fifteen pulses.
            expense: income.map(|_| {
                let bill = if s.civic_pulse.is_multiple_of(15) {
                    s.avenue_upkeep
                } else {
                    0
                };
                (s.upkeep / 15).saturating_add(bill)
            }),
            orders: s.orders.clone(),
            goods,
        };
        serde_json::to_writer(&mut *out, &row)?;
        writeln!(out)?;
        out.flush()?;
        Ok(())
    }
}
#[cfg(feature = "lab")]
pub mod roads;
#[cfg(feature = "lab")]
pub mod shopping;

pub fn run(root: &Path, limit: Option<u32>) -> Result<()> {
    let game = Game::open(root)?;
    game.world()
        .context("Start a single-player Plus world before recording")?;
    let dir = Path::new("target/economy");
    fs::create_dir_all(dir)?;
    let name = dir.join(format!(
        "{}.jsonl",
        SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs()
    ));
    let file = File::options()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&name)?;
    let mut log = BufWriter::new(file);
    eprintln!(
        "Recording to {}. Ctrl+C stops the recorder.",
        name.display()
    );
    let mut history = BTreeMap::<usize, History>::new();
    let mut session = None;
    let mut prev = None;
    let mut failures = 0;
    #[cfg(feature = "lab")]
    let started = std::time::Instant::now();
    #[cfg(feature = "lab")]
    let interval = match std::env::var("ANNO_LAB_BATCH").as_deref() {
        Ok("2") => 125,
        Ok("4") => 62,
        Ok("8") => 31,
        Ok("16") => 15,
        _ => 250,
    };
    #[cfg(not(feature = "lab"))]
    let interval = 250;
    while game.process.exists() {
        if let Ok((world, tick, cities)) = game.world() {
            if let Some((w, start)) = session {
                if w != world || prev.is_some_and(|p| p > tick) {
                    #[cfg(feature = "lab")]
                    eprintln!("World changed or clock reset");
                    break;
                }
                if limit.is_some_and(|n| (tick - start) / 500 >= n) {
                    #[cfg(feature = "lab")]
                    eprintln!("Lab duration reached");
                    break;
                }
            }
            if prev != Some(tick) {
                let mut valid = 0;
                for (i, island, c) in cities.iter().copied() {
                    #[cfg(feature = "lab")]
                    let reading = std::time::Instant::now();
                    let Ok(mut s) = game.city(world, island, c) else {
                        continue;
                    };
                    #[cfg(feature = "lab")]
                    {
                        s.lab.read_us = reading.elapsed().as_micros() as u64;
                        s.lab.elapsed_ms = started.elapsed().as_millis() as u64;
                    }
                    s.island = i as u32;
                    valid += 1;
                    if let Some(h) = history.get_mut(&i)
                        && h.s.identity == c
                        && h.s.seat == s.seat
                    {
                        h.update(tick, s, &mut log)?;
                    } else {
                        let h = History::new(tick, s);
                        h.emit(&mut log, None, &[0; N])?;
                        history.insert(i, h);
                    }
                }
                if valid > 0 {
                    session.get_or_insert((world, tick));
                    failures = 0;
                } else if !cities.is_empty() {
                    failures += 1;
                }
                prev = Some(tick);
            }
        } else {
            failures += 1;
        }
        if failures * interval >= 4000 {
            ensure!(session.is_some(), "Could not read the active Plus world");
            eprintln!("World closed or data unavailable. Stopped recording.");
            break;
        }
        thread::sleep(Duration::from_millis(interval));
    }
    #[cfg(feature = "lab")]
    ensure!(game.process.exists(), "Anno process exited while recording");
    Ok(())
}

fn render(input: &str) -> Result<String> {
    let mut labels: Vec<_> = include_str!("../native/rates.h")
        .split_once("good_names[]")
        .unwrap()
        .1
        .split_once("};")
        .unwrap()
        .0
        .split('"')
        .skip(1)
        .step_by(2)
        .collect();
    labels.splice(75..75, [""; 14]);
    ensure!(labels.len() == N - 1, "Changed goods catalogue");
    // A recorder may still be writing the last line.
    let mut records = Vec::new();
    for (i, line) in input.split_inclusive('\n').enumerate() {
        let row: Row = match serde_json::from_str(line) {
            Ok(v) => v,
            Err(e) if e.is_eof() && !line.ends_with('\n') => break,
            Err(e) => return Err(e).with_context(|| format!("Bad record on line {}", i + 1)),
        };
        ensure!(
            row.seat <= 3 && row.island < 255 && row.goods.keys().all(|id| (1..N).contains(id)),
            "Invalid recording on line {}",
            i + 1
        );
        records.push(line.trim());
    }
    ensure!(!records.is_empty(), "No complete samples in recording");
    Ok(include_str!("../ui/economy.html")
        .replace("__LABELS__", &serde_json::to_string(&labels)?)
        .replace("__SAMPLES__", &records.join(",\n").replace('<', "\\u003c")))
}

pub fn report(path: Option<PathBuf>) -> Result<()> {
    let input = match path {
        Some(p) => p,
        None => fs::read_dir("target/economy")
            .context("Run ./launch economy first")?
            .flatten()
            .map(|e| e.path())
            .filter(|p| {
                p.extension().is_some_and(|e| e == "jsonl")
                    && p.metadata().is_ok_and(|m| m.len() > 0)
            })
            .max_by_key(|p| p.metadata().and_then(|m| m.modified()).ok())
            .context("No recordings yet")?,
    };
    ensure!(
        input.extension().is_some_and(|e| e == "jsonl"),
        "Expected a .jsonl recording"
    );
    let html = render(&fs::read_to_string(&input)?)?;
    let output = input.with_extension("html");
    if output.try_exists()? {
        let mut header = [0; 512];
        use std::io::Read;
        let n = File::open(&output)?.read(&mut header)?;
        ensure!(
            String::from_utf8_lossy(&header[..n])
                .contains("<title>Town accounts · Anno 1503 Plus</title>"),
            "Refusing to overwrite an unrelated file at {}",
            output.display()
        );
    }
    let mut tmp = tempfile::NamedTempFile::new_in(output.parent().unwrap())?;
    tmp.write_all(html.as_bytes())?;
    tmp.persist(&output)?;
    println!("{}", output.canonicalize()?.display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn port_quotes_preserve_order_direction_and_fractional_stock_targets() {
        let mut data = [0; 0x1b0];
        data[0x118] = 3;
        data[0x1a8] = 1;
        data[0x70..0x78].copy_from_slice(&[43, 0, 28, 0, 1, 4, 0, 0]);
        data[0x80..0x88].copy_from_slice(&[12, 0, 80, 0, 0, 1, 0, 0]);
        data[0x130..0x138].copy_from_slice(&[22, 0, 24, 0, 0, 16, 0, 0]);
        let orders = port_orders(&data);
        assert_eq!(orders.len(), 2);
        assert_eq!(
            orders[0],
            PortOrder {
                sale: false,
                slot: 1,
                good: 28,
                price: 43,
                target: 1025
            }
        );
        assert_eq!(
            orders[1],
            PortOrder {
                sale: true,
                slot: 0,
                good: 24,
                price: 22,
                target: 4096
            }
        );
        data[0x118] = 8;
        data[0x1a8] = 6;
        data.copy_within(0x70..0x78, 0xd0);
        data.copy_within(0x130..0x138, 0x180);
        let larger = port_orders(&data);
        assert_eq!(larger.len(), 4);
        assert_eq!(larger[1].slot, 7);
        assert_eq!(larger[3].slot, 5);
        data[0x118] = 13;
        assert_eq!(port_orders(&data), larger[2..]);
        data[0x1a8] = 255;
        assert!(port_orders(&data).is_empty());
    }

    #[test]
    fn hunger_uses_all_staples_and_the_half_ration_boundary() {
        let mut h = [0; 0x78];
        let mut n = [0; 0xa4];
        n[2] = 2;
        h[0x52] = 24;
        for (i, g) in [26, 40].into_iter().enumerate() {
            n[3 + g] = i as u8;
            n[0x64 + 4 * i] = g as u8;
            n[0x66 + 4 * i] = 12;
            h[0x54 + 2 * i] = 6;
        }
        assert!(!underfed(&h, &n));
        h[0x56] -= 1;
        assert!(underfed(&h, &n));
        n[3 + 40] = 255;
        assert!(underfed(&h, &n));
    }

    #[test]
    fn meals_do_not_count_as_fish_or_legacy_timers() {
        let mut h = [0; 0x78];
        let mut n = [0; 0xa4];
        n[2] = 1;
        n[0x64] = 26;
        n[0x66] = 36;
        h[0x52..0x54].copy_from_slice(&1024u16.to_le_bytes());
        let state = 3u32 | (12 << 2) | (5 << 16) | (1 << 20);
        h[0x74..].copy_from_slice(&state.to_le_bytes());
        assert!(!underfed(&h, &n));
        assert!(!citizen_food(&h, &n, state));
        assert_eq!(
            (0..14)
                .filter(|&j| delivered_dish(state, j))
                .collect::<Vec<_>>(),
            [3, 5]
        );
        h[0x74] -= 4;
        assert!(underfed(&h, &n));
        assert_eq!(meal_history(2 | (5 << 6) | (1 << 31)), 0);
    }

    #[test]
    fn citizen_diet_counts_distinct_deliveries_in_the_same_home() {
        let mut h = [0; 0x78];
        let mut n = [0; 0xa4];
        n[2] = 2;
        h[0x52] = 144;
        for (i, good) in [26, 40].into_iter().enumerate() {
            n[3 + good] = i as u8;
            n[0x64 + 4 * i] = good as u8;
            n[0x66 + 4 * i] = 1;
            h[0x54 + 2 * i] = 6;
        }
        // Fish, potatoes, eggs, cheese on its high timer bit and a vegetable.
        let base = (1 << 8) | (1 << 28);
        for vegetable in [10, 20, 22] {
            let meal = base | (1 << vegetable);
            assert!(citizen_food(&h, &n, meal));
            assert!(!citizen_food(&h, &n, meal | (1 << 30)));
        }
        assert!(!citizen_food(&h, &n, base | (1 << 26)));
        assert!(!citizen_food(&h, &n, 1 | (1 << 8) | (1 << 10)));
        h[0x54] = 4;
        assert!(!citizen_food(&h, &n, base | (1 << 10)));
        let old: SettlerHomes = serde_json::from_str(r#"{"occupied":3}"#).unwrap();
        assert_eq!((old.occupied, old.vegetables, old.citizen_diet), (3, 0, 0));
    }

    #[test]
    fn settler_deliveries_ignore_starter_rations_and_expired_meals() {
        let mut h = [0; 0x78];
        let mut n = [0; 0xa4];
        let mut homes = SettlerHomes::default();
        n[2] = 4;
        for (i, good) in [28, 30, 31, 80].into_iter().enumerate() {
            n[0x64 + 4 * i] = good;
            n[0x66 + 4 * i] = 1;
            h[0x54 + 2 * i] = 1;
        }
        h[0x77] = 0x40;
        homes.observe(&h, &n);
        assert_eq!(
            (homes.salt, homes.school, homes.luxuries, homes.preserved),
            (1, 1, 1, 0)
        );
        h[0x54] = 0;
        for timer in [4u32, 16, 64, 1 << 28, 1 << 29, 1 << 31] {
            h[0x74..].copy_from_slice(&timer.to_le_bytes());
            homes.observe(&h, &n);
        }
        assert_eq!((homes.occupied, homes.salt, homes.preserved), (7, 1, 6));
    }

    #[test]
    fn through_counter_reset_and_missing_cycle() {
        let mut before = Sample::empty();
        before.stamp = 1000;
        before.current[26] = 30;
        before.sales = 105;
        let mut h = History::new(0, before);
        let mut after = Sample::empty();
        after.stamp = 3000;
        after.last[26] = 36;
        after.current[26] = 2;
        after.sales = 119;
        after.upkeep = 112;
        after.avenue_upkeep = 3;
        after.civic_pulse = 15;
        let mut out = Vec::new();
        h.update(2000, after, &mut out).unwrap();
        let data: serde_json::Value = serde_json::from_slice(&out).unwrap();
        assert_eq!(data["income"], 15);
        assert_eq!(data["upkeep"], 115);
        assert_eq!(data["expense"], 10);
        assert_eq!(data["goods"]["26"][3], 8);
        out.clear();
        let mut missed = Sample::empty();
        missed.stamp = 7000;
        missed.current[26] = 13;
        h.update(6000, missed, &mut out).unwrap();
        let data: serde_json::Value = serde_json::from_slice(&out).unwrap();
        assert!(data["income"].is_null() && data["goods"]["26"].is_null());
    }

    #[test]
    fn pickup_does_not_cancel_production() {
        let mut h = History::new(0, Sample::empty());
        let mut out = Vec::new();
        for (tick, amount) in [(500, 0u16), (1000, 256), (2000, 0)] {
            let mut s = Sample::empty();
            s.stamp = if tick == 2000 { 2000 } else { 0 };
            let mut j = [0; 56];
            j[40..42].copy_from_slice(&amount.to_le_bytes());
            j[42..44].copy_from_slice(&(amount / 2).to_le_bytes());
            s.bins.insert((1, 805), bins(805, &j));
            h.update(tick, s, &mut out).unwrap();
        }
        let row: serde_json::Value = serde_json::from_slice(&out).unwrap();
        assert_eq!(row["goods"]["24"][1], 256);
        assert_eq!(row["goods"]["18"][1], 128);
    }

    #[test]
    fn workshops_track_the_actual_cargo_in_each_slot() {
        let mut job = [0; 56];
        for (offset, amount) in [(40, 512u16), (44, 384), (46, 64)] {
            job[offset..offset + 2].copy_from_slice(&amount.to_le_bytes());
        }
        for (building, output, first, second) in [
            (1048, 70, 42, 0),
            (1049, 71, 70, 73),
            (1050, 72, 61, 16),
            (1051, 73, 15, 23),
            (1052, 74, 42, 33),
            (1053, 75, 74, 23),
            (1055, 43, 90, 23),
            (1057, 92, 91, 0),
            (1058, 94, 93, 23),
            (1059, 95, 70, 73),
            (1013, 69, 10, 71),
        ] {
            let stock = bins(building, &job);
            assert_eq!(stock[0], (output, 512));
            assert_eq!(stock[3], (first, 384));
            assert_eq!(stock[4], (second, 64));
        }
    }

    #[test]
    fn construction_outputs_and_third_input_keep_their_own_slots() {
        let mut job = [0; 56];
        for (offset, amount) in [(40, 512u16), (44, 384), (46, 64), (54, 128)] {
            job[offset..offset + 2].copy_from_slice(&amount.to_le_bytes());
        }
        let clay = bins(1054, &job);
        assert_eq!(clay[0], (90, 512));
        assert_eq!(clay[1], (93, 64));
        assert_eq!(clay[3].0, 0);
        assert_eq!(bins(1056, &job)[0], (91, 512));
        assert_eq!(bins(1059, &job)[5], (33, 128));
    }

    #[test]
    fn barrel_stock_counts_as_input_even_with_two_other_ingredients() {
        let mut job = [0; 56];
        for id in [1014, 1042, 1044] {
            job[54..56].copy_from_slice(&256_u16.to_le_bytes());
            let mut s = Sample::empty();
            s.bins.insert((1, id), bins(id, &job));
            let mut history = History::new(0, s);
            job[54..56].copy_from_slice(&96_u16.to_le_bytes());
            let mut s = Sample::empty();
            s.bins.insert((1, id), bins(id, &job));
            history.update(500, s, &mut Vec::new()).unwrap();
            assert_eq!(history.used[71], 160);
            assert_eq!(history.made[71], 0);
        }
    }

    #[test]
    fn swordsmith_tracks_both_local_inputs() {
        let mut job = [0; 56];
        for (offset, amount) in [(40, 512u16), (44, 128), (46, 256)] {
            job[offset..offset + 2].copy_from_slice(&amount.to_le_bytes());
        }
        assert_eq!(
            bins(1037, &job),
            [(46, 512), (0, 0), (0, 0), (15, 128), (23, 256), (0, 0)]
        );
    }

    #[test]
    fn coop_records_both_outputs_and_inputs() {
        let mut job = [0; 56];
        for (offset, amount) in [(40, 64u16), (44, 128), (46, 32), (48, (96 << 6) | 43)] {
            job[offset..offset + 2].copy_from_slice(&amount.to_le_bytes());
        }
        assert_eq!(
            bins(1043, &job),
            [(59, 64), (60, 32), (0, 0), (13, 128), (67, 96), (0, 0)]
        );
    }

    #[cfg(feature = "lab")]
    #[test]
    fn lab_distinguishes_unmeasured_and_overdue_supplies() {
        let mut lab: Diagnostics =
            serde_json::from_str(r#"{"elapsed_ms":1,"read_us":2,"workshops":[]}"#).unwrap();
        assert_eq!(lab.overdue, None);
        let mut data = [0; 0x33a0];
        lab.observe_campaign(&data);
        assert_eq!(lab.overdue, Some(0));
        data[0x3396..=0x3397].copy_from_slice(&[17, 91]);
        lab.observe_campaign(&data);
        assert_eq!((lab.overdue, lab.coverage), (Some(17), Some(91)));
    }

    #[cfg(feature = "lab")]
    #[test]
    fn lab_tracks_separate_bins_and_tile_locations() {
        let mut job = [0; 56];
        job[10..14].copy_from_slice(&[0x01, 1, 0x02, 2]);
        job[54..56].copy_from_slice(&256_u16.to_le_bytes());
        let mut lab = Diagnostics::default();
        for id in [1059, 1054, 65535] {
            lab.observe(id, &job, &bins(id, &job));
        }
        assert_eq!(lab.workshops.len(), 2);
        let shop = &lab.workshops[0];
        assert_eq!((shop.x, shop.y), (257, 514));
        assert_eq!(shop.inputs, [(70, 0), (73, 0), (33, 256)]);
        assert_eq!(lab.workshops[1].outputs, [(90, 0), (93, 0)]);
    }

    #[test]
    fn report_embeds_only_complete_rows_and_escapes_markup() {
        let mut out = Vec::new();
        History::new(0, Sample::empty())
            .emit(&mut out, None, &[0; N])
            .unwrap();
        let line = String::from_utf8(out)
            .unwrap()
            .replace("{\"tick\"", "{\"note\":\"</script><script>\",\"tick\"");
        let text = render(&(line + "{\"tick\":")).unwrap();
        assert!(text.contains("Smoked meat"));
        assert!(!text.contains("</script><script>"));
        assert!(text.contains("\\u003c/script>"));
        assert!(render("{}\n").is_err());
    }
}
