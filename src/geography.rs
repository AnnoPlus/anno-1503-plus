//! P2 uses a bounded set of sea positions. The old P1 layouts and codes stay unchanged.
use crate::{
    Settings,
    world::{Island, Random},
};
use anyhow::{Result, ensure};
type Point = [i32; 2];

fn distance(a: Point, b: Point) -> i32 {
    (a[0] - b[0]).pow(2) + (a[1] - b[1]).pow(2)
}
fn island([x, y]: Point, size: i32, climate: u8) -> Island {
    Island {
        x: x - size / 2,
        y: y - size / 2,
        size,
        climate,
        grain: true,
        seat: None,
        port: None,
        minerals: vec![],
        coast: vec![],
        bytes: vec![],
    }
}
fn center(i: &Island) -> Point {
    [i.x + i.size / 2, i.y + i.size / 2]
}

pub(crate) fn plan(s: &Settings, rng: &mut Random) -> Result<Vec<Island>> {
    // 168 tiles between centers leaves at least 32 tiles between a ship
    // and an 80-tile neighbour. Reserve the four middle cells for open sea.
    let point = |x: i32, y: i32| [88 + 168 * x, 88 + 168 * y];
    let mut free = Vec::new();
    for x in 0..6 {
        for y in 0..6 {
            if s.layout != 3 || !(2..=3).contains(&x) || !(2..=3).contains(&y) {
                free.push(point(x, y));
            }
        }
    }
    let mut islands = Vec::new();
    let mut humans = [(1, 1), (4, 4), (4, 1), (1, 4)];
    if rng.pick(2) == 1 {
        humans.rotate_left(2);
    }
    if rng.pick(2) == 1 {
        humans.swap(0, 1);
        humans.swap(2, 3);
    }
    let mut ai = [(2, 0), (3, 5), (0, 3), (5, 2)];
    ai.rotate_left(rng.pick(4));
    let homes = 4 + s.ai as usize;
    for (seat, (x, y)) in [0, 7, 8, 9, 1, 2, 3]
        .into_iter()
        .zip(humans.into_iter().chain(ai))
        .take(homes)
    {
        let p = point(x, y);
        free.retain(|v| *v != p);
        let mut home = island(p, 128, 2);
        home.seat = Some(seat);
        home.port = Some([p[0] + if x < 3 { 96 } else { -96 }, p[1]]);
        islands.push(home);
    }
    // Reserve room for one large island each with gold, gems and marble.
    // The following three guarantee all six climates in every setting.
    let extra: &[u8] = match s.climate {
        1 => &[1, 2, 3, 1, 2, 0, 4, 5],
        2 => &[4, 5, 3, 4, 5, 2, 4, 5],
        _ => &[4, 5, 1, 3, 2, 0, 4, 5],
    };
    let mut used = [0; 6];
    for (index, climate) in [4, 5, 2, 3, 1, 0]
        .into_iter()
        .chain(extra.iter().copied().cycle())
        .take(s.count as usize - homes)
        .enumerate()
    {
        let n = &mut used[climate as usize];
        let size = if index < 3 {
            128
        } else if climate < 2 || *n % 2 == 1 {
            80
        } else {
            64
        };
        *n += 1;
        let mut choices = vec![];
        for (k, &p) in free.iter().enumerate() {
            let candidate = island(p, size, climate);
            if islands.iter().any(|a| !candidate.clear(a)) {
                continue;
            }
            let nearest = islands
                .iter()
                .map(|a| distance(center(a), p))
                .min()
                .unwrap();
            let score = match s.layout {
                1 => nearest,
                2 => -islands[..4]
                    .iter()
                    .map(|a| distance(center(a), p))
                    .min()
                    .unwrap(),
                _ => -distance([512, 512], p),
            };
            choices.push((score, rng.pick(1 << 16), k));
        }
        let (_, _, k) = choices
            .into_iter()
            .max()
            .ok_or_else(|| anyhow::anyhow!("No compatible sea position"))?;
        let p = free.swap_remove(k);
        let mut next = island(p, size, climate);
        // Keep a guaranteed fallback position for every future small island.
        // On dense maps never jitter a coast into the central shipping lane.
        if size < 128 && s.layout != 3 {
            let jitter = |rng: &mut Random| (rng.pick(5) as i32 - 2) * 8;
            let nearby = island([p[0] + jitter(rng), p[1] + jitter(rng)], size, climate);
            if islands.iter().all(|a| nearby.clear(a)) {
                next = nearby;
            }
        }
        next.grain = climate != 0
            && match s.food {
                0 => true,
                1 => index % 3 == 0,
                _ => false,
            };
        islands.push(next);
    }
    ensure!(
        islands.len() == s.count as usize
            && islands
                .iter()
                .enumerate()
                .all(|(k, a)| islands[..k].iter().all(|b| a.clear(b))),
        "Invalid island separation"
    );
    Ok(islands)
}

/// Only custom slots move. Keep all previously shared P1/P2 codes intact.
/// Reject landlocked starts and narrow ribbons of land. Check a straight
/// approach from the berth and contiguous land behind the first beach.
pub(crate) fn survey(islands: &mut [Island], seed: u32) -> Result<()> {
    let mut rng = Random(u64::from(seed) ^ 0x0015_0302);
    for i in 0..islands.len() {
        let home = &islands[i];
        let Some([px, old_y]) = home.port else {
            continue;
        };
        let size = home.size as usize;
        let mut land = vec![vec![false; size]; size];
        for &[x, y, n] in &home.coast {
            if let Some(row) = land.get_mut(y as usize) {
                for j in x..x + n {
                    if let Some(tile) = row.get_mut(j as usize) {
                        *tile = true;
                    }
                }
            }
        }
        let mut berths = Vec::new();
        ensure!(
            home.grain && home.minerals.contains(&1661) && home.minerals.contains(&1562),
            "Founding islands require grain, iron and salt"
        );
        for y in 4..size - 4 {
            let from_west = px < home.x;
            let shore = |line: usize| {
                (0..size).find(|&x| land[line][if from_west { x } else { size - 1 - x }])
            };
            if let Some(x) = shore(y)
                && x + 8 < size
                && (y - 2..=y + 2).all(|row| {
                    shore(row).is_some_and(|q| q.abs_diff(x) <= 2)
                        && (x + 2..=x + 7)
                            .all(|col| land[row][if from_west { col } else { size - 1 - col }])
                })
            {
                // Prefer room for a hall, a road and a first neighbourhood.
                let space = (y - 4..=y + 4)
                    .map(|row| {
                        (x + 2..(x + 18).min(size))
                            .filter(|&col| land[row][if from_west { col } else { size - 1 - col }])
                            .count()
                    })
                    .sum::<usize>();
                let py = home.y + y as i32;
                if space >= 90
                    && islands.iter().enumerate().all(|(j, other)| {
                        i == j
                            || px <= other.x - 32
                            || px >= other.x + other.size + 32
                            || py <= other.y - 32
                            || py >= other.y + other.size + 32
                    })
                {
                    berths.push((space as i32 - (py - old_y).abs(), py));
                }
            }
        }
        ensure!(
            !berths.is_empty(),
            "No clear five-tile coastal approach for seat {:?}",
            home.seat
        );
        let (x, y) = (home.x, home.y);
        let py = berths.into_iter().max().unwrap().1;
        for _ in 0..12 {
            let dx = (rng.pick(3) as i32 - 1) * 8;
            let dy = (rng.pick(3) as i32 - 1) * 8;
            let home = &mut islands[i];
            home.x = x + dx;
            home.y = y + dy;
            home.port = Some([px + dx, py + dy]);
            if islands
                .iter()
                .enumerate()
                .all(|(j, a)| j == i || islands[i].clear(a))
            {
                break;
            }
            islands[i].x = x;
            islands[i].y = y;
            islands[i].port = Some([px, py]);
        }
    }
    Ok(())
}

// The parchment font has five unassigned Windows-1252 cells. One symbol
// per sector preserves the planned 6 x 6 layout, including the open sea.
pub(crate) fn chart(islands: &[Island], labels: [String; 6]) -> Vec<u8> {
    let mut grid = [[0x81; 6]; 6];
    for i in islands {
        let [x, y] = center(i).map(|v| (v as usize * 6 / 1024).min(5));
        grid[y][x] = match (i.seat, i.size) {
            (Some(0 | 7..=9), _) => 0x9d,
            (_, 128) => 0x90,
            (_, 80) => 0x8f,
            _ => 0x8d,
        };
    }
    let mut result = Vec::new();
    for (row, label) in grid.into_iter().zip(labels) {
        result.extend(b"<p>");
        result.extend(row);
        result.extend(b"    ");
        result.extend(label.as_bytes());
        result.extend(b"</p>");
    }
    result
}
