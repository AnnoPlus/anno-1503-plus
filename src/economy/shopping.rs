//! Read only the completed city window. Stand sales and receipts are
//! intentionally separate observations, with no inferred shopper identity.
use super::{Game, num, word};
use anyhow::{Context, Result, ensure};
use serde_json::json;
use std::{collections::BTreeMap, os::unix::fs::FileExt, path::Path, thread, time::Duration};

type Tile = (u16, u16);
const LOG: u64 = 0x33a0;
const LIMIT: usize = 4096;
const SIZE: usize = 6;

#[derive(Default)]
struct Activity {
    filled: u32,
    short: u32,
    receipts: u32,
    counters: BTreeMap<Tile, [u32; 2]>,
    homes: BTreeMap<Tile, u32>,
}

impl Activity {
    fn add(&mut self, data: &[u8]) -> Result<()> {
        ensure!(
            data.len().is_multiple_of(SIZE) && data.len() <= SIZE * LIMIT,
            "Incomplete shopping minute"
        );
        for event in data.as_chunks::<SIZE>().0 {
            let at = (word(event, 0), word(event, 2));
            match event[5] {
                kind @ 0..=1 => {
                    self.counters.entry(at).or_default()[kind as usize] += 1;
                    self.filled += u32::from(kind == 0);
                    self.short += u32::from(kind == 1);
                }
                2 => {
                    self.receipts += 1;
                    *self.homes.entry(at).or_default() += 1;
                }
                _ => anyhow::bail!("Unknown shopping event"),
            }
        }
        Ok(())
    }
}

#[derive(Default)]
struct Reach {
    // Only compare addresses occupied at every observed boundary.
    occupied: BTreeMap<Tile, u32>,
    minutes: u32,
}

impl Reach {
    fn observe(&mut self, homes: BTreeMap<Tile, bool>) {
        if self.minutes == 0 {
            self.occupied = homes.keys().map(|&at| (at, 0)).collect();
        }
        self.occupied.retain(|at, hungry| match homes.get(at) {
            Some(&low) => {
                *hungry += u32::from(low);
                true
            }
            None => false,
        });
        self.minutes += 1;
    }
    fn missed(&self, totals: &Activity) -> Vec<(Tile, u32)> {
        self.occupied
            .iter()
            .filter(|(at, _)| !totals.homes.contains_key(at))
            .map(|(&at, &low)| (at, low))
            .collect()
    }
}

pub fn audit(root: &Path, index: usize, minutes: u32) -> Result<()> {
    ensure!(
        (1..=1440).contains(&minutes),
        "Choose 1 to 1440 game minutes"
    );
    let game = Game::open(root)?;
    let (world, mut clock, towns) = game.world()?;
    let (_, island, city) = towns
        .into_iter()
        .find(|t| t.0 == index)
        .context("No settlement on this island")?;
    let initial = game.city(world, island, city)?;
    let header = || game.read::<16>(city + LOG);
    let mut previous = num(&header()?, 0);
    let mut totals = Activity::default();
    let mut reach = Reach::default();
    eprintln!("Watching island {index}. Waiting for the next complete shopping minute.");
    while reach.minutes < minutes {
        thread::sleep(Duration::from_millis(100));
        let (w, tick, towns) = game.world()?;
        ensure!(
            w == world && tick >= clock && towns.contains(&(index, island, city)),
            "World or town changed"
        );
        ensure!(tick - clock < 30000, "Recorder missed a minute");
        clock = tick;
        let h = header()?;
        let active = num(&h, 0);
        let complete = num(&h, 4);
        ensure!(active < 2 && complete <= 2, "Invalid shopping log");
        if previous == active {
            continue;
        }
        previous = active;
        if complete < 2 {
            continue;
        }
        let page = (1 - active) as usize;
        let count = num(&h, 8 + 4 * page) as usize;
        ensure!(count <= LIMIT, "Shopping log overflowed");
        let mut bytes = vec![0; SIZE * count];
        game.file
            .read_exact_at(&mut bytes, city + LOG + 16 + (page * SIZE * LIMIT) as u64)?;
        let mut homes = BTreeMap::new();
        let town = game.inspect_city(w, island, city, |at, low| {
            homes.insert(at, low);
        })?;
        ensure!(
            num(&header()?, 0) == active && initial.seat == town.seat,
            "Window changed during observation"
        );
        let mut sample = Activity::default();
        sample.add(&bytes)?;
        totals.add(&bytes)?;
        reach.observe(homes);
        println!(
            "{}",
            json!({"minute":reach.minutes,"tick":tick,"pulse":town.civic_pulse,"residents":town.population.iter().sum::<u32>()/64,
            "filled":sample.filled,"short":sample.short,"receipts":sample.receipts,"homes_receiving":sample.homes.len(),
            "greengrocers":town.buildings.get(&1311).copied().unwrap_or_default(),"underfed":town.hungry})
        );
    }
    let missing = reach.missed(&totals);
    println!(
        "{}",
        json!({"minutes":minutes,"island":index,"filled":totals.filled,"short":totals.short,"receipts":totals.receipts,
        "stable_homes":reach.occupied.len(),"homes_without_receipts_and_underfed_samples":missing,
        "stand_filled_short":totals.counters.into_iter().collect::<Vec<_>>(),
        "home_receipts":totals.homes.into_iter().collect::<Vec<_>>()})
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn separate_locations_and_occupancy() {
        let mut logs = Activity::default();
        logs.add(&[1, 1, 2, 0, 26, 0, 1, 1, 2, 0, 7, 1, 4, 0, 5, 0, 26, 2])
            .unwrap();
        logs.add(&[4, 0, 5, 0, 26, 2]).unwrap();
        assert_eq!(logs.counters[&(257, 2)], [1, 1]);
        assert_eq!((logs.filled, logs.short, logs.receipts), (1, 1, 2));
        let mut reach = Reach::default();
        reach.observe([((4, 5), false), ((5, 6), true), ((8, 7), false)].into());
        reach.observe([((4, 5), false), ((5, 6), false), ((2, 3), true)].into());
        assert_eq!(reach.missed(&logs), vec![((5, 6), 1)]);
        assert!(logs.add(&[0; SIZE + 1]).is_err());
        assert!(logs.add(&[0; SIZE * (LIMIT + 1)]).is_err());
        assert!(logs.add(&[0, 0, 0, 0, 7, 3]).is_err());
    }
}
