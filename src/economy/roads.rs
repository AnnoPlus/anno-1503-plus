//! On-demand, read-only comparison. Never scan maps in the recording loop.
use super::{CITY, Game, PLAYER, num, ptr, word};
use anyhow::{Result, ensure};
use std::collections::VecDeque;
use std::os::unix::fs::FileExt;
use std::path::Path;

fn distances(tiles: &[u16], width: usize) -> Vec<u16> {
    let mut dist = vec![u16::MAX; tiles.len()];
    let mut queue = VecDeque::new();
    for (i, &id) in tiles.iter().enumerate() {
        if matches!(id, 1301 | 1303 | 1305) {
            dist[i] = 0;
            queue.push_back(i);
        }
    }
    while let Some(i) = queue.pop_front() {
        for j in [i.wrapping_sub(width), i + width, i.wrapping_sub(1), i + 1] {
            if j < tiles.len()
                && (i % width).abs_diff(j % width) <= 1
                && dist[j] == u16::MAX
                && matches!(tiles[j], 2500..=2515 | 2520..=2535)
            {
                dist[j] = dist[i] + 1;
                queue.push_back(j);
            }
        }
    }
    dist
}

// Walk clockwise from the north edge. Door bits run in increasing
// map coordinates, so the bottom and left edges are read in reverse.
fn frontage(
    dist: &[u16],
    width: usize,
    origin: (usize, usize),
    size: (usize, usize),
    turn: usize,
    doors: &[u8],
) -> (u16, u16) {
    let (x, y) = origin;
    let (w, h) = size;
    let mut current = u16::MAX;
    let mut any = u16::MAX;
    for side in 0..4 {
        let n = if side % 2 == 0 { w } else { h };
        let original = (side + turn) % 4;
        for i in 0..n {
            let (a, b) = match side {
                0 => (x + i, y - 1),
                1 => (x + w, y + i),
                2 => (x + w - 1 - i, y + h),
                _ => (x - 1, y + h - 1 - i),
            };
            let d = dist[b * width + a];
            if d == 0 {
                continue;
            } // touching a hall is not a road
            any = any.min(d);
            let bit = if original < 2 { i } else { n - 1 - i };
            if doors[original] & (1 << bit) != 0 {
                current = current.min(d);
            }
        }
    }
    (current, any)
}

pub fn audit(root: &Path) -> Result<()> {
    let game = Game::open(root)?;
    let (world, _, towns) = game.world()?;
    for (index, island, city) in towns {
        let c = game.read::<0x2f0>(city)?;
        if ptr(&c, 0) != game.base + CITY || ptr(&c, 32) != island {
            continue;
        }
        let owner = game.read::<24>(ptr(&c, 40))?;
        let seat = num(&owner, 8);
        if ptr(&owner, 0) != game.base + PLAYER || ptr(&owner, 16) != world || seat > 3 {
            continue;
        }
        let header = game.read::<24>(island)?;
        let (w, h) = (word(&header, 12) as usize, word(&header, 14) as usize);
        ensure!(
            (3..=256).contains(&w) && (3..=256).contains(&h),
            "Invalid island"
        );
        let mut map = vec![0; 8 * w * h];
        game.file.read_exact_at(&mut map, ptr(&header, 16))?;
        let tiles = map
            .as_chunks::<8>()
            .0
            .iter()
            .map(|t| word(t, 0))
            .collect::<Vec<_>>();
        let dist = distances(&tiles, w);
        let (first, end) = (ptr(&c, 0x2e0), ptr(&c, 0x2e8));
        ensure!(
            end >= first && end - first <= 8192 * 8 && (end - first).is_multiple_of(8),
            "Invalid producers"
        );
        let (mut count, mut connected, mut extra, mut shorter, mut saved) = (0, 0, 0, 0, 0usize);
        for at in (first..end).step_by(8) {
            let job = game.pointer(at)?;
            if job == 0 {
                continue;
            }
            let b = game.read::<40>(job)?;
            if ptr(&b, 24) != city {
                continue;
            }
            let def = game.read::<0x1e8>(ptr(&b, 32))?;
            let turn = usize::from(b[16] & 3);
            let (mut a, mut d) = (usize::from(def[10]), usize::from(def[11]));
            if turn % 2 == 1 {
                std::mem::swap(&mut a, &mut d);
            }
            let (gx, gy) = (word(&b, 10), word(&b, 12));
            let x = usize::from(gx.saturating_sub(word(&header, 8)));
            let y = usize::from(gy.saturating_sub(word(&header, 10)));
            ensure!(
                x > 0
                    && y > 0
                    && x + a < w
                    && y + d < h
                    && (1..=8).contains(&a)
                    && (1..=8).contains(&d),
                "Unexpected producer footprint"
            );
            let (now, any) = frontage(&dist, w, (x, y), (a, d), turn, &def[0x1e4..]);
            count += 1;
            if now != u16::MAX {
                connected += 1;
                shorter += usize::from(any < now);
                saved += usize::from(now - any);
            } else {
                extra += usize::from(any != u16::MAX);
                let issue = if any == u16::MAX {
                    "no continuous road"
                } else {
                    "road against a wall"
                };
                println!(
                    "  Seat {seat} · {} at ({gx}, {gy}) · {issue}",
                    word(&def, 8)
                );
            }
        }
        ensure!(
            game.pointer(island + 104)? == city,
            "Town changed during audit"
        );
        if count > 0 {
            println!(
                "Seat {seat} · island {index} · {connected}/{count} connected · any edge adds {extra} and shortens {shorter} by {saved} tiles total"
            );
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn corner_wall_and_rotation() {
        let mut tiles = [0; 64];
        tiles[8] = 1301;
        tiles[9] = 2520;
        let check = |tiles: &[u16], turn| {
            frontage(&distances(tiles, 8), 8, (2, 2), (3, 3), turn, &[0, 6, 4, 0])
        };
        assert_eq!(check(&tiles, 0), (u16::MAX, u16::MAX));
        tiles[10] = 2520;
        tiles[11] = 2529;
        assert_eq!(check(&tiles, 0), (u16::MAX, 2));
        assert_eq!(check(&tiles, 1), (3, 2));
        tiles[9] = 0;
        assert_eq!(check(&tiles, 1), (u16::MAX, u16::MAX));
    }
}
