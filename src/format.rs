//! Little-endian scenario and standalone island containers.
use anyhow::{Context, Result, ensure};
use sha2::{Digest, Sha256};
use std::path::Path;

pub fn sha(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}

pub fn stock(root: &Path, path: &str, digest: &str) -> Result<Vec<u8>> {
    let source = root.join(path);
    let meta = source.symlink_metadata().with_context(|| {
        format!("Missing {path}. Check the game folder and English language pack.")
    })?;
    ensure!(
        meta.is_file() && meta.len() < 64 << 20,
        "Unexpected file: {path}"
    );
    let data = std::fs::read(source)?;
    ensure!(
        sha(&data) == digest,
        "Unsupported or modified {path}. Expected the English Steam build 13895867."
    );
    Ok(data)
}

pub fn word(b: &[u8], i: usize) -> u16 {
    u16::from_le_bytes([b[i], b[i + 1]])
}
pub fn int(b: &[u8], i: usize) -> u32 {
    u32::from_le_bytes(b[i..i + 4].try_into().unwrap())
}
pub fn put(b: &mut [u8], i: usize, x: u32) {
    b[i..i + 4].copy_from_slice(&x.to_le_bytes());
}

pub fn write(dst: &mut Vec<u8>, name: &str, data: &[u8]) {
    assert!(name.len() <= 12);
    dst.extend(name.as_bytes());
    dst.resize(dst.len() + 12 - name.len(), 0);
    dst.extend((data.len() as u32).to_le_bytes());
    dst.extend(data);
}

pub fn wrap(tag: &str, data: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    write(&mut out, tag, data);
    out
}

pub type Records<'a> = Vec<(&'a str, &'a [u8])>;
pub fn records(mut buf: &[u8]) -> Result<Records<'_>> {
    let mut result = Vec::new();
    while !buf.is_empty() {
        ensure!(buf.len() >= 16, "Incomplete record");
        let tag = std::str::from_utf8(&buf[..12])?.trim_end_matches('\0');
        ensure!(
            !tag.is_empty()
                && tag
                    .bytes()
                    .all(|v| v.is_ascii_uppercase() || v.is_ascii_digit() || v == b'_'),
            "Invalid tag"
        );
        let end = 16 + int(buf, 12) as usize;
        ensure!(end <= buf.len(), "Truncated {tag}");
        result.push((tag, &buf[16..end]));
        buf = &buf[end..];
    }
    Ok(result)
}
pub fn one<'a>(list: &[(&str, &'a [u8])], key: &str) -> Result<&'a [u8]> {
    let mut items = list.iter().filter(|(k, _)| *k == key);
    let value = items.next().with_context(|| format!("Missing {key}"))?.1;
    ensure!(items.next().is_none(), "Duplicate {key}");
    Ok(value)
}
pub fn scene<'a>(data: &'a [u8], tag: &str) -> Result<Records<'a>> {
    records(one(&records(one(&records(data)?, tag)?)?, "SCENE")?)
}
