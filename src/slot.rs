//! Independent pre-indexed solo and LAN scenarios. The worker can only
//! publish a local recipe into this slot. No path or asset arrives from a peer.
use crate::{Expedition, Settings, install};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{
    collections::BTreeMap,
    fs,
    io::Write,
    path::{Path, PathBuf},
};
pub const ID: &str = "PlusCustom01";
pub const SOLO: &str = "SoloCustomPlus1503";
pub type Options = [u8; 36];
pub fn decode(bytes: Options) -> Result<Settings> {
    let v = |i: usize| u32::from_le_bytes(bytes[i * 4..i * 4 + 4].try_into().unwrap());
    let s = Settings {
        seed: v(0),
        count: v(1).try_into()?,
        ai: v(2).try_into()?,
        strength: v(3).try_into()?,
        gold: v(4),
        food: v(5).try_into()?,
        disasters: v(6).try_into()?,
        layout: v(7).try_into()?,
        climate: (v(8) & 255) as u8,
        sea: (v(8) >> 8).try_into()?,
    };
    s.validate()?;
    Ok(s)
}
pub fn encode(s: Settings) -> Options {
    let mut v = [0; 36];
    for (field, word) in v.as_chunks_mut::<4>().0.iter_mut().zip([
        s.seed,
        s.count.into(),
        s.ai.into(),
        s.strength.into(),
        s.gold,
        s.food.into(),
        s.disasters.into(),
        s.layout.into(),
        u32::from(s.climate) | (u32::from(s.sea) << 8),
    ]) {
        field.copy_from_slice(&word.to_le_bytes());
    }
    v
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct State {
    current: Option<Settings>,
    previous: Option<Settings>,
}

struct Bundle {
    files: BTreeMap<PathBuf, Vec<u8>>,
    digest: [u8; 32],
    scene: PathBuf,
}
impl Bundle {
    fn build(root: &Path, settings: Option<Settings>, id: &str) -> Result<Self> {
        let dir = if id == SOLO {
            "Languages/Eng/Scenes/0010SingleEndlos"
        } else {
            "Scenes/0500MultiEndlos"
        };
        install::directory(&root.join(dir))?;
        let scene = root.join(dir).join(format!("{id}.sze"));
        let mut files = BTreeMap::new();
        let mut digest = [0; 32];
        if let Some(s) = settings {
            let world = Expedition::compose(root, s, true, id == SOLO, true)?;
            ensure!(world.id == id, "Wrong map slot");
            hex::decode_to_slice(&world.digest, &mut digest)?;
            files.insert(scene.with_extension("htm"), world.briefing());
            files.insert(scene.clone(), world.scene);
            for (i, island) in world.islands.into_iter().enumerate() {
                files.insert(root.join(format!("Scenes/{id}/{i:02}.scp")), island.bytes);
            }
        }
        Ok(Self {
            files,
            digest,
            scene,
        })
    }
    // Only touch files proven to be from one of our two recipes. Check the
    // entire transition before publishing any changes. The scene goes last.
    fn apply(&self, previous: &Self, receipt: &Path, state: &State) -> Result<()> {
        let mut paths: Vec<_> = self.files.keys().chain(previous.files.keys()).collect();
        paths.sort();
        paths.dedup();
        paths.sort_by_key(|p| *p == &self.scene);
        let mut changes = vec![];
        for path in paths {
            let before = previous.files.get(path);
            let after = self.files.get(path);
            let current = read(path, 1 << 22)?;
            if current.as_ref() == after {
                continue;
            }
            ensure!(
                current.as_ref() == before,
                "Unexpected custom world file {}",
                path.display()
            );
            changes.push((path, after, current));
        }
        let done = State {
            current: state.current,
            previous: None,
        };
        if !changes.is_empty() || state.previous.is_some() {
            store(receipt, &serde_json::to_vec(state)?, true)?;
            for (path, data, existing) in changes {
                ensure!(
                    read(path, 1 << 22)? == existing,
                    "Changed during installation"
                );
                if let Some(bytes) = data {
                    store(path, bytes, existing.is_some())?;
                } else {
                    fs::remove_file(path)?;
                }
            }
            store(receipt, &serde_json::to_vec(&done)?, true)?;
        }
        for (path, bytes) in &self.files {
            ensure!(
                read(path, 1 << 22)?.as_ref() == Some(bytes),
                "World verification failed"
            );
        }
        Ok(())
    }
}
fn read(path: &Path, max: u64) -> Result<Option<Vec<u8>>> {
    match path.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        result => {
            let m = result?;
            ensure!(m.is_file() && m.len() <= max, "Unexpected slot file");
            Ok(Some(fs::read(path)?))
        }
    }
}
fn store(path: &Path, bytes: &[u8], replace: bool) -> Result<()> {
    let mut tmp = tempfile::NamedTempFile::new_in(path.parent().unwrap())?;
    tmp.write_all(bytes)?;
    tmp.as_file().sync_all()?;
    if replace {
        tmp.persist(path)?;
    } else {
        tmp.persist_noclobber(path)?;
    }
    Ok(())
}
fn folder(root: &Path, id: &str) -> Result<PathBuf> {
    let scenes = root.join("Scenes");
    install::directory(&scenes)?;
    install::directory(&scenes.join("0500MultiEndlos"))?;
    Ok(scenes.join(id))
}
fn receipt(dir: &Path) -> Result<PathBuf> {
    install::directory(dir)?;
    Ok(dir.join("world.json"))
}
fn state(path: &Path) -> Result<State> {
    Ok(serde_json::from_slice(&read(path, 1024)?.context(
        "Missing custom slot. Run setup with Anno closed.",
    )?)?)
}
fn update(
    root: &Path,
    id: &str,
    settings: Option<Settings>,
    expected: Option<[u8; 32]>,
) -> Result<[u8; 32]> {
    let path = receipt(&folder(root, id)?)?;
    let handle = fs::OpenOptions::new()
        .read(true)
        .write(true)
        .open(path.with_extension("lock"))?;
    handle.try_lock().context("Custom slot in use")?;
    let old = state(&path)?;
    let next = Bundle::build(root, settings, id)?;
    ensure!(expected.is_none_or(|v| v == next.digest), "World mismatch");
    let active = Bundle::build(root, old.current, id)?;
    if old.previous.is_some() {
        // Complete a publish interrupted by cancelling the worker.
        active.apply(&Bundle::build(root, old.previous, id)?, &path, &old)?;
    }
    next.apply(
        &active,
        &path,
        &State {
            current: settings,
            previous: old.current,
        },
    )?;
    Ok(next.digest)
}
/// Use the actual recipe in the slot after a game restart, including its generator version.
pub fn current(root: &Path) -> Result<Settings> {
    recipe(root, ID)
}
pub fn solo(root: &Path, settings: Option<Settings>) -> Result<Settings> {
    if let Some(s) = settings {
        update(root, SOLO, Some(s), None)?;
        Ok(s)
    } else {
        recipe(root, SOLO)
    }
}
fn recipe(root: &Path, id: &str) -> Result<Settings> {
    let current = state(&receipt(&folder(root, id)?)?)?
        .current
        .context("No custom world installed")?;
    current.validate()?;
    Ok(current)
}

/// Read-only chart from the same recipe and island masks the game loads.
pub fn chart(root: &Path, solo: bool) -> Result<Expedition> {
    let id = if solo { SOLO } else { ID };
    let w = Expedition::compose(root, recipe(root, id)?, true, solo, true)?;
    let dir = folder(root, id)?;
    ensure!(
        read(&w.path(root), w.scene.len() as u64)?.as_deref() == Some(w.scene.as_slice()),
        "Custom scene differs from its settings"
    );
    for (j, island) in w.islands.iter().enumerate() {
        ensure!(
            read(&dir.join(format!("{j:02}.scp")), island.bytes.len() as u64)?.as_deref()
                == Some(island.bytes.as_slice()),
            "Custom island differs from its chart"
        );
    }
    Ok(w)
}

pub fn publish(root: &Path, s: Settings, expected: Option<[u8; 32]>) -> Result<[u8; 32]> {
    update(root, ID, Some(s), expected)
}
pub fn setup(root: &Path) -> Result<()> {
    for id in [ID, SOLO] {
        setup_slot(root, id)?;
    }
    Ok(())
}
fn setup_slot(root: &Path, id: &str) -> Result<()> {
    let dir = folder(root, id)?;
    if !dir.try_exists()? {
        let initial = Bundle::build(root, Some(Settings::default()), id)?;
        ensure!(
            !initial.scene.try_exists()? && !initial.scene.with_extension("htm").try_exists()?,
            "Reserved slot already exists"
        );
        let temp = tempfile::tempdir_in(dir.parent().unwrap())?;
        fs::write(temp.path().join("world.lock"), [])?;
        fs::write(
            temp.path().join("world.json"),
            serde_json::to_vec(&State {
                current: None,
                previous: None,
            })?,
        )?;
        fs::rename(temp.path(), &dir)?;
    }
    let old = state(&receipt(&dir)?)?;
    if old.current.is_none() {
        install::refresh_index(root)?;
    }
    let default = Settings {
        seed: if id == SOLO {
            2403
        } else {
            Settings::default().seed
        },
        layout: if id == SOLO { 2 } else { 0 },
        sea: if id == SOLO { 5 } else { 0 },
        ..Settings::default()
    };
    update(root, id, Some(old.current.unwrap_or(default)), None)?;
    Ok(())
}
pub fn remove(root: &Path) -> Result<()> {
    for id in [ID, SOLO] {
        remove_slot(root, id)?;
    }
    Ok(())
}
fn remove_slot(root: &Path, id: &str) -> Result<()> {
    let dir = folder(root, id)?;
    if !dir.try_exists()? {
        return Ok(());
    }
    let path = receipt(&dir)?;
    state(&path)?;
    install::refresh_index(root)?;
    update(root, id, None, None)?;
    fs::remove_file(path.with_extension("lock"))?;
    fs::remove_file(path)?;
    fs::remove_dir(dir)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn native_options() {
        let s = Settings {
            seed: u32::MAX,
            ..Settings::default()
        };
        for sea in 0..8 {
            let settings = Settings { sea, ..s };
            assert_eq!(decode(encode(settings)).unwrap(), settings);
        }
        assert!(decode(encode(Settings { sea: 8, ..s })).is_err());
        let mut wire = encode(s);
        assert_eq!(decode(wire).unwrap(), s);
        wire[9] = 1;
        assert!(decode(wire).is_err());
        wire[9] = 0;
        wire[8] = 4;
        assert!(decode(wire).is_err());
    }
    #[test]
    #[ignore = "requires local Steam game"]
    fn surveyed_routes() -> Result<()> {
        let root = install::locate()?;
        for case in 0..324u32 {
            let settings = Settings {
                seed: [0, u32::MAX, 7628][(case / 108) as usize],
                layout: 1 + (case % 3) as u8,
                climate: ((case / 3) % 3) as u8,
                ai: ((case / 9) % 4) as u8,
                count: [16, 24, 32][(case / 36 % 3) as usize],
                food: (case / 108) as u8,
                sea: 4,
                ..Settings::default()
            };
            let world = Expedition::compose(&root, settings, true, case % 2 == 0, true)?;
            let art = world.briefing();
            assert_eq!(art.iter().filter(|&&b| b == 0x9d).count(), 4);
            assert_eq!(
                art.iter().filter(|&&b| b == 0x81).count(),
                36 - settings.count as usize
            );
            for island in &world.islands {
                if let Some([px, py]) = island.port {
                    assert!(
                        island.grain
                            && island.minerals.contains(&1661)
                            && island.minerals.contains(&1562)
                    );
                    for row in py - 2..=py + 2 {
                        assert!(island.coast.iter().any(|&[_, y, _]| y + island.y == row));
                    }
                    assert!(world.islands.iter().all(|other| px < other.x
                        || px >= other.x + other.size
                        || py < other.y
                        || py >= other.y + other.size));
                }
            }
        }
        Ok(())
    }
    #[test]
    #[ignore = "requires local Steam game"]
    fn sea_options() -> Result<()> {
        let root = install::locate()?;
        for solo in [true, false] {
            for sea in 0..8 {
                let s = Settings {
                    seed: 2403 + u32::from(sea),
                    sea,
                    layout: sea % 4,
                    ..Settings::default()
                };
                let world = Expedition::compose(&root, s, true, solo, true)?;
                let tag = if solo { "ANNOADDON1" } else { "ANNO" };
                let scene = crate::format::scene(&world.scene, tag)?;
                let mut escorts = 0;
                let mut merchant = false;
                let mut pirate = false;
                for (key, b) in scene {
                    if key != "SPIELER" || b.len() < 112 || &b[8..12] == b"HEAD" {
                        continue;
                    }
                    merchant |= b[4] == 5;
                    pirate |= b[4] == 6;
                    if &b[104..110] != b"SCHIFF" {
                        continue;
                    }
                    let offset = 112 + crate::format::word(b, 110) as usize;
                    if b.get(offset..offset + 6) == Some(b"SCHIFF") {
                        let escort = &b[offset..];
                        assert_eq!(crate::format::word(escort, 10), 1504);
                        assert_eq!(escort[12], b[4]);
                        assert_eq!(escort[40], 2);
                        assert_eq!(&escort[48..56], b"WAREN\0\x10\0");
                        assert_eq!(&escort[56..72], &[0; 16]);
                        assert_eq!(&escort[72..78], b"PRIVAT");
                        escorts += 1;
                    }
                }
                assert_eq!(merchant, sea & 2 == 0);
                assert_eq!(pirate, sea & 1 != 0);
                assert_eq!(
                    escorts,
                    if sea & 4 == 0 {
                        0
                    } else if solo {
                        3
                    } else {
                        6
                    }
                );
            }
        }
        Ok(())
    }
    #[test]
    #[ignore = "requires local Steam game"]
    fn rotate_world() -> Result<()> {
        let src = install::locate()?;
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().canonicalize()?;
        let maps = root.join("Scenes/0500MultiEndlos");
        fs::create_dir_all(&maps)?;
        for path in [
            "Scenes/0500MultiEndlos/NewEarth.sze",
            "Languages/Eng/Scenes/0010SingleEndlos/03_1024_med_256.sze",
            "Languages/Eng/Scenes/0010SingleEndlos/06_1024_heavy_256.sze",
        ]
        .into_iter()
        .chain(
            include_str!("islands.txt")
                .lines()
                .map(|l| l.split_whitespace().nth(4).unwrap()),
        ) {
            let dest = root.join(path);
            fs::create_dir_all(dest.parent().unwrap())?;
            let original = src.join(path);
            let archived = src.join("PlusBackups/WorldTemplates").join(path);
            let source = if original.try_exists()? {
                original
            } else {
                archived
            };
            fs::copy(source, dest)?;
        }
        setup(&root)?;
        let initial = Bundle::build(&root, Some(Settings::default()), ID)?;
        let s = Settings {
            seed: 7628,
            count: 32,
            ai: 3,
            strength: 2,
            gold: 50000,
            food: 2,
            disasters: 2,
            layout: 3,
            climate: 2,
            sea: 5,
        };
        let custom = Bundle::build(&root, Some(s), SOLO)?;
        let original = fs::read(&custom.scene)?;
        solo(&root, Some(s))?;
        assert_eq!(solo(&root, None)?, s);
        assert_ne!(original, fs::read(&custom.scene)?);
        assert_eq!(fs::read(&custom.scene)?, custom.files[&custom.scene]);
        let guid = |data: &[u8]| -> Result<Vec<u8>> {
            Ok(crate::format::one(&crate::format::scene(data, "ANNOADDON1")?, "GUID")?.to_owned())
        };
        assert_eq!(guid(&original)?, guid(&custom.files[&custom.scene])?);
        assert!(publish(&root, s, Some([0; 32])).is_err());
        assert_eq!(fs::read(&initial.scene)?, initial.files[&initial.scene]);
        let hash = publish(&root, s, None)?;
        assert_eq!(hash, publish(&root, s, Some(hash))?);
        let map = fs::read(&initial.scene)?;
        assert_ne!(map, initial.files[&initial.scene]);
        let guid = |data: &[u8]| -> Result<Vec<u8>> {
            Ok(crate::format::one(&crate::format::scene(data, "ANNO")?, "GUID")?.to_owned())
        };
        assert_eq!(guid(&map)?, guid(&initial.files[&initial.scene])?);
        let desc = initial.scene.with_extension("htm");
        assert!(String::from_utf8_lossy(&fs::read(&desc)?).contains("Seed 7628"));
        let island = folder(&root, ID)?.join("31.scp");
        let orig = fs::read(&island)?;
        fs::write(&island, b"modified")?;
        assert!(publish(&root, Settings::default(), None).is_err());
        assert_eq!(fs::read(&initial.scene)?, map);
        fs::write(&island, orig)?;
        // Emulate cancellation after the first island was replaced.
        let receipt = receipt(&folder(&root, ID)?)?;
        let interrupted = State {
            previous: Some(s),
            current: Some(Settings::default()),
        };
        fs::write(&receipt, serde_json::to_vec(&interrupted)?)?;
        let first = folder(&root, ID)?.join("00.scp");
        fs::write(&first, &initial.files[&first])?;
        setup(&root)?;
        assert!(!island.exists());
        assert_eq!(fs::read(&initial.scene)?, initial.files[&initial.scene]);
        assert_eq!(solo(&root, None)?, s);
        remove(&root)?;
        assert!(!custom.scene.exists() && !folder(&root, SOLO)?.exists());
        assert!(!initial.scene.exists() && !desc.exists() && !folder(&root, ID)?.exists());
        Ok(())
    }
}
