pub use format::{sha, stock};
pub mod expedition;
mod format;
mod geography;
pub mod install;
pub mod slot;
mod world;
use anyhow::{Result, ensure};
pub use expedition::Expedition;
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Settings {
    seed: u32,
    count: u8,
    ai: u8,
    strength: u8,
    gold: u32,
    food: u8,
    disasters: u8,
    #[serde(default)]
    layout: u8,
    #[serde(default)]
    climate: u8,
    /// Bit 0 pirates, bit 1 no Venetian trader, bit 2 second ship.
    #[serde(default)]
    sea: u8,
}
impl Default for Settings {
    fn default() -> Self {
        Self {
            seed: 1503,
            count: 24,
            ai: 2,
            strength: 1,
            gold: 30000,
            food: 1,
            disasters: 1,
            layout: 0,
            climate: 0,
            sea: 0,
        }
    }
}
impl Settings {
    fn validate(&self) -> Result<()> {
        ensure!(
            matches!(self.count, 16 | 24 | 32)
                && self.ai <= 3
                && self.strength <= 2
                && matches!(self.gold, 15000 | 30000 | 50000)
                && self.food <= 2
                && self.disasters <= 2
                && self.layout <= 3
                && self.sea < 8
                && self.climate <= 2
                && (self.layout != 0 || self.climate == 0),
            "Unsupported world options"
        );
        Ok(())
    }
    fn food_tons(&self) -> u16 {
        [50, 25, 10][self.food as usize]
    }
    fn recipe(&self) -> String {
        let classic = format!(
            "P1-{}-{}-{}-{}-{}-{}-{}",
            self.seed, self.count, self.ai, self.strength, self.gold, self.food, self.disasters
        );
        if self.sea != 0 {
            format!(
                "P3{}-{}-{}-{}",
                &classic[2..],
                self.layout,
                self.climate,
                self.sea
            )
        } else if self.layout == 0 {
            classic
        } else {
            format!("P2{}-{}-{}", &classic[2..], self.layout, self.climate)
        }
    }
    fn geography(&self) -> String {
        if self.layout == 0 {
            return String::new();
        }
        let shape = ["Classic", "Even spread", "Archipelago", "Open sea"][self.layout as usize];
        let regions = ["mixed climates", "cool climates", "warm climates"][self.climate as usize];
        format!(" {shape}, {regions}.")
    }
}
pub fn from_code(root: &Path, code: &str) -> Result<Expedition> {
    let v: Vec<_> = code.trim().split('-').collect();
    ensure!(
        matches!(
            (v.len(), v[0]),
            (9, "P1" | "S1") | (11, "P2" | "S2") | (12, "P3" | "S3")
        ),
        "Paste a complete LAN or solo world code"
    );
    let s = Settings {
        seed: v[1].parse()?,
        count: v[2].parse()?,
        ai: v[3].parse()?,
        strength: v[4].parse()?,
        gold: v[5].parse()?,
        food: v[6].parse()?,
        disasters: v[7].parse()?,
        layout: if v.len() >= 11 { v[8].parse()? } else { 0 },
        climate: if v.len() >= 11 { v[9].parse()? } else { 0 },
        sea: if v.len() == 12 { v[10].parse()? } else { 0 },
    };
    let solo = v[0].starts_with('S');
    let world = Expedition::compose(root, s, false, solo, true)?;
    if world.code() == code.trim() {
        return Ok(world);
    }
    // Older codes still reproduce their exact ship and faction roster.
    let world = Expedition::compose(root, s, false, solo, false)?;
    ensure!(
        world.code() == code.trim(),
        "World code mismatch. Check the code, Plus version and game files."
    );
    Ok(world)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::format::{int, one, records, scene, word, wrap};
    use std::{collections::HashSet, fs};
    #[test]
    fn rejects_corruption() {
        let data = wrap("SCENE", b"data");
        for i in 1..data.len() {
            assert!(records(&data[..i]).is_err());
        }
        assert!(one(&records(&data.repeat(2)).unwrap(), "SCENE").is_err());
        assert!(
            Settings {
                ai: 4,
                ..Settings::default()
            }
            .validate()
            .is_err()
        );
        assert!(from_code(Path::new("."), "P1-1-24-9-1-30000-0-0-bad").is_err());
    }
    #[test]
    fn many_layouts() -> Result<()> {
        for seed in 0..4000 {
            let s = Settings {
                seed,
                ai: (seed % 4) as u8,
                count: [16, 24, 32][seed as usize % 3],
                ..Settings::default()
            };
            let islands = world::layout(&s)?;
            assert_eq!(islands.len(), s.count as usize);
            for a in &islands {
                assert!(a.x >= 16 && a.y >= 16 && a.x + a.size <= 1008 && a.y + a.size <= 1008);
                if let Some([x, y]) = a.port {
                    for b in &islands {
                        assert!(
                            x < b.x - 24
                                || y < b.y - 24
                                || x >= b.x + b.size + 24
                                || y >= b.y + b.size + 24
                        );
                    }
                }
            }
        }
        Ok(())
    }
    fn check_trader(rows: &format::Records, alias: &str) -> Result<()> {
        let players: Vec<_> = rows
            .iter()
            .filter(|(k, p)| *k == "SPIELER" && int(p, 4) == 5)
            .map(|(_, p)| *p)
            .collect();
        assert_eq!(players.len(), 2);
        let merchant = players[0];
        assert_eq!(&merchant[8..12], b"HEAD");
        assert_eq!(int(merchant, 16), 16);
        let name = format!("{alias}\0");
        assert!(merchant.windows(name.len()).any(|s| s == name.as_bytes()));
        let script = std::str::from_utf8(one(rows, "BIGBROTHER")?)?;
        assert_eq!(
            script
                .lines()
                .filter(|l| *l == format!("\"{alias}\" 5"))
                .count(),
            1
        );
        let state = players[1];
        assert_eq!(&state[104..108], b"COMP");
        assert_eq!((int(state, 112), int(state, 116)), (16, 5));
        assert!(state.ends_with(b"SUSPEND=0\0"));
        Ok(())
    }

    #[test]
    #[ignore = "requires local Steam game"]
    fn native_matrix() -> Result<()> {
        let root = install::locate()?;
        install::validate(&root)?;
        for seed in 0..120 {
            let s = Settings {
                seed,
                ai: (seed % 4) as u8,
                count: [16, 24, 32][seed as usize % 3],
                strength: ((seed / 3) % 3) as u8,
                food: ((seed / 9) % 3) as u8,
                disasters: ((seed / 27) % 3) as u8,
                gold: [15000, 30000, 50000][seed as usize % 3],
                ..Settings::default()
            };
            let w = Expedition::build(&root, s)?;
            let rec = scene(&w.scene, "ANNO")?;
            check_trader(&rec, "VENEZIANER")?;
            let live = Expedition::generate(&root, s, true)?;
            assert_eq!(live.id, slot::ID);
            check_trader(&scene(&live.scene, "ANNO")?, "VENEZIANER")?;
            let profiles = one(&rec, "COMPPROFIL2")?;
            let mut ids = HashSet::new();
            let mut owners = HashSet::new();
            let mut brains = 0;
            let mut links = 0;
            for (tag, b) in rec {
                if tag == "INSELLNK" {
                    let island = &w.islands[links];
                    assert_eq!(&b[12..], format!("{}\\{links:02}.scp\0", w.id).as_bytes());
                    let root = records(&island.bytes[16..16 + int(&island.bytes, 12) as usize])?;
                    let fields = records(&one(&root, "INSEL5")?[12..])?;
                    assert_eq!(
                        one(&fields, "ANBAU")?.starts_with(b"GETREIDE\0"),
                        island.grain
                    );
                    assert!(!island.coast.is_empty());
                    links += 1;
                }
                if tag != "SPIELER" || b.len() < 112 {
                    continue;
                }
                let seat = int(b, 4);
                if seat == 5 {
                    continue;
                }
                if b[8..12] == *b"HEAD" && seat != 31 {
                    assert_eq!(
                        int(b, 20),
                        s.gold
                            + if (1..=3).contains(&seat) && s.strength == 2 {
                                20000
                            } else {
                                0
                            }
                    );
                }
                if b[104..110] != *b"SCHIFF" {
                    continue;
                }
                assert!(ids.insert(word(b, 112)) && owners.insert(seat));
                assert_eq!(int(b, 116), seat);
                if (1..=3).contains(&seat) {
                    brains += 1;
                    assert!(b.ends_with(b"SUSPEND=0\0"));
                    let start = 112 + word(b, 110) as usize;
                    assert_eq!(&b[start..start + 4], b"COMP");
                    assert_eq!(int(b, start + 12), seat);
                    let profile = int(profiles, profiles.len() - 128 + seat as usize * 4);
                    assert_eq!(
                        profile,
                        if s.strength > 0 { [4, 0, 5] } else { [1, 6, 9] }[seat as usize - 1]
                    );
                } else {
                    assert_eq!(word(b, 170), s.food_tons());
                }
            }
            assert_eq!(links, s.count as usize);
            assert_eq!(brains, s.ai);
            assert_eq!(owners.len(), 4 + s.ai as usize);
        }
        Ok(())
    }
    #[test]
    #[ignore = "requires local Steam game"]
    fn solo_worlds() -> Result<()> {
        let root = install::locate()?;
        let temp = tempfile::tempdir()?;
        let path = temp.path().canonicalize()?;
        fs::create_dir_all(path.join("Languages/Eng/Scenes/0010SingleEndlos"))?;
        fs::create_dir(path.join("Scenes"))?;
        for s in expedition::solo_presets().into_iter().chain([Settings {
            ai: 1,
            ..Settings::default()
        }]) {
            let w = Expedition::solo(&root, s)?;
            let lan = Expedition::build(&root, s)?;
            assert_ne!(w.id, lan.id);
            assert_eq!(from_code(&root, &w.code())?.scene, w.scene);
            assert!(from_code(&root, &w.code().replacen('S', "P", 1)).is_err());
            let rows = scene(&w.scene, "ANNOADDON1")?;
            check_trader(&rows, "VENEZIA01")?;
            let wares = one(&rows, "WARETYPE")?;
            for item in [
                b"\x18\0WILD2\0",
                b"\x19\0BROT2\0",
                b"\x28\0KART2\0",
                b"\x2d\0MEAT2\0",
            ] {
                assert!(wares.windows(item.len()).any(|x| x == item));
            }
            let head = one(&rows, "HEAD")?;
            assert_eq!((head[8], head[10]), (0, 1));
            let brief = format!("{}.htm\0", w.id);
            assert_eq!(one(&rows, "AUFTRAGTEXT")?, brief.as_bytes());
            assert!(rows.iter().any(|(key, v)| *key == "SPIELER"
                && v[4] == 0
                && v.windows(brief.len()).any(|x| x == brief.as_bytes())));
            let mut owners = Vec::new();
            for (_, v) in rows
                .iter()
                .filter(|(k, v)| *k == "SPIELER" && v.get(104..110) == Some(b"SCHIFF"))
            {
                owners.push(v[4]);
                let potato_start = v[4] == 0 && s == expedition::solo_presets()[1];
                assert_eq!(word(v, 168), if potato_start { 40 } else { 26 });
                assert_eq!(int(v, 116), u32::from(v[4]));
                assert!(v.ends_with(b"SUSPEND=0\0"));
            }
            assert_eq!(owners, (0..=s.ai).collect::<Vec<_>>());
            assert!(
                w.islands
                    .iter()
                    .zip(lan.islands)
                    .all(|(a, b)| a.bytes == b.bytes)
            );
            w.install(&path)?;
            w.verify(&path)?;
            w.remove(&path)?;
        }
        Ok(())
    }

    #[test]
    #[ignore = "requires local Steam game"]
    fn lifecycle() -> Result<()> {
        let root = install::locate()?;
        let w = Expedition::build(&root, Settings::default())?;
        let second = from_code(&root, &w.code())?;
        assert_eq!(w.digest, second.digest);
        assert!(from_code(&root, &format!("{}x", w.code())).is_err());
        let tmp = tempfile::tempdir()?;
        let path = tmp.path().canonicalize()?;
        let base = path.join("Scenes/0500MultiEndlos");
        fs::create_dir_all(&base)?;
        let original = base.join("NewEarth.sze");
        fs::write(&original, b"original")?;
        let cache = path.join("Scenes/Scenes.cach");
        fs::write(&cache, b"unknown")?;
        assert!(w.install(&path).is_err());
        assert_eq!(fs::read(&cache)?, b"unknown");
        let index = wrap("ENTRY", &[0; 384]);
        fs::write(&cache, &index)?;
        w.install(&path)?;
        assert!(!cache.exists());
        let backup = fs::read_dir(path.join("PlusBackups"))?
            .next()
            .unwrap()?
            .path();
        assert_eq!(fs::read(backup)?, index);
        assert_eq!(w.catalogued(&path)?, None);
        let mut entry = [0; 384];
        entry[0] = 5;
        entry[2] = 2;
        entry[3] = 4;
        entry[8..24].copy_from_slice(one(&scene(&w.scene, "ANNO")?, "GUID")?);
        entry[72..88].copy_from_slice(format!("{}.sze", w.id).as_bytes());
        fs::write(&cache, wrap("ENTRY", &entry))?;
        assert_eq!(w.catalogued(&path)?, Some(true));
        entry[8] ^= 1;
        fs::write(&cache, wrap("ENTRY", &entry))?;
        assert_eq!(w.catalogued(&path)?, Some(false));
        second.install(&path)?;
        fs::write(w.path(&path), b"tamper")?;
        assert!(w.install(&path).is_err());
        assert!(w.remove(&path).is_err());
        fs::write(w.path(&path), &w.scene)?;
        w.remove(&path)?;
        assert_eq!(fs::read(original)?, b"original");
        assert_eq!(fs::read_dir(base)?.count(), 1);
        Ok(())
    }

    #[test]
    fn p2_open_water() -> Result<()> {
        for seed in 0..10_800 {
            let s = Settings {
                seed,
                layout: 1 + (seed % 3) as u8,
                climate: ((seed / 3) % 3) as u8,
                ai: ((seed / 9) % 4) as u8,
                count: [16, 24, 32][(seed / 36 % 3) as usize],
                ..Settings::default()
            };
            let map = world::layout(&s)?;
            assert_eq!(map.len(), s.count as usize);
            assert_eq!(
                map.iter().filter(|a| a.port.is_some()).count(),
                4 + s.ai as usize
            );
            for (k, a) in map.iter().enumerate() {
                assert!(a.x >= 16 && a.y >= 16 && a.x + a.size <= 1008 && a.y + a.size <= 1008);
                if s.layout == 3 {
                    assert!(a.x + a.size <= 320 || a.y + a.size <= 320 || a.x >= 696 || a.y >= 696);
                }
                for b in &map[..k] {
                    assert!(
                        a.x + a.size + 16 <= b.x
                            || b.x + b.size + 16 <= a.x
                            || a.y + a.size + 16 <= b.y
                            || b.y + b.size + 16 <= a.y
                    );
                }
                if let Some([x, y]) = a.port {
                    for b in &map {
                        assert!(
                            x <= b.x - 32
                                || y <= b.y - 32
                                || x >= b.x + b.size + 32
                                || y >= b.y + b.size + 32
                        );
                    }
                }
            }
        }
        Ok(())
    }

    #[test]
    #[ignore = "requires local Steam game and a C compiler"]
    fn generated_landfalls() -> Result<()> {
        use std::io::{BufWriter, Write};
        use std::process::{Command, Stdio};
        let root = install::locate()?;
        let exe = std::env::current_exe()?.with_file_name(format!(
            "landfall-{}{}",
            std::process::id(),
            std::env::consts::EXE_SUFFIX
        ));
        ensure!(
            Command::new("cc")
                .args(["-std=c11", "-O2", "dev/test_landfall.c", "-o"])
                .arg(&exe)
                .status()?
                .success(),
            "Cannot compile landfall check"
        );
        let mut child = Command::new(&exe).stdin(Stdio::piped()).spawn()?;
        let mut input = BufWriter::new(child.stdin.take().unwrap());
        let mut total = 0;
        for seed in [0, 1503, 1602, 1701, 7628, u32::MAX] {
            for layout in 1..=3 {
                for climate in 0..=2 {
                    let settings = Settings {
                        seed,
                        layout,
                        climate,
                        ai: 3,
                        count: [16, 24, 32][climate as usize],
                        ..Settings::default()
                    };
                    let world = Expedition::generate(&root, settings, true)?;
                    for a in world.islands.iter().filter(|a| a.seat.is_some()) {
                        let [x, y] = a.port.unwrap();
                        assert_eq!((a.climate, a.size), (2, 128));
                        writeln!(
                            input,
                            "{seed} {layout} {} {} {} {} {}",
                            a.seat.unwrap(),
                            a.x,
                            a.y,
                            y - a.y,
                            i32::from(x < a.x)
                        )?;
                        let mut land = [[b'.'; 128]; 128];
                        for &[x, y, length] in &a.coast {
                            if let Some(row) = land.get_mut(y as usize) {
                                for i in x..x + length {
                                    if let Some(tile) = row.get_mut(i as usize) {
                                        *tile = b'#';
                                    }
                                }
                            }
                        }
                        for row in land {
                            input.write_all(&row)?;
                            input.write_all(b"\n")?;
                        }
                        total += 1;
                    }
                }
            }
        }
        input.flush()?;
        drop(input);
        let result = child.wait()?;
        fs::remove_file(exe)?;
        assert_eq!(total, 378);
        ensure!(result.success(), "Landfall check failed");
        Ok(())
    }

    #[test]
    #[ignore = "requires local Steam game"]
    fn new_geographies() -> Result<()> {
        let root = install::locate()?;
        let legacy = from_code(&root, "P1-1503-24-2-1-30000-1-1-fb769869c35ed83c")?;
        assert_eq!(legacy.title(), "Plus - Trade Winds");
        let solo = from_code(&root, "S2-1503-24-2-1-30000-1-1-2-2-c6d6fe59ad70dbc1")?;
        assert_ne!(solo.id, Expedition::solo(&root, solo.settings)?.id);
        assert!(
            scene(&solo.scene, "ANNOADDON1")?
                .iter()
                .all(|(k, p)| *k != "SPIELER" || int(p, 4) != 5)
        );
        let mut outcomes = HashSet::new();
        for case in 0..324u32 {
            let s = Settings {
                seed: [0, u32::MAX, 7628][(case / 108) as usize],
                layout: 1 + (case % 3) as u8,
                climate: ((case / 3) % 3) as u8,
                ai: ((case / 9) % 4) as u8,
                count: [16, 24, 32][(case / 36 % 3) as usize],
                food: (case / 108) as u8,
                ..Settings::default()
            };
            let w = Expedition::build(&root, s)?;
            assert!(outcomes.insert(w.digest.clone()));
            let replay = from_code(&root, &w.code())?;
            assert_eq!(w.digest, replay.digest);
            let mut climates = HashSet::new();
            let mut ores = HashSet::new();
            for a in &w.islands {
                climates.insert(a.climate);
                ores.extend(a.minerals.iter().copied());
                if a.seat.is_some() {
                    assert!(a.grain && a.climate == 2);
                    assert_eq!(a.minerals, [1661, 1562]);
                    let area: i32 = a.coast.iter().map(|r| r[2]).sum();
                    assert!((7500..=8350).contains(&area));
                }
            }
            assert_eq!(climates.len(), 6);
            assert_eq!(ores, HashSet::from([1661, 1561, 1562, 1563, 1564]));
        }
        Ok(())
    }
}
