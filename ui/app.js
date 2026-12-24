"use strict";
const $ = (id) => document.getElementById(id);
const token = document.querySelector("meta[name=plus]").content;
let reveal = false, previousWorld;
let world,
  timer,
  delayed,
  version = 0,
  busy = false;
const canvas = $("map"),
  ctx = canvas.getContext("2d");
const climate = ["Polar", "Tundra", "Northern", "Prairie", "Jungle", "Steppe"];
const names = { 1661: "Iron", 1561: "Gold", 1562: "Salt", 1563: "Gems", 1564: "Marble" };
const options = { count: [16, 24, 32], ai: [0, 1, 2, 3] };
function label(seat) {
  return [0, 7, 8, 9].includes(seat) ? "P" + ([0, 7, 8, 9].indexOf(seat) + 1) : "AI" + seat;
}
function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => ($("toast").hidden = true), 5200);
}
async function request(path, body = "") {
  const r = await fetch("/" + path, { method: "POST", headers: { "X-Plus": token }, body });
  const data = await r.json();
  if (!r.ok) throw Error(data.error);
  return data;
}
function draw() {
  const c = ctx,
    n = 1200;
  let noise = 7943;
  const rand = () => (noise = (Math.imul(noise, 1664525) + 1013904223) >>> 0) / 4294967296;
  c.save();
  const g = c.createRadialGradient(550, 530, 80, 600, 600, 860);
  g.addColorStop(0, "#215360");
  g.addColorStop(1, "#0d333f");
  c.fillStyle = g;
  c.fillRect(0, 0, n, n);
  c.translate(88, 88);
  c.lineWidth = 1;
  function line(a, b, x, y, color) {
    c.strokeStyle = color;
    c.beginPath();
    c.moveTo(a, b);
    c.lineTo(x, y);
    c.stroke();
  }
  for (let i = 0; i < 2000; i++) {
    const x = rand() * 1120 - 48,
      y = rand() * 1120 - 48;
    line(x, y, x + 2 + rand() * 12, y, "#b1e6d51d");
  }
  c.strokeStyle = "#c9b88999";
  c.strokeRect(-68, -68, 1160, 1160);
  c.strokeRect(-59, -59, 1142, 1142);
  c.textAlign = "center";
  c.textBaseline = "middle";
  c.font = "24px Georgia";
  c.fillStyle = "#ddc99e";
  for (let i = 0; i <= 8; i++) {
    const p = i * 128;
    line(0, p, 1024, p, "#c7e9e231");
    line(p, 0, p, 1024, "#c7e9e231");
    if (i < 8) {
      c.fillText("ABCDEFGH"[i], p + 64, -29);
      c.fillText("ABCDEFGH"[i], p + 64, 1053);
      c.fillText(i + 1, -28, p + 64);
      c.fillText(i + 1, 1053, p + 64);
    }
  }
  for (let i = 0; i < 16; i++) {
    const a = (i * Math.PI) / 8;
    line(512, 512, 512 + Math.cos(a) * 555, 512 + Math.sin(a) * 555, "#ffd99117");
  }
  // Draw the actual game height masks, including bays and inland water.
  for (const a of world.islands) {
    const mask = document.createElement("canvas");
    mask.width = mask.height = a.size;
    const m = mask.getContext("2d");
    for (const [x, y, w] of a.coast) m.fillRect(x, y, w, 1);
    c.save();
    c.translate(a.x, a.y);
    for (const [radius, color] of [
      [11, "#57b1ad24"],
      [5, "#81cabc55"],
      [2, "#efe0ac"],
    ]) {
      m.globalCompositeOperation = "source-atop";
      m.fillStyle = color.slice(0, 7);
      m.fillRect(0, 0, a.size, a.size);
      c.globalAlpha = radius === 11 ? 0.06 : radius === 5 ? 0.18 : 0.8;
      for (let angle = 0; angle < 6.28; angle += 0.7)
        c.drawImage(
          mask,
          Math.round(radius * Math.cos(angle)),
          Math.round(radius * Math.sin(angle)),
        );
    }
    c.globalAlpha = 1;
    m.fillStyle = !reveal ? "#ad9d70" : ["#e1e9dc", "#94b6a1", "#84ab73", "#cdb770", "#558e63", "#cb945c"][a.climate];
    m.fillRect(0, 0, a.size, a.size);
    m.globalCompositeOperation = "source-atop";
    for (let i = 0; i < (a.size * a.size) / 9; i++) {
      m.fillStyle = rand() < 0.5 ? "#193e293b" : "#f8e39430";
      m.fillRect(rand() * a.size, rand() * a.size, rand() * 4 + 1, rand() * 4 + 1);
    }
    c.drawImage(mask, 0, 0);
    c.restore();
  }
  for (const { seat, port } of world.islands.filter((a) => a.port)) {
    const [x, y] = port,
      ai = seat > 0 && seat < 4;
    c.save();
    c.translate(x, y);
    c.fillStyle = ai ? "#f68e70" : "#ffdf95";
    c.strokeStyle = "#0a2833";
    c.lineWidth = 5;
    c.beginPath();
    if (ai) {
      c.moveTo(0, -37);
      c.lineTo(37, 0);
      c.lineTo(0, 37);
      c.lineTo(-37, 0);
      c.closePath();
    } else c.arc(0, 0, 27, 0, Math.PI * 2);
    c.fill();
    c.stroke();
    c.fillStyle = "#112933";
    c.font = "bold 23px sans-serif";
    c.fillText(label(seat), 0, 1);
    c.restore();
  }
  c.restore();
}
// Match the simulation's five-tile prospecting bands. Ordinary terrain,
// ownership and building clearance are checked at placement in Anno.
function prospect(island, x, y) {
  const u = Math.floor(x) - island.x, v = Math.floor(y) - island.y;
  if (!island.coast.some(([start, row, n]) => row === v && u >= start && u < start + n))
    return "";
  const small = island.size >= 64 && island.size <= 128;
  const a = Math.floor(((small ? u : x) + 1) / 5);
  const b = Math.floor(((small ? v : y) + 1) / 5);
  const mix = island.x * 7919 + island.y * 104729 + island.size * 389;
  const kind = small
    ? (a + b + ((mix ^ (b * 31 + Math.floor(a / 3) * 137)) >>> 2)) % 3
    : (a + 2 * b + (Math.floor(a / 3) ^ Math.floor(b / 3))) % 3;
  return ["Clay", "Rock", ""][kind];
}
canvas.onpointermove = (e) => {
  if (!world) return;
  const r = canvas.getBoundingClientRect(),
    px = e.clientX - r.left,
    py = e.clientY - r.top;
  const x = (px * 1200) / r.width - 88,
    y = (py * 1200) / r.height - 88;
  const a = world.islands.find((a) => x >= a.x && x < a.x + a.size && y >= a.y && y < a.y + a.size);
  const el = $("tip");
  el.hidden = !a;
  if (!a) return;
  const info = [
    (a.port ? label(a.seat) + " · " : "") + a.size + " × " + a.size,
  ];
  if (reveal) info.push(
    climate[a.climate],
    [a.grain ? "Grain" : "", ...a.minerals.map((m) => names[m])].filter(Boolean).join(" · ") ||
      "No grain or ore",
  );
  if (reveal) {
    const deposit = prospect(a, x, y);
    if (deposit) info.push(deposit + " · " + Math.floor(x) + ", " + Math.floor(y));
  }
  el.textContent = info.join("\n");
  el.style.left = Math.max(0, Math.min(px + 10, r.width - el.offsetWidth)) + "px";
  el.style.top = Math.min(py + 12, r.height - el.offsetHeight) + "px";
};
canvas.onpointerleave = () => ($("tip").hidden = true);
function modal(html) {
  $("modal").innerHTML = html;
  $("dialog").showModal();
}
document.querySelector(".close").onclick = () => $("dialog").close();
$("guide").onclick = () =>
  modal(`<h2>Play with friends</h2><ol>
<li>Everyone needs the English Steam History Edition, a Ubisoft Connect session and the same Plus version.</li>
<li>Close Anno. Set up a world and send its code to your friends. They choose <b>Import code</b>.</li>
<li>Each player clicks <b>Install world</b> and launches Anno through Steam.</li>
<li>Open <b>Multiplayer → Custom</b>. One player chooses <b>Host LAN</b> and the rest choose <b>Join LAN</b>. Everyone needs the same set of worlds.</li><li>The host chooses <b>New game</b> and the scenario shown on this chart. Pick different flags.</li></ol>
<p>This is an experimental scenario. Lobby discovery, AI behavior and save recovery need live testing. Keep your original saves separate.</p>`);
function paint(data) {
  world = data;
  const s = data.settings;
  for (const [key, value] of Object.entries(s)) {
    $(key).value = value;
    if (options[key])
      for (const button of $(key).children)
        button.setAttribute("aria-pressed", +button.value === value);
  }
  $("status").textContent = "Steam · English files checked";
  $("climate").disabled = !s.layout;
  $("strength").disabled = !s.ai;
  $("aiHint").textContent = s.ai
    ? [
        "Standard game profiles. Equal starting gold and cargo.",
        "Hard game profiles. Equal starting gold and cargo.",
        "Hard profiles with 20,000 extra gold, 50 t of food and 100 t of tools per AI.",
      ][s.strength]
    : "Human players only. Four starting positions are reserved.";
  $("foodHint").textContent = [50, 25, 10][s.food] + " t of food per flagship."
    + (s.sea & 4 ? " Each fleet also gets an armed escort." : "");
  $("short").textContent = data.title;
  $("short").title = data.digest;
  $("state").textContent = data.installed ? "Installed · verified" : "Scenario";
  $("copy").disabled = $("apply").disabled = false;
  $("apply").textContent = data.installed ? "Launch via Steam" : "Install world";
  $("under").textContent = "Adds a separate scenario. Close Anno first.";
  if (data.installed) {
    $("under").innerHTML =
      '<button id="verify">Verify files</button> &nbsp; · &nbsp; <button id="remove">Remove world</button>';
    $("verify").onclick = () => update("verify", world.code);
    $("remove").onclick = () => {
      modal(
        '<h2>Remove this world?</h2><p>Keep its code if you want to reinstall it for saved games. Your saves will stay on disk.</p><button class="primary" id="confirm">Remove world</button>',
      );
      $("confirm").onclick = () => {
        $("dialog").close();
        update("remove", world.code);
      };
    };
  }
  draw();
}
async function update(action, body) {
  if (busy) return;
  const id = ++version;
  clearTimeout(delayed);
  const locked = !["preview", "import"].includes(action);
  if (locked) {
    busy = true;
    document.querySelector("form").inert = true;
  }
  $("apply").disabled = $("copy").disabled = true;
  try {
    const data = await request(action, body);
    if (version !== id) return;
    previousWorld = null;
    paint(data);
    if (action === "import") {
      $("dialog").close();
      tab("setup");
      toast("World code matched.");
    }
    if (locked)
      toast(
        {
          install: "World installed and verified.",
          verify:
            data.indexed === true
              ? "Files match. Anno indexed this world for 2–4 players."
              : data.indexed === false
                ? "Files match, but the game index has no matching lobby entry."
                : "Files match. Waiting for Anno to build its scenario index.",
          remove: "World removed.",
          play: "Launch requested through Steam.",
        }[action],
      );
  } catch (e) {
    if (id !== version) return;
    if ($("dialog").open) $("dialog").close();
    if (action === "preview") {
      world = null;
      ctx.clearRect(0, 0, 1200, 1200);
      $("under").textContent = "Select different settings or check game files.";
      $("short").textContent = "Check settings";
      $("status").textContent = "Preview unavailable";
    } else if (world) {
      paint(world);
      if (action === "verify" || action === "play") {
        $("state").textContent = "Check failed";
      }
    }
    toast(e.message);
  } finally {
    if (locked) {
      busy = false;
      document.querySelector("form").inert = false;
    }
  }
}
function change() {
  $("climate").disabled = +$("layout").value === 0;
  if ($("climate").disabled) $("climate").value = 0;
  ++version;
  clearTimeout(delayed);
  $("apply").disabled = $("copy").disabled = true;
  $("under").textContent = "Updating chart…";
  if (!$("seed").checkValidity()) {
    $("under").textContent = "Enter a whole number from 0 to 4294967295.";
    return;
  }
  delayed = setTimeout(
    () =>
      update(
        "preview",
        JSON.stringify(
          Object.fromEntries(
            ["seed", "count", "ai", "strength", "gold", "food", "disasters", "layout", "climate", "sea"].map((k) => [
              k,
              +$(k).value,
            ]),
          ),
        ),
      ),
    100,
  );
}
for (const [key, values] of Object.entries(options)) {
  for (const n of values) {
    const b = document.createElement("button");
    b.type = "button";
    b.value = n;
    b.textContent = n;
    b.onclick = () => {
      $(key).value = n;
      change();
    };
    $(key).append(b);
  }
  $(key).value = key === "ai" ? 2 : 24;
}
document.querySelector("form").oninput = change;
document.querySelector("form").onsubmit = (e) => e.preventDefault();
$("roll").onclick = () => {
  $("seed").value = crypto.getRandomValues(new Uint32Array(1))[0];
  change();
};
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(world.code);
    toast("World code copied. Send it to your group.");
  } catch {
    modal('<h2>World code</h2><input id="manual" readonly>');
    $("manual").value = world.code;
    $("manual").select();
  }
};
$("apply").onclick = () => update(world.installed ? "play" : "install", world.code);
$("join").onclick = () => {
  modal(
    '<h2>Import world</h2><p>Paste the host’s code to rebuild and compare the scenario on this PC.</p><form id="paste"><input required maxlength="100" id="code" placeholder="P1-…, P2-… or P3-…" aria-label="World code"><button class="primary">Check code</button></form>',
  );
  $("code").focus();
  $("paste").onsubmit = (e) => {
    e.preventDefault();
    update("import", $("code").value.trim());
  };
};
$("survey").onclick = () => {
  reveal = !reveal;
  $("survey").setAttribute("aria-pressed", String(reveal));
  $("survey").textContent = reveal ? "Hide resources" : "Show resources";
  $("tip").hidden = true;
  if (world) draw();
};
async function inspectSlot(route) {
  if (busy || !world || $("apply").disabled) return;
  const id = ++version;
  clearTimeout(delayed);
  try {
    const data = await request(route);
    if (version !== id || $("saved").hidden) return;
    if (!world?.chart) previousWorld = world;
    world = data;
    const s = data.settings;
    $("chartStatus").textContent = data.chart + " · Seed " + s.seed + " · " + s.count
      + " islands · " + s.ai + " rivals · " + $("sea").options[s.sea].textContent;
    draw();
  } catch (e) {
    if (version === id) $("chartStatus").textContent = e.message;
  }
}
$("soloChart").onclick = () => inspectSlot("solo-chart");
$("lanChart").onclick = () => inspectSlot("lan-chart");
async function tab(which) {
  for (const b of document.querySelectorAll(".tabs button[data-tab]"))
    b.classList.toggle("active", b.dataset.tab === which);
  $("setup").hidden = which !== "setup";
  $("saved").hidden = which !== "saved";
  if (which !== "saved") {
    if (world?.chart && previousWorld) {
      paint(previousWorld);
      previousWorld = null;
    }
    return;
  }
  try {
    const codes = await request("list");
    $("list").textContent = codes.length ? "" : "No Plus worlds installed yet.";
    for (const code of codes) {
      const [, seed, count, ai] = code.split("-");
      const b = document.createElement("button");
      b.textContent = "Seed " + seed + "   ·   " + count + " islands   ·   " + ai + " AI";
      const sub = document.createElement("small");
      sub.textContent = code;
      b.append(sub);
      b.onclick = () => update("import", code);
      $("list").append(b);
    }
  } catch (e) {
    toast(e.message);
  }
}
for (const b of document.querySelectorAll(".tabs button[data-tab]")) b.onclick = () => tab(b.dataset.tab);
update("preview", "");
