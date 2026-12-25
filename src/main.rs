#[cfg(target_os = "linux")]
mod economy;
mod profile;
mod web;
use anno_1503_plus::{Expedition, Settings, expedition, from_code, install, slot};
use anyhow::{Context, Result};
fn main() -> Result<()> {
    let mut args = std::env::args().skip(1);
    let command = args.next().unwrap_or_else(|| "play".into());
    if matches!(command.as_str(), "--version" | "-V") {
        println!("Anno 1503 Plus v{}", env!("CARGO_PKG_VERSION"));
        return Ok(());
    }
    if matches!(command.as_str(), "help" | "-h" | "--help") {
        println!(
            "Anno 1503 Plus\n  --version | setup | uninstall | check | play | ui | serve | preview [CODE] | install CODE | verify CODE | remove CODE\nSet ANNO1503_DIR to override Steam detection."
        );
        #[cfg(target_os = "linux")]
        println!("  economy [simulation-seconds] | report [recording.jsonl]");
        return Ok(());
    }
    #[cfg(target_os = "linux")]
    if command == "report" {
        return economy::report(args.next().map(Into::into));
    }
    let root = install::locate()?;
    #[cfg(all(target_os = "linux", feature = "lab"))]
    if command == "shopping" {
        let index = args.next().context("Expected an island number")?.parse()?;
        let minutes = args
            .next()
            .context("Expected a duration in game minutes")?
            .parse()?;
        return economy::shopping::audit(&root, index, minutes);
    }
    #[cfg(all(target_os = "linux", feature = "lab"))]
    if command == "roads" {
        return economy::roads::audit(&root);
    }
    #[cfg(target_os = "linux")]
    if command == "economy" {
        return economy::run(&root, args.next().map(|n| n.parse()).transpose()?);
    }
    if matches!(command.as_str(), "setup" | "uninstall" | "check") {
        let remove = command == "uninstall";
        if command == "check" {
            profile::verify(&root)?;
        } else {
            profile::apply(&root, !remove)?;
            if remove {
                slot::remove(&root)?;
            } else {
                slot::setup(&root)?;
            }
        }
        let lan = expedition::presets().map(|s| Expedition::build(&root, s));
        let solo = expedition::solo_presets().map(|s| Expedition::solo(&root, s));
        for w in lan.into_iter().chain(solo) {
            let w = w?;
            if remove {
                if w.path(&root).try_exists()? {
                    w.remove(&root)?;
                }
            } else if command == "check" {
                w.verify(&root)?;
                if w.catalogued(&root)? != Some(true) {
                    println!("Waiting for Anno to index {}", w.title());
                }
            } else {
                w.install(&root)?;
            }
            println!("{}  {}", w.title(), w.code());
        }
        if command == "setup" {
            println!("Anno 1503 Plus installed. Start a new game and keep old saves separate.");
        }
        return Ok(());
    }
    if command == "play" {
        profile::verify(&root)?;
        #[cfg(target_os = "linux")]
        if root.join(".plus-library").is_file() {
            let status = std::process::Command::new("steam")
                .args(["-applaunch", "2820110", "--anno-1503-plus"])
                .status()?;
            anyhow::ensure!(status.success(), "Steam launch failed");
            return Ok(());
        }
        return web::open("steam://rungameid/2820110");
    }
    install::validate(&root)?;
    if matches!(command.as_str(), "ui" | "serve") {
        return web::run(&root, command == "ui");
    }
    let world = match args.next() {
        Some(code) => from_code(&root, &code)?,
        None if command == "preview" => Expedition::build(&root, Settings::default())?,
        _ => anyhow::bail!("Supply a world code. Run preview for the default."),
    };
    match command.as_str() {
        "preview" => (),
        "install" => {
            install::stopped()?;
            world.install(&root)?;
        }
        "remove" => {
            install::stopped()?;
            world.remove(&root)?;
        }
        "verify" => {
            world.verify(&root).context("World verification failed")?;
            println!(
                "{}",
                match world.catalogued(&root)? {
                    Some(true) => "Indexed by Anno",
                    Some(false) => "No matching lobby entry in the current Anno index",
                    None => "Waiting for Anno to build its index",
                }
            );
        }
        _ => anyhow::bail!("Unknown command. Try --help"),
    }
    println!(
        "{}\n{}\n{}\n{}",
        world.code(),
        world.digest,
        world.path(&root).display(),
        command
    );
    Ok(())
}
