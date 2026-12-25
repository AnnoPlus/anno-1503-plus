import { models, icons } from "./art"
import { existsSync, readFileSync, readdirSync } from "node:fs"
import { marked } from "marked"
import { maintenance, construction, hulls, ranks, goods, url, slug, goodPath, buildings, buildingPath, victory, discord } from "./game"

export type Section = { title: string; id: string; source: string; md: string; html: string }
export type Chapter = { key: string; title: string; summary: string; image: number; sections: Section[] }
export const chapters: Chapter[] = []
function chapter(key: string, title: string, summary: string, image: number) {
  const ch: Chapter = { key, title, summary, image, sections: [] }
  chapters.push(ch)
  return ch
}
const start = chapter(
  "getting-started",
  "Getting started",
  "Install Plus and build your first settlement.",
  0,
)
const world = chapter("worlds", "World generation", "Choose a map, climate and starting supplies.", 1)
const homes = chapter("population", "Population & needs", "Feed your people and upgrade their homes.", 2)
const food = chapter("food", "Food & farming", "Grow crops, raise animals and stock your stalls.", 3)
const work = chapter("industry", "Industry & building", "Turn raw materials into finished goods.", 4)
const trade = chapter("trade", "Trade & shipping", "Connect islands and automate supply routes.", 5)
const fleet = chapter("fleet", "Fleet & defence", "Arm your ships and keep convoys supplied.", 6)
const lan = chapter("multiplayer", "Multiplayer & rivals", "Host a LAN game and meet your opponents.", 7)
const treasury = chapter(
  "prosperity",
  "Economy & victory",
  "Balance town expenses and pursue victory.",
  8,
)
export const chapterPath = (ch: Chapter) => url(ch.key + "/")
const routes = new Map<string, string>()
const table = (header: string, rows: string[][]) =>
  "| " +
  header +
  " |\n| " +
  header
    .split("|")
    .map(() => "---")
    .join(" | ") +
  " |\n" +
  rows.map((r) => "| " + r.join(" | ") + " |").join("\n")
const link = (name: string, src: string) => "[" + name + "](" + src + ")"
const markets = goods.filter((g) => g.price)
const tradeGoods = goods.filter((g) => g.picker).sort((a, b) => a.id - b.id)
const linkGood = (id: number) => {
  const g = goods.find((g) => g.id === id)!
  return link(g.name, goodPath(g))
}
function workshopTable(block: string, period: number) {
  const rows = block
    .trim()
    .split("\n")
    .slice(2)
    .map((row) => {
      const cells = row
        .split("|")
        .slice(1, -1)
        .map((s) => s.trim())
      const alias: Record<string, string> = {
        Forester: "Forester’s hut",
        "Small weapons smithy": "Swordsmith",
      }
      const b = buildings.find((b) => b.name === (alias[cells[0]] ?? cells[0]))
      if (!b) throw Error("Unknown building in industry guide: " + cells[0])
      const flow = (ts: typeof b.inputs) =>
        ts.map((t) => (t.rate * period) / 1000 + " t " + link(t.name, goodPath(t))).join(", ")
      const result = [link(b.name, buildingPath(b))]
      if (period === 4) result.push(b.unlock ?? cells[1])
      return [
        ...result,
        flow(b.inputs) || cells.at(-3)!,
        flow(b.outputs),
        String(b.upkeep?.[1] ?? cells.at(-1)),
      ]
    })
  return table(
    "Building | " + (period === 4 ? "Unlock | " : "") + "Inputs | Outputs | Gold per minute",
    rows,
  )
}
const liveTables: Record<string, () => string> = {
  "Building upkeep": () =>
    table("Building upkeep | Buildings | Quantity | Schedule", [
      [linkGood(75), maintenance.schools.join(", "), "1 t per building once Citizens arrive",
        `Every ${maintenance.bookPeriod} minutes`],
      ["Repairs", maintenance.civic.join(", "),
        `1 t of ${linkGood(70)} and 1 t of ${linkGood(73)} per group of up to ${maintenance.group}`,
        `Every ${maintenance.repairPeriod} minutes`],
    ]),
  "Picker page": () =>
    table(
      "Picker page | Product | Buy | Sell",
      tradeGoods.map((g) => [g.picker!, linkGood(g.id), String(g.buy), String(g.sell)]),
    ),
  "Row after wine": () =>
    table(
      "Row after wine | First | Second | Third | Fourth",
      Array.from({ length: Math.ceil(tradeGoods.length / 4) }, (_, i) => [
        String(i + 1),
        ...Array.from({ length: 4 }, (_, j) =>
          tradeGoods[i * 4 + j] ? linkGood(tradeGoods[i * 4 + j].id) : "",
        ),
      ]),
    ),
  "Retail product": () =>
    table(
      "Product | Counter | Gold per tonne",
      markets.map((g) => [link(g.name, goodPath(g)), g.stand!, String(g.price)]),
    ),
  Rank: () =>
    table(
      "Rank | Varieties | Food groups",
      ranks.map((r) => [r.name, String(r.count), r.groups.join(", ") || "Any staple"]),
    ),
  Dish: () =>
    table(
      "Food | First rank | Cycles | Contribution",
      goods
        .filter((g) => g.cycles)
        .map((g) => [
          link(g.name, goodPath(g)),
          ranks[g.tier!].name,
          String(g.cycles),
          g.groups!.join(", "),
        ]),
    ),
  Divisor: () =>
    table(
      "Divisor | Stock",
      [...new Set(goods.flatMap((g) => (g.divisor ? [g.divisor] : [])))]
        .sort((a, b) => a - b)
        .map((d) => [
          String(d),
          goods
            .filter((g) => g.divisor === d)
            .map((g) => link(g.name, goodPath(g)))
            .join(", "),
        ]),
    ),
  Construction: () =>
    table(
      "Construction | Wood | Planks | Nails | Cut stone | Glass | Furniture",
      [1346, 1347, 1379, 1322, 1323, 1324, 1330, 1021, 2223].map((id) => {
        const bill = construction.find((b) => b.id === id)!
        return [bill.name, ...[42, 70, 73, 92, 94, 95].map((g) =>
          String(bill.materials.find((m) => m.id === g)?.tons ?? 0))]
      }),
    ),
  Vessel: () =>
    table("Vessel | Planks | Nails", hulls.map((b) => [b.name, String(b.planks), String(b.nails)])),
  "New rank": () =>
    table(
      "New rank | Additional cost per house",
      ranks
        .slice(1)
        .map((r) => [r.name, r.costs.map((c) => c.tons + " t " + c.name).join(", ") || "None"]),
    ),
  Building: () =>
    link("Browse all production buildings and calculate inputs and outputs", url("production/")),
  Producer: () => link("Check running and paused costs in the production directory", url("production/")),
}
function refresh(md: string) {
  return md.replace(/(?:^\|.*(?:\n|$))+/gm, (block) => {
    const cells = block
      .split("\n")[0]
      .split("|")
      .map((c) => c.trim())
    if (cells[1] === "Building" && cells[2] === "Inputs") return workshopTable(block, 1) + "\n"
    if (["Workshop", "Building"].includes(cells[1]) && cells[2] === "Unlock")
      return workshopTable(block, 4) + "\n"
    if (cells[1] === "Building" && !cells[2]?.startsWith("Input time")) return block
    return liveTables[cells[1]] ? liveTables[cells[1]]() + "\n" : block
  })
}
const read = (path: string) => readFileSync("../" + path, "utf8")
const main = read("README.md")
export const edition = main.match(/English Steam build \*\*(\d+)/)?.[1] ?? ""
export const phase = main.match(/\[Download (v[\w.-]+)\]/)?.[1] ?? "Development"
function add(ch: Chapter, file: string, heading: string, body: string, title = heading) {
  const key = slug(heading)
  const section = {
    title: title.replace(/^5\.\d /, ""),
    id: key,
    source: file,
    md: refresh(body.trim() + "\n")
      .replace(/at least \d+ Aristocrats/g, "at least " + victory.population + " Aristocrats")
      .replace(
        /\d+ consecutive simulation minutes/g,
        victory.minutes + " consecutive simulation minutes",
      ),
    html: "",
  }
  ch.sections.push(section)
  routes.set(file + "#" + key, chapterPath(ch) + "#" + key)
  if (!routes.has(file)) routes.set(file, chapterPath(ch))
}
function split(md: string) {
  return md
    .split(/^#{1,4} /m)
    .slice(1)
    .map((part) => {
      const [heading, ...lines] = part.split("\n")
      return { heading: heading.trim(), body: lines.join("\n").trim() }
    })
}
const intro = split(main)
for (const [label, ch] of [
  ["Install", start],
  ["Start a single-player game", start],
  ["Restore or update", start],
  ["Set up a custom world", world],
  ["Optional world authoring", world],
  ["Host a LAN party", lan],
  ["Testing a saved game", lan],
  ["If discovery fails", lan],
] as const) {
  const part = intro.find((p) => p.heading === label)
  if (!part) throw Error("Review renamed README topic: " + label)
  const body = label.startsWith("Start")
    ? part.body
        .split("\n\n")
        .filter(
          (p, i) =>
            i < 5 || p.startsWith("**Building controls") || p.startsWith("**Planning production"),
        )
        .join("\n\n")
    : part.body
  add(ch, "README.md", label, body.replace("archive built below", "archive for your release"))
}
const assignments: Record<string, Chapter> = {
  "Manual upgrades": homes,
  "Shopping and advancement": homes,
  "Construction and education": homes,
  "Try it on Spice Coast": start,
  "Reading the warehouse": trade,
  "Shipping between your own ports": trade,
  "Automatic routes and foreign trade": trade,
  "Computer opponents and implementation": lan,
  "Supply and recovery": lan,
  "5.1 Progression and rival planning": lan,
  "5.3 Rival progression": lan,
  "Rival logistics": lan,
  "Storage and preservation": trade,
}
const defaults: Record<string, Chapter> = {
  "phase-3.md": food,
  "phase-5.md": work,
  "phase-6.md": trade,
  "phase-7.md": fleet,
  "phase-8.md": treasury,
}
function load(file: string, path: string) {
  const [first, ...parts] = split(read(path))
  const stands = parts.find((p) => p.heading === "Food stands and retail prices")
  const shopping = parts.find((p) => p.heading === "Shopping and advancement")
  if (stands && shopping) {
    const cut = stands.body.indexOf("The expanded panel")
    if (cut > 0) {
      shopping.body += "\n\n" + stands.body.slice(cut)
      stands.body = stands.body.slice(0, cut)
    }
  }
  const fallback =
    defaults[file] ??
    chapter(
      slug(file.replace(/\.md$/, "")),
      first.heading.replace(/^Phase \d+ · /, ""),
      file === "troubleshooting.md"
        ? "Solve common delivery, building and upgrade problems."
        : "Explore " + first.heading + ".",
      1,
    )
  routes.set(file, chapterPath(fallback))
  if (first.body) add(fallback, file, first.heading, first.body, "Overview")
  for (const { heading, body } of parts) {
    if (
      !body ||
      /^(Earlier solo tests|Ore Monopoly solo test|Sawmill and cooper test|Acceptance checks)/.test(
        heading,
      )
    )
      continue
    add(
      assignments[heading] ?? fallback,
      file,
      heading,
      body,
      heading === "Fourteen dishes" ? "Meals and variety" : heading,
    )
  }
}
for (const file of readdirSync("../docs")
  .filter((f) => /^phase-\d+\.md$/.test(f))
  .sort())
  load(file, "docs/" + file)
const extras = existsSync("../docs/guide") ? readdirSync("../docs/guide") : []
for (const file of extras.filter((f) => f.endsWith(".md")).sort()) load(file, "docs/guide/" + file)
const chapterKeys = new Set(chapters.map((c) => c.key))
if (
  chapterKeys.size !== chapters.length ||
  chapters.some((c) => ["goods", "artwork", "production", ""].includes(c.key))
)
  throw Error("A chapter URL conflicts with another page")
const artworkByURL = new Map(
  [...models.values(), ...icons.values()].map((item) => [item.href, item.thumb]),
)
for (const ch of chapters) {
  if (ch === start)
    ch.sections.sort(
      (a, b) => Number(a.id === "restore-or-update") - Number(b.id === "restore-or-update"),
    )
  const seen = new Set()
  for (const s of ch.sections) {
    if (seen.has(s.id)) throw Error("Duplicate heading " + s.id)
    seen.add(s.id)
    const clean = s.md
      .replace(
        /^.*(?:\[lab report\]|The \[live route test\]|Rust generates the worlds|For future additions, update).*$/gm,
        "",
      )
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label: string, href: string) => {
        if (href.startsWith("/") || href.startsWith("https://")) return link(label, href)
        const key = href.startsWith("#") ? s.source + href : href.replace(/^(?:\.\.\/|docs\/)/, "")
        return routes.has(key) ? link(label, routes.get(key)!) : label
      })
    s.html = marked
      .parse(clean, { async: false })
      .replace(/<a href="([^"]+)">/g, (anchor, href: string) => {
        const src = artworkByURL.get(href)
        return src
          ? anchor +
              '<img class="text-icon" width="32" height="32" loading="lazy" src="' +
              src +
              '" alt="">'
          : anchor
      })
      .replace(/<table>/g, '<div class="scroll"><table>')
      .replace(/<\/table>/g, "</table></div>")
  }
}
export const searchItems = [
  ...chapters.map((c) => [c.title, "Chapter", chapterPath(c), c.summary]),
  ["Game artwork", "Gallery", url("artwork/"), "Buildings, goods, models, sprites, illustrations"],
  [
    "Discord community",
    "Community",
    discord,
    "Join the Anno 1503 Plus Discord server for discussion, updates, bug reports and multiplayer",
  ],
  ["Fields & orchards", "Gallery", url("artwork/#fields"), "Vegetable beds and fruit trees"],
  ["Food stands", "Gallery", url("artwork/#markets"), "Market buildings"],
  ...goods.map((g) => [g.name, "Goods", goodPath(g), g.stand ?? ""]),
  ...buildings.map((b) => [
    b.name,
    "Production",
    buildingPath(b),
    [...b.inputs, ...b.outputs].map((i) => i.name).join(" "),
  ]),
  ...chapters.flatMap((c) =>
    c.sections.map((s) => [
      s.title,
      c.title,
      chapterPath(c) + "#" + s.id,
      s.html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " "),
    ]),
  ),
]
