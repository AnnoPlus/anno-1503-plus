use crate::{expedition::Expedition, format::*};
use anyhow::{Context, Result, bail, ensure};
use std::{
    fs,
    io::Write,
    path::{Path, PathBuf},
};
use tempfile::NamedTempFile;

const TITLE: &str = "Anno 1503 - History Edition";
pub fn locate() -> Result<PathBuf> {
    if let Some(path) = std::env::var_os("ANNO1503_DIR") {
        return Ok(fs::canonicalize(path)?);
    }
    #[cfg(target_os = "linux")]
    if let Some(home) = std::env::var_os("HOME") {
        let copy = PathBuf::from(home).join(".local/share/Steam/steamapps/common/Anno 1503 Plus");
        if copy.join(".plus-library").is_file() {
            return Ok(copy.canonicalize()?);
        }
    }
    let mut candidates = vec![
        std::env::current_dir()?,
        std::env::current_exe()?.parent().unwrap().to_owned(),
    ];
    let home = PathBuf::from(std::env::var_os("HOME").unwrap_or_default());
    let mut libs = vec![
        home.join(".local/share/Steam"),
        home.join(".steam/steam"),
        home.join(".var/app/com.valvesoftware.Steam/data/Steam"),
        PathBuf::from(r"C:\Program Files (x86)\Steam"),
    ];
    #[cfg(windows)]
    if let Ok(result) = std::process::Command::new("reg")
        .args(["query", r"HKCU\Software\Valve\Steam", "/v", "SteamPath"])
        .output()
        && let Some((_, path)) = String::from_utf8_lossy(&result.stdout).split_once("REG_SZ")
    {
        libs.push(PathBuf::from(path.trim()));
    }
    for root in libs.clone() {
        if let Ok(text) = fs::read_to_string(root.join("steamapps/libraryfolders.vdf")) {
            for line in text.lines() {
                let mut it = line.split('"');
                if it.nth(1) == Some("path")
                    && let Some(path) = it.nth(1)
                {
                    libs.push(PathBuf::from(path.replace("\\\\", "\\")));
                }
            }
        }
    }
    candidates.extend(
        libs.into_iter()
            .map(|lib| lib.join("steamapps/common").join(TITLE)),
    );
    for dir in candidates {
        if dir.join("Anno1503.exe").is_file() {
            return Ok(dir.canonicalize()?);
        }
    }
    bail!("Cannot find Anno. Set ANNO1503_DIR to the History Edition game folder.")
}
pub fn platform(root: &Path) -> Result<()> {
    for (name, digest) in [
        (
            "Anno1503.exe",
            "6429fc8656ff03940217994b2512be62f1e3f62f22aec8bf7afff365bff61568",
        ),
        (
            "AnnoScene.dll",
            "f7d0685cf6156ff25c518f2f558863b351d7738280467e48dd585a1fefa9537a",
        ),
        (
            "AnnoDisplay.dll",
            "5e4159fe5b59c8109d92c446117639f12865a011205d086cac1d657b4bd777b5",
        ),
    ] {
        stock(root, name, digest)?;
    }
    Ok(())
}
pub fn validate(root: &Path) -> Result<()> {
    platform(root)?;
    let profile: serde_json::Value = serde_json::from_str(include_str!("../native/profile.json"))?;
    let variant = if root.join("PlusLan.dll").try_exists()? {
        "plus"
    } else {
        "stock"
    };
    for name in [
        "AnnoWelt.dll",
        "CompLogic.dll",
        "CompLogicClassic.dll",
        "AnnoGame.dll",
        "AnnoFrame.dll",
        "View.dll",
        "Data/BGruppen.dat",
    ] {
        stock(
            root,
            name,
            profile["files"][name][variant]
                .as_str()
                .context("Missing profile hash")?,
        )?;
    }
    Ok(())
}
pub fn stopped() -> Result<()> {
    #[cfg(target_os = "linux")]
    for proc in fs::read_dir("/proc")?.flatten() {
        if let Ok(name) = fs::read_to_string(proc.path().join("comm")) {
            ensure!(
                !name.trim().eq_ignore_ascii_case("Anno1503.exe"),
                "Close Anno before changing scenarios."
            );
        }
    }
    #[cfg(windows)]
    {
        let out = std::process::Command::new("tasklist")
            .args(["/FI", "IMAGENAME eq Anno1503.exe", "/NH"])
            .output()?;
        ensure!(
            out.status.success()
                && !String::from_utf8_lossy(&out.stdout)
                    .to_ascii_lowercase()
                    .contains("anno1503.exe"),
            "Close Anno before changing scenarios."
        );
    }
    Ok(())
}
pub(crate) fn directory(dir: &Path) -> Result<()> {
    ensure!(
        dir.symlink_metadata()?.is_dir() && dir.canonicalize()? == dir,
        "Expected a local game directory: {}",
        dir.display()
    );
    Ok(())
}
fn matches(path: &Path, data: &[u8]) -> Result<bool> {
    let stat = path.symlink_metadata()?;
    Ok(stat.is_file() && stat.len() == data.len() as u64 && fs::read(path)? == data)
}
// This disposable index is created by Anno. Keep a byte-identical backup
// outside the scenario search path before requesting a fresh scan.
pub(crate) fn refresh_index(root: &Path) -> Result<()> {
    let path = root.join("Scenes/Scenes.cach");
    if !path.try_exists()? {
        return Ok(());
    }
    let meta = path.symlink_metadata()?;
    ensure!(
        meta.is_file() && meta.len() <= 4 * 1024 * 1024,
        "Unexpected scenario cache"
    );
    let index = fs::read(&path)?;
    let entries = records(&index)?;
    ensure!(
        !entries.is_empty()
            && entries
                .iter()
                .all(|(k, data)| *k == "ENTRY" && data.len() == 384),
        "Unrecognized scenario cache. No changes made."
    );
    let dir = root.join("PlusBackups");
    if !dir.try_exists()? {
        fs::create_dir(&dir)?;
    }
    directory(&dir)?;
    let backup = dir.join(format!("Scenes-{}.bak", sha(&index)));
    if !backup.try_exists()? {
        let mut file = NamedTempFile::new_in(&dir)?;
        file.write_all(&index)?;
        file.as_file().sync_all()?;
        file.persist_noclobber(&backup)?;
    }
    ensure!(
        matches(&backup, &index)? && matches(&path, &index)?,
        "Could not confirm scenario cache backup"
    );
    fs::remove_file(path)?;
    Ok(())
}
impl Expedition {
    pub fn catalogued(&self, root: &Path) -> Result<Option<bool>> {
        let path = root.join("Scenes/Scenes.cach");
        if !path.try_exists()? {
            return Ok(None);
        }
        let meta = path.symlink_metadata()?;
        ensure!(
            meta.is_file() && meta.len() <= 4 * 1024 * 1024,
            "Unexpected scenario cache"
        );
        let index = fs::read(path)?;
        let entries = records(&index)?;
        let fields = scene(&self.scene, if self.solo { "ANNOADDON1" } else { "ANNO" })?;
        let (kind, players) = if self.solo { (2, [1, 1]) } else { (5, [2, 4]) };
        let guid = one(&fields, "GUID")?;
        let file = format!("{}.sze", self.id);
        Ok(Some(entries.iter().any(|(tag, data)| {
            *tag == "ENTRY"
                && data.len() == 384
                && data[0] == kind
                && data[2..4] == players
                && &data[8..24] == guid
                && data[72..120]
                    .split(|b| *b == 0)
                    .next()
                    .is_some_and(|s| s.eq_ignore_ascii_case(file.as_bytes()))
        })))
    }
    pub fn path(&self, root: &Path) -> PathBuf {
        let folder = if self.solo {
            "Languages/Eng/Scenes/0010SingleEndlos"
        } else {
            "Scenes/0500MultiEndlos"
        };
        root.join(folder).join(format!("{}.sze", self.id))
    }
    fn dir(&self, root: &Path) -> PathBuf {
        root.join("Scenes").join(&self.id)
    }
    pub fn verify(&self, root: &Path) -> Result<()> {
        directory(&self.dir(root))?;
        ensure!(
            matches(&self.dir(root).join("plus.txt"), self.code().as_bytes())?,
            "World receipt changed"
        );
        ensure!(
            matches(&self.path(root).with_extension("htm"), &self.briefing())?,
            "World description changed"
        );
        ensure!(matches(&self.path(root), &self.scene)?, "Scenario changed");
        for (i, island) in self.islands.iter().enumerate() {
            ensure!(
                matches(&self.dir(root).join(format!("{i:02}.scp")), &island.bytes)?,
                "Island {} has changed",
                i + 1
            );
        }
        Ok(())
    }
    pub fn install(&self, root: &Path) -> Result<()> {
        let path = self.path(root);
        directory(path.parent().unwrap())?;
        if path.try_exists()? {
            return self
                .verify(root)
                .context("Existing world differs. Refusing to overwrite.");
        }
        let dir = self.dir(root);
        fs::create_dir(&dir).context("World folder already exists or is inaccessible")?;
        let mut created = Vec::new();
        let mut write = || -> Result<()> {
            for (i, island) in self.islands.iter().enumerate() {
                let file = dir.join(format!("{i:02}.scp"));
                let mut out = fs::File::create_new(&file)?;
                created.push(file);
                out.write_all(&island.bytes)?;
                out.sync_all()?;
            }
            let receipt = dir.join("plus.txt");
            let mut out = fs::File::create_new(&receipt)?;
            created.push(receipt);
            out.write_all(self.code().as_bytes())?;
            out.sync_all()?;
            let page = path.with_extension("htm");
            let mut description = fs::File::create_new(&page)?;
            created.push(page);
            description.write_all(&self.briefing())?;
            description.sync_all()?;
            // Publish the entry last. An interrupted write never exposes a partial scene.
            let mut tmp = NamedTempFile::new_in(path.parent().unwrap())?;
            tmp.write_all(&self.scene)?;
            tmp.as_file().sync_all()?;
            refresh_index(root)?;
            tmp.persist_noclobber(&path)?;
            Ok(())
        };
        if let Err(e) = write() {
            for p in created {
                let _ = fs::remove_file(p);
            }
            let _ = fs::remove_dir(dir);
            return Err(e);
        }
        self.verify(root)
    }
    pub fn remove(&self, root: &Path) -> Result<()> {
        directory(self.path(root).parent().unwrap())?;
        self.verify(root)
            .context("World missing or changed. Refusing removal.")?;
        let dir = self.dir(root);
        ensure!(
            fs::read_dir(&dir)?.count() == self.islands.len() + 1,
            "Unexpected files in world folder"
        );
        refresh_index(root)?;
        fs::remove_file(self.path(root))?;
        fs::remove_file(self.path(root).with_extension("htm"))?;
        for i in 0..self.islands.len() {
            fs::remove_file(dir.join(format!("{i:02}.scp")))?;
        }
        fs::remove_file(dir.join("plus.txt"))?;
        fs::remove_dir(dir)?;
        Ok(())
    }
}
