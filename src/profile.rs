//! One Plus installation. All replacements are checked and staged before publication.
use anno_1503_plus::{install, stock};
use anyhow::{Context, Result, ensure};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs::{self, File},
    io::{self, Read, Write},
    path::Path,
};
use tempfile::NamedTempFile;

#[derive(Deserialize)]
struct Change {
    stock: String,
    plus: String,
    offset: usize,
    size: usize,
    start: usize,
    end: usize,
    // Copy unchanged sprite bytes, skip old header, insert compressed artwork/header.
    #[serde(default)]
    inserts: Vec<(usize, usize, usize, usize)>,
}
#[derive(Deserialize)]
struct Manifest {
    digest: String,
    files: BTreeMap<String, Change>,
}
fn manifest() -> Result<Manifest> {
    Ok(serde_json::from_str(include_str!(
        "../native/profile.json"
    ))?)
}
fn payload() -> [(&'static str, &'static str); 2] {
    let (a, b) = include_str!("../native/payload.sha256")
        .trim()
        .split_once(' ')
        .unwrap();
    [("PlusLan.dll", a), ("PlusPair.exe", b)]
}
fn digest(path: &Path) -> Result<String> {
    ensure!(
        path.symlink_metadata()?.is_file() && path.canonicalize()? == path,
        "Expected local file {}",
        path.display()
    );
    let mut sha = Sha256::new();
    let mut file = File::open(path)?;
    let mut buffer = [0; 65536];
    loop {
        let n = file.read(&mut buffer)?;
        if n == 0 {
            break;
        }
        sha.update(&buffer[..n]);
    }
    Ok(hex::encode(sha.finalize()))
}
fn check(path: &Path, pin: &str) -> Result<()> {
    ensure!(digest(path)? == pin, "Unexpected file {}", path.display());
    Ok(())
}

pub fn verify(root: &Path) -> Result<()> {
    install::platform(root)?;
    for (name, change) in manifest()?.files {
        check(&root.join(name), &change.plus)?;
    }
    for (name, pin) in payload() {
        check(&root.join(name), pin)?;
    }
    Ok(())
}

fn stage(
    source: &Path,
    pin: &str,
    patch: Option<(&Change, &[u8])>,
    dir: &Path,
) -> Result<NamedTempFile> {
    let mut temp = NamedTempFile::new_in(dir)?;
    let mut input = File::open(source)?;
    if let Some((c, data)) = patch {
        // Only decode the changed building region of each large archive.
        let compressed = data.get(c.start..c.end).context("Incomplete Plus patch")?;
        let delta = miniz_oxide::inflate::decompress_to_vec_zlib_with_limit(compressed, 32 << 20)
            .map_err(|_| anyhow::anyhow!("Cannot decompress Plus patch"))?;
        io::copy(
            &mut Read::by_ref(&mut input).take(c.offset as u64),
            &mut temp,
        )?;
        let mut original = vec![0; c.size];
        input.read_exact(&mut original)?;
        let mut changed = Vec::new();
        bsdiff::patch(&original, &mut delta.as_slice(), &mut changed)?;
        temp.write_all(&changed)?;
        for &(copy, skip, start, end) in &c.inserts {
            let compressed = data.get(start..end).context("Incomplete atlas patch")?;
            let addition =
                miniz_oxide::inflate::decompress_to_vec_zlib_with_limit(compressed, 16 << 20)
                    .map_err(|_| anyhow::anyhow!("Cannot decompress atlas patch"))?;
            let copied = io::copy(&mut Read::by_ref(&mut input).take(copy as u64), &mut temp)?;
            let skipped = io::copy(
                &mut Read::by_ref(&mut input).take(skip as u64),
                &mut io::sink(),
            )?;
            ensure!(
                copied == copy as u64 && skipped == skip as u64,
                "Truncated atlas"
            );
            temp.write_all(&addition)?;
        }
    }
    io::copy(&mut input, &mut temp)?;
    temp.as_file()
        .set_permissions(source.metadata()?.permissions())?;
    temp.as_file().sync_all()?;
    check(temp.path(), pin)?;
    Ok(temp)
}

pub fn apply(root: &Path, installing: bool) -> Result<()> {
    install::stopped()?;
    install::platform(root)?;
    let package = std::env::current_exe()?.canonicalize()?;
    let package = package.parent().unwrap();
    let manifest = manifest()?;
    let dir = root.join("PlusBackups");
    fs::create_dir_all(&dir)?;
    ensure!(dir.canonicalize()? == dir, "Unexpected backup folder");
    let lock = File::options()
        .create(true)
        .truncate(false)
        .write(true)
        .open(dir.join("plus.lock"))?;
    lock.try_lock()
        .context("Another Plus operation is running")?;
    let patch = if installing {
        stock(package, "Plus.patch", &manifest.digest)?
    } else {
        Vec::new()
    };
    let mut tools = vec![];
    for (name, pin) in payload() {
        let path = root.join(name);
        if path.try_exists()? {
            check(&path, pin)?;
            if !installing {
                tools.push((path, None, pin));
            }
        } else if installing {
            tools.push((
                path,
                Some(stage(&package.join(name), pin, None, root)?),
                pin,
            ));
        }
    }

    let mut changes = vec![];
    for (name, c) in &manifest.files {
        let path = root.join(name);
        let backup = dir.join(format!("{}.bak", c.stock));
        let current = digest(&path)?;
        ensure!(
            current == c.stock || current == c.plus,
            "Unexpected {name}. Restore the previous version before installing Plus."
        );
        if current == c.plus || backup.try_exists()? {
            check(&backup, &c.stock)?;
        }
        if installing == (current == c.plus) {
            continue;
        }
        let parent = path.parent().unwrap();
        let temp = if installing {
            if !backup.try_exists()? {
                stage(&path, &c.stock, None, &dir)?.persist_noclobber(&backup)?;
            }
            stage(&backup, &c.plus, Some((c, &patch)), parent)?
        } else {
            stage(&backup, &c.stock, None, parent)?
        };
        changes.push((path, backup, c, temp));
    }

    install::stopped()?;
    let mut created = vec![];
    let mut written = vec![];
    let publish = || -> Result<()> {
        for (path, temp, pin) in tools {
            if let Some(file) = temp {
                file.persist_noclobber(&path)?;
                created.push((path, pin));
            }
        }
        // Install Frame last and restore it first so its imports always exist.
        changes.sort_by_key(|(p, _, _, _)| (p == &root.join("AnnoFrame.dll")) == installing);
        for (path, backup, c, temp) in changes {
            check(&path, if installing { &c.stock } else { &c.plus })?;
            temp.persist(&path)?;
            written.push((path, backup, c));
        }
        if !installing {
            for (name, pin) in payload() {
                let path = root.join(name);
                if path.try_exists()? {
                    check(&path, pin)?;
                    fs::remove_file(path)?;
                }
            }
        }
        Ok(())
    };
    if let Err(err) = publish() {
        if installing {
            for (path, backup, c) in written.iter().rev() {
                check(path, &c.plus)?;
                stage(backup, &c.stock, None, path.parent().unwrap())?.persist(path)?;
            }
            for (path, pin) in created {
                check(&path, pin)?;
                fs::remove_file(path)?;
            }
        }
        return Err(err.context("Retry setup or uninstall before playing"));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use anno_1503_plus::sha;

    #[test]
    #[ignore = "requires stock files and a local native build"]
    fn stage_local_build() -> Result<()> {
        let source = install::locate()?;
        let input = Path::new(env!("CARGO_MANIFEST_DIR")).join("dist/Plus.patch");
        let manifest = manifest()?;
        check(&input, &manifest.digest)?;
        let data = fs::read(input)?;
        let temp = tempfile::tempdir()?;
        let dst = temp.path().canonicalize()?;
        for (name, change) in &manifest.files {
            ensure!(
                Path::new(name)
                    .components()
                    .all(|c| matches!(c, std::path::Component::Normal(_))),
                "Invalid path"
            );
            let mut file = source.join(name);
            if digest(&file)? == change.plus {
                file = source
                    .join("PlusBackups")
                    .join(format!("{}.bak", change.stock));
            }
            let output = dst.join(name);
            fs::create_dir_all(output.parent().unwrap())?;
            check(&file, &change.stock)?;
            stage(&file, &change.plus, Some((change, &data)), &dst)?.persist_noclobber(&output)?;
        }
        Ok(())
    }

    #[test]
    fn region_change_is_verified_before_publish() -> Result<()> {
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().canonicalize()?;
        let source = root.join("source");
        fs::write(&source, b"abc-original-xyz")?;
        let mut delta = vec![];
        bsdiff::diff(b"original", b"new", &mut delta)?;
        let data = miniz_oxide::deflate::compress_to_vec_zlib(&delta, 6);
        let c = Change {
            stock: digest(&source)?,
            plus: sha(b"abc-new-xyz"),
            offset: 4,
            size: 8,
            start: 0,
            end: data.len(),
            inserts: vec![],
        };
        let file = stage(&source, &c.plus, Some((&c, &data)), &root)?;
        assert_eq!(fs::read(file.path())?, b"abc-new-xyz");
        assert!(stage(&source, &c.stock, Some((&c, &data)), &root).is_err());
        assert!(stage(&source, &c.plus, Some((&c, &data[1..])), &root).is_err());
        let mut atlas = data;
        let mut change = c;
        for (copy, skip, addition) in [(1, 1, b"art".as_slice()), (2, 0, b"tail")] {
            let at = atlas.len();
            atlas.extend(miniz_oxide::deflate::compress_to_vec_zlib(addition, 6));
            change.inserts.push((copy, skip, at, atlas.len()));
        }
        let pin = sha(b"abc-new-artyztail");
        let file = stage(&source, &pin, Some((&change, &atlas)), &root)?;
        assert_eq!(fs::read(file.path())?, b"abc-new-artyztail");
        assert!(
            stage(
                &source,
                &pin,
                Some((&change, &atlas[..atlas.len() - 1])),
                &root
            )
            .is_err()
        );
        change.inserts[0].0 = 2048;
        assert!(stage(&source, &pin, Some((&change, &atlas)), &root).is_err());
        check(&source, &change.stock)
    }
}
