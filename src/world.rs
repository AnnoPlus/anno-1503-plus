use crate::{Settings, format::*};
use anyhow::{Context, Result, ensure};
use serde::Serialize;
use std::path::Path;

#[derive(Clone, Debug, Serialize)]
pub struct Island {
    pub x: i32,
    pub y: i32,
    pub size: i32,
    pub climate: u8,
    pub grain: bool,
    pub seat: Option<u8>,
    pub port: Option<[i32; 2]>,
    pub minerals: Vec<u16>,
    pub coast: Vec<[i32; 3]>,
    #[serde(skip)]
    pub bytes: Vec<u8>,
}

// Fixed integer generator and ordering across Linux and Windows.
pub(crate) struct Random(pub(crate) u64);
impl Random {
    pub(crate) fn pick(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut v = self.0;
        v = (v ^ (v >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        v = (v ^ (v >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((v ^ (v >> 31)) % n as u64) as usize
    }
}
impl Island {
    fn near(&self, [x, y]: [i32; 2], margin: i32) -> bool {
        x > self.x - margin
            && x < self.x + self.size + margin
            && y > self.y - margin
            && y < self.y + self.size + margin
    }
    pub(crate) fn clear(&self, other: &Self) -> bool {
        !self.near(
            [other.x + other.size / 2, other.y + other.size / 2],
            other.size / 2 + 16,
        ) && self.port.is_none_or(|p| !other.near(p, 32))
            && other.port.is_none_or(|p| !self.near(p, 32))
    }
}
pub fn layout(s: &Settings) -> Result<Vec<Island>> {
    s.validate()?;
    let mut rng = Random(s.seed.into());
    if s.layout != 0 {
        return crate::geography::plan(s, &mut rng);
    }
    let mut islands = vec![];
    // Keep four human berths even with only two players in the lobby.
    let starts = [
        (0, 200, 248),
        (7, 824, 776),
        (8, 824, 248),
        (9, 200, 776),
        (1, 512, 200),
        (2, 512, 824),
        (3, 512, 512),
    ];
    for &(seat, cx, cy) in starts.iter().take(4 + s.ai as usize) {
        let jitter = |rng: &mut Random| (rng.pick(11) as i32 - 5) * 8;
        let x = cx + jitter(&mut rng);
        let y = cy + jitter(&mut rng);
        let port = if x < 512 { [x + 96, y] } else { [x - 96, y] };
        let climate = if matches!(seat, 8 | 9 | 3) { 3 } else { 2 };
        islands.push(Island {
            x: x - 64,
            y: y - 64,
            size: 128,
            climate,
            grain: true,
            seat: Some(seat),
            port: Some(port),
            minerals: vec![],
            coast: vec![],
            bytes: vec![],
        });
    }
    let homes = islands.len();
    let climates = [
        4, 5, 1, 0, 4, 5, 2, 3, 1, 0, 4, 5, 2, 3, 4, 5, 1, 0, 4, 5, 2, 3, 4, 5, 1, 0, 4, 5,
    ];
    for (i, &climate) in climates.iter().enumerate().take(s.count as usize - homes) {
        let size = if climate < 2 {
            80
        } else if i < 2 {
            128
        } else if rng.pick(2) == 0 {
            64
        } else {
            80
        };
        let grain = climate != 0
            && match s.food {
                0 => true,
                1 => i % 3 == 0,
                _ => false,
            };
        let mut candidate = Island {
            x: 0,
            y: 0,
            size,
            climate,
            grain,
            seat: None,
            port: None,
            minerals: vec![],
            coast: vec![],
            bytes: vec![],
        };
        let range = ((1024 - size - 48) / 8) as usize;
        let placed = (0..4000).any(|_| {
            candidate.x = 24 + rng.pick(range) as i32 * 8;
            candidate.y = 24 + rng.pick(range) as i32 * 8;
            islands.iter().all(|other| other.clear(&candidate))
        });
        ensure!(placed, "No open water for this layout. Change the seed.");
        islands.push(candidate);
    }
    ensure!(
        islands
            .iter()
            .enumerate()
            .all(|(i, a)| islands[..i].iter().all(|b| a.clear(b))),
        "Overlapping start. Change the seed."
    );
    Ok(islands)
}

pub fn generate(root: &Path, s: &Settings, ware: &[u8], regional: bool) -> Result<Vec<Island>> {
    let mut islands = layout(s)?;
    let mut rng = Random(u64::from(s.seed) ^ 0x1524);
    let mut pool: Vec<_> = include_str!("islands.txt")
        .lines()
        .map(|line| {
            let mut row = line.split_whitespace();
            let c = row.next().unwrap().parse::<u8>().unwrap();
            let w = row.next().unwrap().parse::<i32>().unwrap();
            let n = row.next().unwrap().parse::<usize>().unwrap();
            (c, w, n, row.next().unwrap(), row.next().unwrap())
        })
        .collect();
    for (i, island) in islands.iter_mut().enumerate() {
        let available: Vec<_> = pool
            .iter()
            .enumerate()
            .filter(|(_, r)| r.0 == island.climate && r.1 == island.size)
            .map(|(index, _)| index)
            .collect();
        ensure!(!available.is_empty(), "No matching island available");
        let mut candidates = available;
        let (slots, source, path) = loop {
            ensure!(
                !candidates.is_empty(),
                "No suitable start or deposit template"
            );
            let at = candidates.swap_remove(rng.pick(candidates.len()));
            let (_, _, slots, digest, path) = pool[at];
            if s.layout != 0
                && island.seat.is_none()
                && island.size == 128
                && island.climate == 2
                && slots < 3
            {
                continue;
            }
            let source = stock(root, path, digest)?;
            if s.layout != 0 && island.seat.is_some() {
                let outer = records(&source[16..16 + int(&source, 12) as usize])?;
                let fields = records(&one(&outer, "INSEL5")?[12..])?;
                // Count the same land samples as the coastline preview. A
                // template's outer width alone is a poor measure of land.
                let area: usize = fields
                    .iter()
                    .filter(|(k, _)| *k == "HEIGHT")
                    .map(|(_, data)| data[6..].iter().filter(|&&height| height >= 48).count())
                    .sum();
                if !(7500..=8350).contains(&area) {
                    continue;
                }
            }
            pool.swap_remove(at);
            break (slots, source, path);
        };
        // Give every home iron, and scatter other native resources by climate.
        let minerals: &[u16] = match island.climate {
            0 => &[],
            1 => &[1562, 1661],
            2 => &[1661, 1562, 1564],
            3 => &[1661],
            4 => &[1561, 1661],
            _ => &[1563, 1561, 1661],
        };
        island.minerals = minerals[..slots.min(minerals.len())].to_vec();
        if s.layout != 0 && island.seat.is_some() {
            ensure!(slots >= 2, "Home missing iron or salt");
            island.minerals.truncate(2);
        } else if island.climate == 2 && i % 2 == 1 && slots == 2 {
            island.minerals[1] = 1564;
        }
        island.bytes = transform(&source, island, ware, regional)
            .with_context(|| format!("Building {path}"))?;
    }
    Ok(islands)
}

fn transform(src: &[u8], island: &mut Island, ware: &[u8], regional: bool) -> Result<Vec<u8>> {
    let end = 16 + int(src, 12) as usize;
    let outer = records(&src[16..end])?;
    ensure!(one(&outer, "WARETYPE")? == ware, "Unexpected goods table");
    let payload = one(&outer, "INSEL5")?;
    let mut body = vec![0; 12];
    body[4..8].copy_from_slice(&payload[4..8]);
    let fields = records(&payload[12..])?;
    ensure!(
        one(&fields, "INFO")?[0] == island.climate
            && word(&body, 4) as i32 == island.size
            && word(&body, 6) == word(&body, 4),
        "Unexpected island shape"
    );
    for (tag, field) in fields {
        match tag {
            "DISCOVER" | "PROD2" | "KONTORID" => continue,
            "ANBAU" => {
                let mut crops = Vec::new();
                let mut mask = [0, 0x1009, 0x1949, 0x106b, 0x16b9, 0x104d][island.climate as usize];
                // Northern homes have hops and herbs. Warm regions monopolise
                // grapes, cane, silk and spices. Prairie supplies cotton.
                if regional {
                    mask &= match island.climate {
                        2 => !0x40, // vineyards
                        3 => !0x08, // flax
                        4 => !0x20, // cotton
                        5 => !0x08, // flax
                        _ => !0,
                    };
                }
                if !island.grain {
                    mask &= !1;
                }
                for (idx, name) in field.split(|b| *b == 0).enumerate() {
                    if mask & (1 << idx) != 0 {
                        crops.extend(name);
                        crops.push(0);
                    }
                }
                ensure!(
                    crops.starts_with(b"GETREIDE\0") == island.grain,
                    "Unexpected crop table"
                );
                write(&mut body, tag, &crops);
                continue;
            }
            "OCCUR" => {
                let mut ores = island.minerals.iter();
                let mut items = field;
                let mut out = Vec::new();
                while !items.is_empty() {
                    ensure!(items.starts_with(b"ENTRY2"), "Unknown deposit");
                    let n = 8 + word(items, 6) as usize;
                    let mut row = items[..n].to_vec();
                    items = &items[n..];
                    let id = int(&row, 8);
                    match (id >> 14) & 4095 {
                        1560..=1564 | 1661 => {
                            let Some(&next) = ores.next() else { continue };
                            put(&mut row, 8, (id & !(4095 << 14)) | ((next as u32) << 14));
                        }
                        1559 | 1565 => (),
                        _ => anyhow::bail!("Unknown resource"),
                    }
                    out.extend(row);
                }
                ensure!(ores.next().is_none(), "Missing deposit");
                write(&mut body, tag, &out);
                continue;
            }
            "HEIGHT" => {
                let x = word(field, 0) as i32;
                let y = word(field, 2) as i32;
                for (j, row) in field[6..].chunks_exact(field[4] as usize).enumerate() {
                    let mut start = None;
                    for (k, v) in row.iter().chain([&0u8]).enumerate() {
                        if *v >= 48 {
                            start.get_or_insert(k);
                        } else if let Some(first) = start.take() {
                            island
                                .coast
                                .push([x + first as i32, y + j as i32, (k - first) as i32]);
                        }
                    }
                }
            }
            "INFO" | "GFXID" | "GELAENDE" | "FRUCHTBAR" | "FLUESSE" | "BERGWERK2" => (),
            _ => anyhow::bail!("Unexpected island record {tag}"),
        }
        write(&mut body, tag, field);
    }
    let mut inner = wrap("WARETYPE", ware);
    write(&mut inner, "INSEL5", &body);
    let mut result = wrap("ANNO", &inner);
    result.extend(&src[end..]);
    Ok(result)
}
