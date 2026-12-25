use crate::{Expedition, Settings, from_code, install};
use anyhow::{Result, bail, ensure};
use serde_json::{Value, json};
use std::{io::Read, path::Path, process::Command, time::Duration};
use tiny_http::{Header, Method, Request, Response, Server};

pub fn open(url: &str) -> Result<()> {
    #[cfg(windows)]
    let mut cmd = Command::new("explorer.exe");
    #[cfg(not(windows))]
    let mut cmd = Command::new(if url.starts_with("steam:") {
        "steam"
    } else {
        "xdg-open"
    });
    #[cfg(not(windows))]
    if url.starts_with("steam:") {
        ensure!(cmd.arg(url).status()?.success(), "Steam launch failed");
        return Ok(());
    }
    let _ = cmd.arg(url).spawn()?;
    Ok(())
}

fn api(root: &Path, route: &str, input: &str) -> Result<Value> {
    if route == "/list" {
        let mut codes = vec![];
        for entry in std::fs::read_dir(root.join("Scenes"))?.flatten() {
            let name = entry.file_name().to_string_lossy().to_string();
            if name.len() != 12 || !name.starts_with("AP") || !entry.file_type()?.is_dir() {
                continue;
            }
            let path = entry.path().join("plus.txt");
            if let Ok(meta) = path.symlink_metadata()
                && meta.is_file()
                && meta.len() < 100
                && let Ok(code) = std::fs::read_to_string(path)
                && (code.starts_with("P1-") || code.starts_with("P2-") || code.starts_with("P3-"))
                && code
                    .bytes()
                    .all(|b| b.is_ascii_hexdigit() || b == b'P' || b == b'-')
            {
                codes.push(code);
            }
        }
        codes.sort();
        return Ok(json!(codes));
    }
    if matches!(route, "/solo-chart" | "/lan-chart") {
        let solo = route == "/solo-chart";
        let w = crate::slot::chart(root, solo)?;
        return Ok(
            json!({"settings": w.settings,"chart":if solo {"Solo"} else {"LAN"},
            "title":w.title(),"digest":w.digest,"islands":w.islands}),
        );
    }
    let w = match route {
        "/preview" => Expedition::build(
            root,
            if input.is_empty() {
                Settings::default()
            } else {
                serde_json::from_str(input)?
            },
        )?,
        "/import" | "/install" | "/remove" | "/verify" | "/play" => from_code(root, input)?,
        _ => bail!("Unknown command"),
    };
    if matches!(route, "/install" | "/remove" | "/play") {
        install::stopped()?;
        install::validate(root)?;
    }
    match route {
        "/install" => w.install(root)?,
        "/remove" => w.remove(root)?,
        "/verify" => {
            install::validate(root)?;
            w.verify(root)?;
        }
        "/play" => {
            w.verify(root)?;
            open("steam://rungameid/2820110")?;
        }
        _ => (),
    }
    let installed = w.path(root).try_exists()?;
    if installed {
        w.verify(root)?;
    }
    Ok(
        json!({"settings":w.settings,"title":w.title(),"id":w.id,"code":w.code(),"digest":w.digest,
        "islands":w.islands,"installed":installed,"indexed":if installed {w.catalogued(root).ok().flatten()}else{None}}),
    )
}
fn handle(
    req: &mut Request,
    root: &Path,
    host: &str,
    token: &str,
) -> Result<(&'static str, String)> {
    let header = |key: &'static str| {
        req.headers()
            .iter()
            .find(|h| h.field.equiv(key))
            .map(|h| h.value.as_str())
    };
    ensure!(header("Host") == Some(host), "Unexpected host");
    if *req.method() == Method::Get {
        return Ok(match req.url() {
            "/" => (
                "text/html",
                include_str!("../ui/index.html").replace("@TOKEN@", token),
            ),
            "/favicon.ico" => ("image/svg+xml",r#"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="teal"/><path fill="wheat" d="M15 4L5 22H15ZM17 6V22H27ZM3 24L7 28H25L29 24Z"/></svg>"#.into()),
            "/style.css" => ("text/css", include_str!("../ui/style.css").into()),
            "/app.js" => ("text/javascript", include_str!("../ui/app.js").into()),
            _ => bail!("Unknown page"),
        });
    }
    ensure!(
        *req.method() == Method::Post
            && header("X-Plus") == Some(token)
            && header("Origin") == Some(format!("http://{host}").as_str()),
        "Reopen Anno 1503 Plus"
    );
    let body = request_body(req.body_length(), req.as_reader())?;
    Ok((
        "application/json",
        serde_json::to_string(&api(root, req.url(), &body)?)?,
    ))
}
// Browsers can send a chunked POST without Content-Length. Limit the
// decoded body as well as checking any declared length before reading.
fn request_body(length: Option<usize>, input: impl Read) -> Result<String> {
    const LIMIT: usize = 1024;
    ensure!(length.is_none_or(|n| n <= LIMIT), "Invalid request length");
    let mut body = String::new();
    input.take((LIMIT + 1) as u64).read_to_string(&mut body)?;
    ensure!(body.len() <= LIMIT, "Invalid request length");
    Ok(body)
}

#[test]
fn editor_accepts_bounded_streams() {
    for length in [None, Some(1024)] {
        assert_eq!(request_body(length, &[b'a'; 1024][..]).unwrap().len(), 1024);
        assert!(request_body(length, &[b'a'; 1025][..]).is_err());
    }
    assert!(request_body(Some(1025), std::io::empty()).is_err());
    assert_eq!(request_body(None, std::io::empty()).unwrap(), "");
}

pub fn run(root: &Path, browser: bool) -> Result<()> {
    let server = Server::http("127.0.0.1:0").map_err(|e| anyhow::anyhow!("{e}"))?;
    let host = server.server_addr().to_string();
    let mut bytes = [0u8; 32];
    getrandom::fill(&mut bytes).map_err(|e| anyhow::anyhow!("{e}"))?;
    let token = hex::encode(bytes);
    println!(
        "Anno 1503 Plus  •  http://{host}/\nCtrl+C to close. Exits after 60 minutes of inactivity."
    );
    if browser {
        open(&format!("http://{host}/"))?;
    }
    while let Some(mut req) = server.recv_timeout(Duration::from_secs(3600))? {
        let (status, mime, text) = match handle(&mut req, root, &host, &token) {
            Ok((mime, text)) => (200, mime, text),
            Err(e) => (
                400,
                "application/json",
                json!({"error":format!("{e:#}")}).to_string(),
            ),
        };
        let mut reply = Response::from_string(text).with_status_code(status);
        for (key, value) in [
            ("Content-Type", format!("{mime}; charset=utf-8")),
            ("Cache-Control", "no-store".into()),
            (
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
                    .into(),
            ),
            ("X-Content-Type-Options", "nosniff".into()),
        ] {
            reply.add_header(Header::from_bytes(key, value).unwrap());
        }
        let _ = req.respond(reply);
    }
    Ok(())
}
