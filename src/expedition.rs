use crate::{
    Settings,
    format::*,
    world::{self, Island},
};
use anyhow::{Result, ensure};
use sha2::{Digest, Sha256};
use std::path::Path;

const BASE: &str = "Scenes/0500MultiEndlos/NewEarth.sze";
const MED: &str = "Languages/Eng/Scenes/0010SingleEndlos/03_1024_med_256.sze";
const HARD: &str = "Languages/Eng/Scenes/0010SingleEndlos/06_1024_heavy_256.sze";
// A separate Plus library copy keeps the original mission files outside
// Anno's scenario scanner. Both locations must pass the same stock hashes.
fn template(root: &Path, path: &str, digest: &str) -> Result<Vec<u8>> {
    if root.join(path).try_exists()? {
        stock(root, path, digest)
    } else {
        stock(&root.join("PlusBackups/WorldTemplates"), path, digest)
    }
}

const HUMANS: [u8; 4] = [0, 7, 8, 9];

pub struct Expedition {
    pub(crate) solo: bool,
    pub id: String,
    pub scene: Vec<u8>,
    pub islands: Vec<Island>,
    pub digest: String,
    pub settings: Settings,
}

// Copy only the short vessel, never the source player's controller or fog.
// Place an empty sister ship alongside the loaded one, with a unique ID.
fn add_tender(player: &mut Vec<u8>, donor: &[u8], seat: u8, islands: &[Island]) -> Result<()> {
    let end = 112 + word(donor, 110) as usize;
    let mut second = donor[..end].to_vec();
    second[116] = seat;
    move_ship(&mut second, islands, seat, 10, 80)?;
    second[112..114].copy_from_slice(&(32 + u16::from(seat)).to_le_bytes());
    ensure!(
        &second[128..136] == b"HEAD\0\0\x10\0",
        "Unexpected armament record"
    );
    // The small trader (1502) has no gun mounts. Its armed counterpart
    // (1504) has two cargo holds. Keep the donor name and route records.
    ensure!(&second[192..198] == b"PRIVAT", "Unexpected tender cargo");
    second[114..116].copy_from_slice(&1504u16.to_le_bytes());
    second[144] = 2;
    second[158..160].copy_from_slice(&16u16.to_le_bytes());
    second[160..176].fill(0);
    second.drain(176..192);
    let len = (second.len() - 112) as u16;
    second[110..112].copy_from_slice(&len.to_le_bytes());
    let [x, y] = islands
        .iter()
        .find(|i| i.seat == Some(seat))
        .unwrap()
        .port
        .unwrap();
    let y = if y > 512 { y - 6 } else { y + 6 };
    ensure!(
        islands
            .iter()
            .all(|i| x < i.x - 3 || x >= i.x + i.size + 3 || y < i.y - 3 || y >= i.y + i.size + 3),
        "Second berth obstructed"
    );
    put(&mut second, 124, (y as f32 + 0.5).to_bits());
    let pos = 112 + word(player, 110) as usize;
    player.splice(pos..pos, second[104..].iter().copied());
    Ok(())
}

fn move_ship(b: &mut [u8], islands: &[Island], seat: u8, food: u16, tools: u16) -> Result<()> {
    ensure!(
        b[104..110] == *b"SCHIFF"
            && word(b, 114) == 1502
            && int(b, 116) == seat as u32
            && b[152..160] == *b"WAREN\0\x20\0",
        "Unexpected trade ship"
    );
    let [x, y] = islands
        .iter()
        .find(|i| i.seat == Some(seat))
        .unwrap()
        .port
        .unwrap();
    put(b, 120, (x as f32 + 0.5).to_bits());
    put(b, 124, (y as f32 + 0.5).to_bits());
    for (hold, (good, tons)) in b[160..192].as_chunks_mut::<8>().0.iter_mut().zip([
        (42u16, 50),
        (26, food),
        (41, 50),
        (41, tools - 50),
    ]) {
        ensure!(word(hold, 0) == good, "Unexpected cargo");
        hold[2..4].copy_from_slice(&tons.to_le_bytes());
    }
    Ok(())
}

// Scenario cargo is decoded through this per-world ID-to-name dictionary.
// A numeric ID alone silently becomes an empty hold for a stock UNUSED entry.
fn food_names(wares: &[u8]) -> Result<Vec<u8>> {
    let mut names = wares.to_vec();
    for (id, name) in [(24, "WILD2"), (25, "BROT2"), (40, "KART2"), (45, "MEAT2")] {
        let marker = [id, 0, b'U', b'N', b'U', b'S', b'E', b'D', 0];
        let at = names
            .windows(marker.len())
            .position(|v| v == marker)
            .ok_or_else(|| anyhow::anyhow!("Missing food slot {id}"))?;
        names.splice(at + 2..at + 8, name.bytes());
    }
    Ok(names)
}

fn player<'a>(rows: &Records<'a>, seat: u8, head: bool) -> &'a [u8] {
    rows.iter()
        .find(|(t, v)| *t == "SPIELER" && v[4] == seat && (v[8..12] == *b"HEAD") == head)
        .unwrap()
        .1
}

pub fn presets() -> [Settings; 3] {
    [
        Settings {
            seed: 1602,
            count: 16,
            ai: 0,
            food: 0,
            disasters: 2,
            gold: 50000,
            ..Settings::default()
        },
        Settings::default(),
        Settings {
            seed: 1701,
            count: 32,
            ai: 3,
            strength: 2,
            gold: 15000,
            food: 2,
            disasters: 0,
            ..Settings::default()
        },
    ]
}
pub fn solo_presets() -> [Settings; 3] {
    let mut worlds = presets();
    for (i, world) in worlds.iter_mut().enumerate() {
        world.layout = i as u8 + 1;
        world.climate = [0, 2, 1][i];
    }
    worlds
}

impl Expedition {
    pub fn title(&self) -> String {
        Self::name(self.settings, &self.id)
    }
    fn name(s: Settings, id: &str) -> String {
        if id == crate::slot::ID || id == crate::slot::SOLO {
            return "Plus - Custom".into();
        }
        if id.starts_with("Solo") {
            return match solo_presets().iter().position(|v| *v == s) {
                Some(0) => "Plus - First Harvest".into(),
                Some(1) => "Plus - Spice Coast".into(),
                Some(2) => "Plus - North Wind".into(),
                _ => format!("Plus - Seed {}", s.seed),
            };
        }
        match presets().iter().position(|v| *v == s) {
            Some(0) => "Plus - Safe Haven".into(),
            Some(1) => "Plus - Trade Winds".into(),
            Some(2) => "Plus - Iron Tide".into(),
            _ => format!("Plus - {} (2-4)", &id[2..8]),
        }
    }
    pub fn briefing(&self) -> Vec<u8> {
        let s = self.settings;
        let rivals = if s.ai == 0 {
            "No computer rivals".into()
        } else {
            format!(
                "{} computer rivals ({})",
                s.ai,
                ["Standard", "Hard", "Admiral"][s.strength as usize]
            )
        };
        let food = ["Abundant", "Regional", "Scarce"][s.food as usize];
        let weather =
            ["All disasters", "Fire and plague only", "No disasters"][s.disasters as usize];
        let name = if self.id == crate::slot::ID || self.id == crate::slot::SOLO {
            format!("{} - Seed {}", self.title(), s.seed)
        } else {
            self.title()
        };
        let id = &self.id;
        let mut geography = s.geography();
        if s.sea & 1 != 0 {
            geography.push_str(" Pirates.");
        }
        if s.sea & 2 != 0 {
            geography.push_str(" No free trader.");
        }
        if s.sea & 4 != 0 {
            geography.push_str(" Armed escort.");
        }
        if s.layout == 0 && (id == crate::slot::SOLO || id == crate::slot::ID) {
            let mut quarters = [0; 4];
            for i in &self.islands {
                let col = usize::from(i.x + i.size / 2 >= 512);
                let row = usize::from(i.y + i.size / 2 >= 512);
                quarters[row * 2 + col] += 1;
            }
            let [nw, ne, sw, se] = quarters;
            geography.push_str(&format!(
                " Islands by quarter - NW {nw}, NE {ne}, SW {sw}, SE {se}."
            ));
        }
        let staple = if self.solo && s == solo_presets()[1] {
            "potatoes"
        } else {
            "fish"
        };
        let advice = if self.id == crate::slot::SOLO {
            "<p>Choose an island with a clear approach. Deliver three foods including protein to advance.</p>"
        } else if self.solo {
            "<p>Unload your cargo. Build a food market near your homes. Any staple feeds pioneers. Add a second food and protein to advance.</p>\n  "
        } else {
            ""
        };
        let players = if self.solo {
            "Single player"
        } else {
            "2-4 players"
        };
        let mut html = format!(
            r#"<html>
<head>
<title>{id}</title>
</head>
<table>
 <tr>
  <td>
  <p><a name="{name}">{id}</a></p>
  </td>
  <td>
  <p>{name}</p>
  <p>{players}. {} islands. {rivals}.</p>
  <p>{food} harvests. Start with {} gold and {} tons of {staple}.</p>
  <p>{weather}.{geography}</p>
  {advice}</td>
 </tr>
</table>
<p>&nbsp;</p>
</html>
"#,
            s.count,
            s.gold,
            s.food_tons()
        )
        .replace('\n', "\r\n")
        .into_bytes();
        if s.layout != 0 && (id == crate::slot::ID || id == crate::slot::SOLO) {
            let at = html.windows(4).rposition(|w| w == b"<td>").unwrap() + 4;
            let at = at + html[at..].windows(4).position(|w| w == b"</p>").unwrap() + 4;
            let end = html.windows(5).rposition(|w| w == b"</td>").unwrap();
            let labels = [
                format!("{} islands", s.count),
                rivals,
                format!("{} gold", s.gold),
                format!("{} t of {staple}", s.food_tons()),
                format!("{food} harvests"),
                weather.into(),
            ];
            let mut chart = crate::geography::chart(&self.islands, labels);
            chart.extend(format!("<p>{geography}</p>").as_bytes());
            html.splice(at..end, chart);
        }
        html
    }
    pub fn build(root: &Path, s: Settings) -> Result<Self> {
        Self::generate(root, s, false)
    }
    pub(crate) fn generate(root: &Path, s: Settings, live: bool) -> Result<Self> {
        Self::compose(root, s, live, false, true)
    }
    pub fn solo(root: &Path, s: Settings) -> Result<Self> {
        Self::compose(root, s, false, true, true)
    }
    pub(crate) fn compose(
        root: &Path,
        s: Settings,
        live: bool,
        solo: bool,
        traders: bool,
    ) -> Result<Self> {
        s.validate()?;
        let traders = traders && s.sea & 2 == 0;
        let pirates = s.sea & 1 != 0;
        let source = template(
            root,
            BASE,
            "29a9edee36b319f56fa71124a4222a7c3bacccdfb0efdc2436acdd91de99b2a7",
        )?;
        let medium = template(
            root,
            MED,
            "22a6ccbe68b1e21f8610f494866cb1affd693d7e833106ab73de586e80967719",
        )?;
        let hard = template(
            root,
            HARD,
            "884ca992e8c88feba47565185ebc6ff0e89de44e0d4745bad406834b93516c9b",
        )?;
        let base = scene(&source, "ANNO")?;
        let ships = scene(&medium, "ANNOADDON1")?;
        let opponents = scene(if s.strength > 0 { &hard } else { &medium }, "ANNOADDON1")?;
        let mut islands =
            world::generate(root, &s, one(&base, "WARETYPE")?, live && s.layout != 0)?;
        if live && s.layout != 0 {
            crate::geography::survey(&mut islands, s.seed)?;
        }
        // Anno indexes the slot at startup. Keep the identity constant while the
        // LAN worker replaces the generated contents before lobby creation.
        let identity = if live && solo {
            crate::slot::SOLO.into()
        } else if solo {
            format!("solo/{}", s.recipe())
        } else if live {
            crate::slot::ID.into()
        } else {
            s.recipe()
        };
        let guid = Sha256::digest(if traders && !live {
            format!("venice/{identity}")
        } else {
            identity
        });
        let id = if live && solo {
            crate::slot::SOLO.into()
        } else if solo {
            // Keep the 22-character briefing filename in the stock human quest.
            format!("Solo{}", hex::encode(&guid[..7]))
        } else if live {
            crate::slot::ID.into()
        } else {
            format!("AP{}", &hex::encode(guid)[..10])
        };
        let mut table = one(&base, "COMPPROFIL2")?.to_vec();
        let other = one(&opponents, "COMPPROFIL2")?;
        let start = table.len() - 128;
        ensure!(table[..start] == other[..start], "Computer profiles differ");
        let tender = player(&ships, 4, false);
        let mut heads = Vec::new();
        let mut states = Vec::new();
        for seat in 1..=s.ai {
            let at = start + seat as usize * 4;
            put(&mut table, at, int(other, at));
            let mut head = player(&opponents, seat, true).to_vec();
            put(&mut head, 92, [5, 6, 8][seat as usize - 1]);
            put(&mut head, 20, s.gold + [0, 0, 20_000][s.strength as usize]);
            write(&mut heads, "SPIELER", &head);
            // Use the short trade ship record. The hard first ship carries private map state.
            let donor = player(&ships, seat, false);
            let mut ship = donor[..112 + word(donor, 110) as usize].to_vec();
            ship[112..114].copy_from_slice(&(25 + seat as u16).to_le_bytes());
            let boosted = s.strength == 2;
            move_ship(
                &mut ship,
                &islands,
                seat,
                if boosted { 50 } else { s.food_tons() },
                if boosted { 100 } else { 80 },
            )?;
            // Reduce the AI's initial approach to the coast while keeping
            // the human ships and existing LAN world codes unchanged.
            if solo {
                let home = islands.iter().find(|i| i.seat == Some(seat)).unwrap();
                let [x, _] = home.port.unwrap();
                let center = home.x + home.size / 2;
                let near = x + (center - x).signum() * 12;
                put(&mut ship, 120, (near as f32 + 0.5).to_bits());
            }
            let state = player(&opponents, seat, false);
            let control = &state[112 + word(state, 110) as usize..];
            ensure!(
                control.starts_with(b"COMP\0\0")
                    && int(control, 12) == seat as u32
                    && control.ends_with(b"SUSPEND=0\0"),
                "Invalid AI controller"
            );
            if s.sea & 4 != 0 {
                add_tender(&mut ship, tender, seat, &islands)?;
            }
            ship.extend(control);
            write(&mut states, "SPIELER", &ship);
        }

        // The free trader controller launches ships in open water when
        // settlements reach trading size. The stock LAN ship's position
        // belongs to New Earth, so use the shipless controller in both modes.
        if traders {
            let merchant = player(if solo { &ships } else { &base }, 5, true);
            let controller = player(&ships, 5, false);
            ensure!(
                int(merchant, 16) == 16
                    && controller[104..108] == *b"COMP"
                    && int(controller, 112) == 16
                    && int(controller, 116) == 5,
                "Unexpected Venetian controller"
            );
            write(&mut heads, "SPIELER", merchant);
            write(&mut states, "SPIELER", controller);
        }
        if pirates {
            let donor = if solo { &ships } else { &base };
            let head = player(donor, 6, true);
            let controller = player(donor, 6, false);
            ensure!(
                int(head, 16) == 15
                    && controller[104..108] == *b"COMP"
                    && int(controller, 112) == 15
                    && int(controller, 116) == 6,
                "Unexpected pirate controller"
            );
            write(&mut heads, "SPIELER", head);
            write(&mut states, "SPIELER", controller);
        }
        let mut data = Vec::new();
        let mut linked = false;
        let rows = if solo { ships } else { base };
        for (tag, raw) in rows {
            let mut value = raw.to_vec();
            match tag {
                "COMPPROFIL2" => value.clone_from(&table),
                "WARETYPE" if solo => value = food_names(raw)?,
                "GUID" => value.copy_from_slice(&guid[..16]),
                "ALIASNAME" => {
                    value.fill(0);
                    let name = Self::name(s, &id);
                    value[..name.len()].copy_from_slice(name.as_bytes());
                }
                "AUFTRAGTEXT" => value = format!("{id}.htm\0").into_bytes(),
                "HEAD" => {
                    value[16] = [0, 0x86, 0x8e][s.disasters as usize];
                    if solo {
                        value[9] = s.ai;
                    }
                }
                "SPIELER" => {
                    let seat = raw[4];
                    if seat != 31 && (!HUMANS.contains(&seat) || (solo && seat != 0)) {
                        continue;
                    }
                    if seat != 31 {
                        if &raw[8..12] == b"HEAD" {
                            put(&mut value, 20, s.gold);
                            if solo {
                                let quest = b"1024 med 256_91006.htm";
                                let start =
                                    raw.windows(quest.len()).position(|v| v == quest).unwrap();
                                value[start..start + quest.len()]
                                    .copy_from_slice(format!("{id}.htm").as_bytes());
                            }
                        } else {
                            move_ship(&mut value, &islands, seat, s.food_tons(), 80)?;
                            if s.sea & 4 != 0 {
                                add_tender(&mut value, tender, seat, &islands)?;
                            }
                            if solo && s == solo_presets()[1] {
                                value[168..170].copy_from_slice(&40u16.to_le_bytes());
                            }
                        }
                    }
                }
                "INSELLNK" => {
                    if !linked {
                        data.extend(&heads);
                        for (i, island) in islands.iter().enumerate() {
                            let mut link = vec![];
                            for n in [island.x, island.y, island.size, island.size] {
                                link.extend((n as u16).to_le_bytes());
                            }
                            link.extend((i as u32 + 1).to_le_bytes());
                            link.extend(format!("{id}\\{i:02}.scp\0").as_bytes());
                            write(&mut data, "INSELLNK", &link);
                        }
                        linked = true;
                    }
                    continue;
                }
                "ROHSTOFF" | "SCHATZ" | "ERZE" => value.fill(0),
                "BIGBROTHER" => {
                    data.extend(&states);
                    value = std::str::from_utf8(raw)?
                        .split_inclusive('\n')
                        .filter(|line| {
                            if solo {
                                return (traders || !line.starts_with("\"VENEZIA"))
                                    && (pirates || !line.starts_with("\"PIRAT"))
                                    && !(s.ai + 1..=4)
                                        .any(|n| line.starts_with(&format!("\"CG0{n}\"")));
                            }
                            !line.starts_with("\"COM_NATIVE")
                                && (traders || !line.starts_with("\"VENEZIANER"))
                                && (pirates || !line.starts_with("\"PIRAT"))
                        })
                        .collect::<String>()
                        .into_bytes();
                }
                _ => (),
            }
            write(&mut data, tag, &value);
        }
        let outer = if solo { "ANNOADDON1" } else { "ANNO" };
        let bytes = wrap(outer, &wrap("SCENE", &data));
        let check = scene(&bytes, outer)?;
        let seats = if solo { 2 } else { 5 };
        ensure!(
            check.iter().filter(|(k, _)| *k == "SPIELER").count()
                == 2 * (seats + s.ai as usize + usize::from(traders) + usize::from(pirates))
                && linked,
            "Incomplete roster"
        );
        let mut h = Sha256::new();
        h.update(&bytes);
        for island in &islands {
            h.update(Sha256::digest(&island.bytes));
        }
        Ok(Self {
            solo,
            id,
            scene: bytes,
            islands,
            digest: hex::encode(h.finalize()),
            settings: s,
        })
    }
    pub fn code(&self) -> String {
        let mut recipe = self.settings.recipe();
        if self.solo {
            recipe.replace_range(..1, "S");
        }
        format!("{}-{}", recipe, &self.digest[..16])
    }
}
