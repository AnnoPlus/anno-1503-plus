//! Automatic private IPv4 discovery for the Anno LAN selector.
use anno_1503_plus::{Settings, slot};
use anyhow::{Context, Result, bail, ensure};
use sha2::{Digest, Sha256};
use std::{
    fs,
    io::{Read, Write},
    net::{IpAddr, Ipv4Addr, SocketAddr, TcpListener, TcpStream, UdpSocket},
    thread::sleep,
    time::{Duration, Instant},
};
const PORT: u16 = 51503;
const TIMEOUT: Duration = Duration::from_secs(110);
const MAGIC: &[u8; 8] = b"APLAN004";
const NAMES: [&[u8]; 4] = [b"Admiral", b"Merchant", b"Navigator", b"Explorer"];

fn catalog() -> Result<[u8; 32]> {
    let mut hash = Sha256::new();
    hash.update(MAGIC);
    for filename in [
        "PlusLan.dll",
        "PlusPair.exe",
        "Anno1503.exe",
        "Data/BGruppen.dat",
        "View.dll",
        "AnnoGame.dll",
        "AnnoGameAddOn.dll",
        "AnnoSceneAddOn.dll",
        "AnnoWeltAddOn.dll",
        "AnnoFrame.dll",
        "AnnoScene.dll",
        "AnnoWelt.dll",
        "CompLogic.dll",
        "CompLogicClassic.dll",
    ] {
        hash.update(Sha256::digest(fs::read(filename)?));
    }
    let mut files = vec![];
    for f in fs::read_dir("Scenes/0500MultiEndlos")? {
        let p = f?.path();
        if p.extension().is_some_and(|x| x.eq_ignore_ascii_case("sze")) {
            files.push(p);
        }
    }
    files.sort();
    for file in files {
        let stem = file
            .file_stem()
            .unwrap()
            .to_str()
            .context("Unsupported scenario name")?;
        // This scenario is rebuilt and compared separately during pairing.
        if stem.eq_ignore_ascii_case(slot::ID) {
            continue;
        }
        hash.update(stem.as_bytes());
        hash.update(Sha256::digest(fs::read(&file)?));
        if stem.starts_with("AP") && stem.len() == 12 {
            let folder = std::path::Path::new("Scenes").join(stem);
            let mut islands = fs::read_dir(folder)?
                .map(|e| e.map(|f| f.path()))
                .collect::<std::io::Result<Vec<_>>>()?;
            islands.sort();
            for island in islands {
                if island
                    .extension()
                    .is_some_and(|e| e.eq_ignore_ascii_case("scp"))
                {
                    hash.update(island.file_name().unwrap().as_encoded_bytes());
                    hash.update(Sha256::digest(fs::read(island)?));
                }
            }
        }
    }
    Ok(hash.finalize().into())
}
fn ip(addr: SocketAddr) -> Result<Ipv4Addr> {
    let IpAddr::V4(v) = addr.ip() else {
        bail!("IPv4 required")
    };
    ensure!(
        v.is_private() || cfg!(test) && v.is_loopback(),
        "Not a LAN address"
    );
    Ok(v)
}
fn plan(
    local: Ipv4Addr,
    peer: Ipv4Addr,
    seat: usize,
    count: usize,
    others: &[Ipv4Addr],
) -> [u8; 480] {
    let mut out = [0; 480];
    out[..8].copy_from_slice(if count > 2 { b"ANNOROOM" } else { b"ANNOLAB1" });
    out[8] = if seat == 0 { 1 } else { 2 };
    out[12..16].copy_from_slice(&local.octets());
    out[16..20].copy_from_slice(&peer.octets());
    out[20] = seat as u8;
    out[24..24 + NAMES[0].len()].copy_from_slice(NAMES[0]);
    let name = NAMES[seat.max(1)];
    out[56..56 + name.len()].copy_from_slice(name);
    out[88] = count as u8;
    out[92] = others.len() as u8;
    for (i, p) in others.iter().enumerate() {
        let base = 96 + i * 36;
        out[base..base + 4].copy_from_slice(&p.octets());
        out[base + 4..base + 4 + NAMES[i + 2].len()].copy_from_slice(NAMES[i + 2]);
    }
    out
}
fn status(text: &str) {
    if !cfg!(test) {
        let _ = fs::write("PlusLAN.log", text);
    }
}
// Wine can map traffic on a secondary interface to the primary IP.
// Test the actual host socket path before handing a room to the game.
fn check_route(local: Ipv4Addr) -> Result<()> {
    let port = if cfg!(test) { 0 } else { 41503 };
    let listener = UdpSocket::bind((local, port)).context("Game UDP port unavailable")?;
    let client = UdpSocket::bind((
        if cfg!(test) {
            local
        } else {
            Ipv4Addr::UNSPECIFIED
        },
        0,
    ))?;
    client.connect(listener.local_addr()?)?;
    listener.set_read_timeout(Some(Duration::from_millis(750)))?;
    client.send(MAGIC)?;
    let mut msg = [0; 16];
    let (n, from) = listener
        .recv_from(&mut msg)
        .context("Host could not reach its LAN socket")?;
    ensure!(
        &msg[..n] == MAGIC && from == client.local_addr()? && from.ip() == local,
        "LAN adapter mismatch. Use your primary Wi-Fi or Ethernet network."
    );
    Ok(())
}
#[derive(Clone, Copy)]
struct World {
    options: slot::Options,
    digest: [u8; 32],
}
impl World {
    fn build(settings: Settings) -> Result<Self> {
        let digest = slot::publish(&std::env::current_dir()?.canonicalize()?, settings, None)?;
        Ok(Self {
            options: slot::encode(settings),
            digest,
        })
    }
    #[cfg(test)]
    fn example() -> Self {
        let options = slot::encode(Settings::default());
        Self {
            options,
            digest: Sha256::digest(options).into(),
        }
    }
}
// Ties a seat to this guest installation without sending a username or
// hardware identifier. Sort the same group identically on every reload.
fn identity(root: &std::path::Path) -> Result<[u8; 16]> {
    let dir = root.join("PlusBackups");
    ensure!(
        dir.symlink_metadata()?.is_dir() && dir.canonicalize()? == dir,
        "Missing Plus backups"
    );
    let path = dir.join("lan-seat");
    if !path.try_exists()? {
        let mut token = [0; 16];
        getrandom::fill(&mut token).map_err(|e| anyhow::anyhow!("Creating LAN identity: {e}"))?;
        let mut file = tempfile::NamedTempFile::new_in(&dir)?;
        file.write_all(&token)?;
        file.as_file().sync_all()?;
        file.persist_noclobber(&path)?;
    }
    let meta = path.symlink_metadata()?;
    ensure!(
        meta.is_file() && meta.len() == 16,
        "Invalid local LAN identity"
    );
    let mut token = [0; 16];
    fs::File::open(path)?.read_exact(&mut token)?;
    Ok(token)
}

struct Guest {
    remote: Ipv4Addr,
    token: [u8; 16],
    stream: TcpStream,
}
struct Room {
    humans: u8,
    grace: Duration,
    timeout: Duration,
}
impl Room {
    fn new(humans: u8) -> Result<Self> {
        ensure!(matches!(humans, 0 | 2..=4), "Invalid human player count");
        Ok(Self {
            humans,
            grace: Duration::from_secs(10),
            timeout: TIMEOUT,
        })
    }
}
fn host(
    udp: UdpSocket,
    tcp: TcpListener,
    key: [u8; 32],
    room: Room,
    build: impl FnOnce() -> Result<World>,
) -> Result<[u8; 480]> {
    let deadline = Instant::now() + room.timeout;
    let mut until = deadline;
    tcp.set_nonblocking(true)?;
    udp.set_nonblocking(true)?;
    let mut local = None;
    let mut guests: Vec<Guest> = vec![];
    let limit = if room.humans == 0 {
        3
    } else {
        room.humans as usize - 1
    };
    status("Host ready. Waiting for LAN clients.");
    while Instant::now() < until && guests.len() < limit {
        // Waiting guests must stay silent until the host sends the recipe.
        // Release a cancelled seat so the guest can start another search.
        let prior = guests.len();
        guests.retain(|g| matches!(g.stream.peek(&mut [0]),Err(e) if e.kind()==std::io::ErrorKind::WouldBlock));
        if prior > 0 && guests.is_empty() {
            local = None;
            until = deadline;
            status("Guests left. Waiting for new clients.");
        }
        let mut buf = [0; 64];
        if let Ok((40, addr)) = udp.recv_from(&mut buf)
            && ip(addr).is_ok()
            && &buf[..5] == b"APLAN"
        {
            if &buf[..8] == MAGIC && buf[8..40] == key {
                udp.send_to(&buf[..40], addr)?;
            } else {
                status("Different world packs. Install the same worlds on all PCs.");
                let _ = udp.send_to(b"APDIFFER", addr);
            }
        }
        if let Ok((mut stream, peer)) = tcp.accept() {
            let Ok(remote) = ip(peer) else { continue };
            let Ok(here) = ip(stream.local_addr()?) else {
                continue;
            };
            if remote == here
                || guests.iter().any(|g| g.remote == remote)
                || local.is_some_and(|v| v != here)
            {
                continue;
            }
            stream.set_nonblocking(false)?;
            stream.set_read_timeout(Some(Duration::from_secs(2)))?;
            stream.set_write_timeout(Some(Duration::from_secs(2)))?;
            if stream.read_exact(&mut buf[..56]).is_err() || &buf[..8] != MAGIC || buf[8..40] != key
            {
                continue;
            }
            let token = buf[40..56].try_into().unwrap();
            if guests.iter().any(|g| g.token == token) {
                status("Duplicate guest identity. Use independent installations.");
                continue;
            }
            if local.is_none() {
                check_route(here)?;
            }
            local = Some(here);
            stream.set_nonblocking(true)?;
            guests.push(Guest {
                remote,
                token,
                stream,
            });
            if room.humans == 0 && guests.len() == 1 {
                until = Instant::now() + room.grace;
            }
            status(&format!(
                "{} connected including host. Waiting for remaining players.",
                guests.len() + 1
            ));
        }
        sleep(Duration::from_millis(25));
    }
    let here = local.context("No matching LAN client joined")?;
    let count = guests.len() + 1;
    ensure!(
        room.humans == 0 || count == room.humans as usize,
        "Room incomplete. Expected {} players, got {count}",
        room.humans
    );
    guests.sort_unstable_by_key(|guest| guest.token);
    // Waiting and cancellation should not replace a previously played world.
    let world = build()?;
    for (i, guest) in guests.iter_mut().enumerate() {
        let stream = &mut guest.stream;
        stream.set_nonblocking(false)?;
        stream.write_all(&[count as u8, i as u8 + 1])?;
        stream.write_all(&world.options)?;
        stream.write_all(&world.digest)?;
    }
    let ack_deadline = Instant::now() + Duration::from_secs(15);
    for guest in &mut guests {
        let stream = &mut guest.stream;
        stream.set_read_timeout(Some(ack_deadline.saturating_duration_since(Instant::now())))?;
        let mut ack = [0; 32];
        stream
            .read_exact(&mut ack)
            .context("Guest left before verifying the world")?;
        ensure!(ack == world.digest, "Client world differs");
    }
    for guest in &mut guests {
        guest.stream.write_all(MAGIC)?;
    }
    let peers: Vec<_> = guests.iter().map(|g| g.remote).collect();
    Ok(plan(here, peers[0], 0, count, &peers[1..]))
}
fn join(
    udp: UdpSocket,
    destination: SocketAddr,
    key: [u8; 32],
    token: [u8; 16],
    prepare: impl FnOnce(Settings, [u8; 32]) -> Result<[u8; 32]>,
) -> Result<[u8; 480]> {
    udp.set_broadcast(true)?;
    udp.set_read_timeout(Some(Duration::from_millis(700)))?;
    let mut packet = [0; 40];
    packet[..8].copy_from_slice(MAGIC);
    packet[8..].copy_from_slice(&key);
    let until = Instant::now() + TIMEOUT;
    status("Looking for a local host.");
    while Instant::now() < until {
        udp.send_to(&packet, destination)?;
        let mut buf = [0; 64];
        let Ok((n, addr)) = udp.recv_from(&mut buf) else {
            continue;
        };
        if addr.port() != destination.port() || ip(addr).is_err() {
            continue;
        }
        if &buf[..n] == b"APDIFFER" {
            bail!("Different world packs or Plus versions. Install the same release and worlds.");
        }
        if buf[..n] != packet {
            continue;
        }
        // The loopback test runs several PCs on one kernel. Give each test
        // connection the source address of its corresponding discovery socket.
        #[cfg(test)]
        let connection = {
            use socket2::{Domain, Socket, Type};
            let socket = Socket::new(Domain::IPV4, Type::STREAM, None)?;
            socket.bind(&SocketAddr::new(udp.local_addr()?.ip(), 0).into())?;
            socket
                .connect_timeout(&addr.into(), Duration::from_secs(2))
                .map(|_| TcpStream::from(socket))
        };
        #[cfg(not(test))]
        let connection = TcpStream::connect_timeout(&addr, Duration::from_secs(2));
        let Ok(mut tcp) = connection else {
            continue;
        };
        let here = ip(tcp.local_addr()?)?;
        ensure!(here != ip(addr)?, "Use a separate PC");
        tcp.set_read_timeout(Some(TIMEOUT + Duration::from_secs(15)))?;
        tcp.set_write_timeout(Some(Duration::from_secs(2)))?;
        tcp.write_all(&packet)?;
        tcp.write_all(&token)?;
        status("Connected. Waiting for the host to finish collecting players.");
        let mut details = [0; 2];
        tcp.read_exact(&mut details)?;
        let [count, seat] = details;
        ensure!(
            (2..=4).contains(&count) && (1..count).contains(&seat),
            "Invalid room"
        );
        tcp.set_read_timeout(Some(Duration::from_secs(25)))?;
        let mut options: slot::Options = [0; 36];
        let mut expected = [0; 32];
        tcp.read_exact(&mut options)?;
        tcp.read_exact(&mut expected)?;
        let actual = prepare(slot::decode(options)?, expected)?;
        ensure!(actual == expected, "Local world differs from host");
        tcp.write_all(&actual)?;
        tcp.read_exact(&mut buf[..8])?;
        ensure!(&buf[..8] == MAGIC, "Room incomplete");
        return Ok(plan(here, ip(addr)?, seat as usize, count as usize, &[]));
    }
    bail!("No matching LAN host found. Check the installed worlds and local network.")
}
fn pair() -> Result<[u8; 480]> {
    let mut role = [0; 4];
    std::io::stdin().read_exact(&mut role)?;
    let mut options = [0; 36];
    std::io::stdin().read_exact(&mut options)?;
    let mut mode = [0; 8];
    std::io::stdin().read_exact(&mut mode)?;
    let humans = u32::from_le_bytes(mode[..4].try_into().unwrap()).try_into()?;
    let last = u32::from_le_bytes(mode[4..].try_into().unwrap());
    ensure!(last <= 1, "Invalid world selection");
    let root = std::env::current_dir()?.canonicalize()?;
    let role = u32::from_le_bytes(role);
    if role == 3 || role == 4 {
        let s = slot::solo(
            &root,
            if role == 3 {
                Some(slot::decode(options)?)
            } else {
                None
            },
        )?;
        let mut reply = [0; 480];
        reply[..8].copy_from_slice(b"APSOLO01");
        reply[8..44].copy_from_slice(&slot::encode(s));
        return Ok(reply);
    }
    let key = catalog()?;
    let any = Ipv4Addr::UNSPECIFIED;
    let reply = match role {
        1 => host(
            UdpSocket::bind((any, PORT))?,
            TcpListener::bind((any, PORT))?,
            key,
            Room::new(humans)?,
            || {
                World::build(if last == 1 {
                    slot::current(&root)?
                } else {
                    slot::decode(options)?
                })
            },
        )?,
        2 => join(
            UdpSocket::bind((any, 0))?,
            (Ipv4Addr::BROADCAST, PORT).into(),
            key,
            identity(&root)?,
            |s, expected| slot::publish(&root, s, Some(expected)),
        )?,
        _ => bail!("Choose a LAN role"),
    };
    Ok(reply)
}

#[cfg(windows)]
fn send_result(handle: usize, reply: &[u8; 480]) -> Result<()> {
    // The parent passes an inherited anonymous pipe in the local request.
    // stdout is also used by launcher diagnostics on some installations.
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetFileType(handle: usize) -> u32;
        fn WriteFile(
            handle: usize,
            buffer: *const u8,
            len: u32,
            written: *mut u32,
            overlapped: *mut std::ffi::c_void,
        ) -> i32;
    }
    let mut written = 0;
    // SAFETY: The kernel checks the handle. The synchronous write uses a
    // fixed-size initialized buffer and a live, writable byte count.
    unsafe {
        ensure!(GetFileType(handle) == 3, "Missing native results pipe");
        if WriteFile(
            handle,
            reply.as_ptr(),
            reply.len() as u32,
            &mut written,
            std::ptr::null_mut(),
        ) == 0
        {
            return Err(std::io::Error::last_os_error().into());
        }
    }
    ensure!(written == 480, "Incomplete room reply");
    Ok(())
}

fn main() -> Result<()> {
    #[cfg(windows)]
    let handle = {
        let mut bytes = [0; 8];
        std::io::stdin().read_exact(&mut bytes)?;
        u64::from_le_bytes(bytes) as usize
    };
    let reply = match pair() {
        Ok(plan) => {
            if &plan[..8] == b"APSOLO01" {
                status("Single-player world ready.");
            } else {
                status("Paired. Continue in Anno.");
            }
            plan
        }
        Err(e) => {
            let message = format!("{e:#}");
            status(&message);
            let mut error = [0; 480];
            error[..8].copy_from_slice(b"APERR003");
            error[8] = if message.starts_with("Different world packs") {
                2
            } else if message.starts_with("Room incomplete") {
                3
            } else {
                1
            };
            error
        }
    };
    #[cfg(windows)]
    send_result(handle, &reply)?;
    #[cfg(not(windows))]
    std::io::stdout().write_all(&reply)?;
    if &reply[..8] == b"APERR003" {
        std::process::exit(reply[8] as i32);
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    fn confirm(settings: Settings, expected: [u8; 32]) -> Result<[u8; 32]> {
        let digest: [u8; 32] = Sha256::digest(slot::encode(settings)).into();
        ensure!(digest == expected, "Simulated client mismatch");
        Ok(digest)
    }
    #[test]
    fn pair_two() -> Result<()> {
        let tcp = TcpListener::bind(("127.0.0.2", 0))?;
        let addr = tcp.local_addr()?;
        let udp = UdpSocket::bind(addr)?;
        let worker = std::thread::spawn(move || {
            host(
                udp,
                tcp,
                [7; 32],
                Room {
                    grace: Duration::from_millis(250),
                    ..Room::new(0)?
                },
                || Ok(World::example()),
            )
        });
        let client = join(
            UdpSocket::bind(("127.0.0.1", 0))?,
            addr,
            [7; 32],
            [7; 16],
            confirm,
        )?;
        let server = worker.join().unwrap()?;
        assert_eq!(&server[12..16], &client[16..20]);
        assert_eq!(&server[16..20], &client[12..16]);
        assert_eq!((server[20], client[20]), (0, 1));
        assert_eq!(&server[24..], &client[24..]);
        assert_eq!(server[88], 2);
        assert_eq!(server[8], 1);
        assert_eq!(client[8], 2);
        Ok(())
    }

    #[test]
    #[ignore = "requires local Steam game"]
    fn transfer_generated_world() -> Result<()> {
        let stock = anno_1503_plus::install::locate()?;
        let tmp = tempfile::tempdir()?;
        let root = tmp.path().canonicalize()?;
        let server = root.join("host");
        let guest = root.join("guest");
        for dir in [&server, &guest] {
            for path in [
                "Scenes/0500MultiEndlos/NewEarth.sze",
                "Languages/Eng/Scenes/0010SingleEndlos/03_1024_med_256.sze",
                "Languages/Eng/Scenes/0010SingleEndlos/06_1024_heavy_256.sze",
            ]
            .into_iter()
            .chain(
                include_str!("../islands.txt")
                    .lines()
                    .map(|l| l.split_whitespace().nth(4).unwrap()),
            ) {
                let dest = dir.join(path);
                fs::create_dir_all(dest.parent().unwrap())?;
                let original = stock.join(path);
                let archived = stock.join("PlusBackups/WorldTemplates").join(path);
                let source = if original.try_exists()? {
                    original
                } else {
                    archived
                };
                fs::copy(source, dest)?;
            }
            slot::setup(dir)?;
        }
        let mut wire = slot::encode(anno_1503_plus::expedition::presets()[2]);
        wire[28] = 3;
        wire[32] = 2;
        let settings = slot::decode(wire)?;
        let world = World {
            options: slot::encode(settings),
            digest: slot::publish(&server, settings, None)?,
        };
        let tcp = TcpListener::bind(("127.0.0.2", 0))?;
        let addr = tcp.local_addr()?;
        let udp = UdpSocket::bind(addr)?;
        let worker =
            std::thread::spawn(move || host(udp, tcp, [3; 32], Room::new(2)?, || Ok(world)));
        join(
            UdpSocket::bind(("127.0.0.1", 0))?,
            addr,
            [3; 32],
            [1; 16],
            |options, hash| {
                assert_eq!(options, settings);
                slot::publish(&guest, options, Some(hash))
            },
        )?;
        worker.join().unwrap()?;
        for path in [
            "Scenes/0500MultiEndlos/PlusCustom01.sze",
            "Scenes/0500MultiEndlos/PlusCustom01.htm",
            "Scenes/PlusCustom01/world.json",
        ]
        .map(String::from)
        .into_iter()
        .chain((0..32).map(|i| format!("Scenes/PlusCustom01/{i:02}.scp")))
        {
            assert_eq!(fs::read(server.join(&path))?, fs::read(guest.join(path))?);
        }
        Ok(())
    }

    #[test]
    fn four_distinct_players() -> Result<()> {
        let tcp = TcpListener::bind(("127.0.0.4", 0))?;
        let addr = tcp.local_addr()?;
        let udp = UdpSocket::bind(addr)?;
        let worker = std::thread::spawn(move || {
            host(udp, tcp, [42; 32], Room::new(4)?, || Ok(World::example()))
        });
        let mut clients = vec![];
        for last in 1..=3 {
            let socket = UdpSocket::bind((Ipv4Addr::new(127, 0, 0, last), 0))?;
            clients.push(std::thread::spawn(move || {
                join(socket, addr, [42; 32], [4 - last; 16], confirm)
            }));
        }
        let server = worker.join().unwrap()?;
        assert_eq!(&server[..8], b"ANNOROOM");
        assert_eq!(server[88], 4);
        assert_eq!(server[92], 2);
        for guest in clients {
            let client = guest.join().unwrap()?;
            assert_eq!(client[88], 4);
            assert_eq!(client[92], 0);
            let name = &client[56..88];
            assert!(name.starts_with(NAMES[4 - client[15] as usize]));
            let at = [56, 100, 136]
                .into_iter()
                .find(|&at| &server[at..at + 32] == name)
                .unwrap();
            let ip = if at == 56 { 16 } else { at - 4 };
            assert_eq!(&server[ip..ip + 4], &client[12..16]);
        }
        Ok(())
    }

    #[test]
    fn stable_identity() -> Result<()> {
        let temp = tempfile::tempdir()?;
        let root = temp.path().canonicalize()?;
        fs::create_dir(root.join("PlusBackups"))?;
        let first = identity(&root)?;
        assert_eq!(identity(&root)?, first);
        fs::write(root.join("PlusBackups/lan-seat"), b"broken")?;
        assert!(identity(&root).is_err());
        Ok(())
    }

    fn sockets() -> Result<(TcpListener, UdpSocket, SocketAddr)> {
        let tcp = TcpListener::bind(("127.0.0.4", 0))?;
        let addr = tcp.local_addr()?;
        Ok((tcp, UdpSocket::bind(addr)?, addr))
    }

    #[test]
    fn incomplete_room_leaves_slot_untouched() -> Result<()> {
        assert!(Room::new(1).is_err() && Room::new(5).is_err());
        let (tcp, udp, addr) = sockets()?;
        let worker = std::thread::spawn(move || {
            host(
                udp,
                tcp,
                [1; 32],
                Room {
                    timeout: Duration::from_millis(650),
                    ..Room::new(3)?
                },
                || panic!("incomplete room built world"),
            )
        });
        let result = join(
            UdpSocket::bind(("127.0.0.1", 0))?,
            addr,
            [1; 32],
            [1; 16],
            confirm,
        );
        assert!(result.is_err());
        assert!(
            worker
                .join()
                .unwrap()
                .unwrap_err()
                .to_string()
                .contains("Room incomplete")
        );
        Ok(())
    }

    #[test]
    fn ack_mismatch_blocks_host() -> Result<()> {
        let (tcp, udp, addr) = sockets()?;
        let worker = std::thread::spawn(move || {
            host(udp, tcp, [7; 32], Room::new(2)?, || Ok(World::example()))
        });
        let mut client = TcpStream::connect(addr)?;
        client.set_read_timeout(Some(Duration::from_secs(3)))?;
        client.write_all(MAGIC)?;
        client.write_all(&[7; 32])?;
        client.write_all(&[2; 16])?;
        let mut data = [0; 70];
        client.read_exact(&mut data)?;
        client.write_all(&[0; 32])?;
        assert!(
            worker
                .join()
                .unwrap()
                .unwrap_err()
                .to_string()
                .contains("Client world differs")
        );
        assert!(client.read_exact(&mut [0; 8]).is_err());
        Ok(())
    }

    #[test]
    fn mismatch_and_cancel_then_rejoin() -> Result<()> {
        let (tcp, udp, addr) = sockets()?;
        let worker = std::thread::spawn(move || {
            host(
                udp,
                tcp,
                [9; 32],
                Room {
                    timeout: Duration::from_secs(4),
                    ..Room::new(3)?
                },
                || Ok(World::example()),
            )
        });
        let rejected = join(
            UdpSocket::bind(("127.0.0.1", 0))?,
            addr,
            [8; 32],
            [1; 16],
            confirm,
        );
        assert!(
            rejected
                .unwrap_err()
                .to_string()
                .contains("Different world packs")
        );
        let mut cancelled = TcpStream::connect(addr)?;
        cancelled.write_all(MAGIC)?;
        cancelled.write_all(&[9; 32])?;
        cancelled.write_all(&[1; 16])?;
        drop(cancelled);
        sleep(Duration::from_millis(150));
        let other = std::thread::spawn(move || {
            join(
                UdpSocket::bind(("127.0.0.2", 0))?,
                addr,
                [9; 32],
                [2; 16],
                confirm,
            )
        });
        let again = join(
            UdpSocket::bind(("127.0.0.1", 0))?,
            addr,
            [9; 32],
            [1; 16],
            confirm,
        )?;
        let second = other.join().unwrap()?;
        let host = worker.join().unwrap()?;
        assert_eq!(host[88], 3);
        assert_eq!(host[92], 1);
        assert_eq!(&again[56..64], b"Merchant");
        assert_eq!(&second[56..65], b"Navigator");
        Ok(())
    }
}
