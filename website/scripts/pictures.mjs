// Package handbook art for static hosting. No image processing runs in the browser.
import { mkdirSync, readFileSync, readdirSync, unlinkSync } from "node:fs"
import sharp from "sharp"

const { art } = JSON.parse(readFileSync(".generated/art.json"))
const { buildings, goods } = JSON.parse(readFileSync(".generated/rules.json"))
const dest = "public/pictures/"
mkdirSync(dest, { recursive: true })
const output = new Set()
function file(name) {
  output.add(name)
  return dest + name
}
const original = (name) => "public/original/" + name + ".png"
const preview = (image, name, size, quality = 83) =>
  image
    .resize(size, size, { fit: "inside", withoutEnlargement: true })
    .webp({ quality })
    .toFile(file(name + ".webp"))

// The tinted page header only exposes the far left of the home page panorama.
await preview(sharp(original("harbour")), "harbour", 1800, 77)
await preview(
  sharp(original("harbour")).extract({ left: 0, top: 100, width: 640, height: 370 }),
  "coast",
  480,
  55,
)
for (const name of ["harbour", "plates"])
  await preview(sharp(original(name)), name + "-gallery", 800, 78)
for (let i = 0; i < 9; i++) {
  await preview(
    sharp(original("plates")).extract({
      left: (i % 3) * 418,
      top: Math.floor(i / 3) * 418,
      width: 418,
      height: 418,
    }),
    "plate-" + i,
    280,
  )
}

// Catalogue IDs in reading order. Null cells contain unused studies.
// The hand-painted sheets have slightly uneven gutters, especially the raw materials.
const sheets = {
  materials: {
    rows: [
      [1, 2, 3, 4, 5],
      [6, 9, 10, 11, 12],
      [13, 14, 15, 16, 17],
      [18, 19, 20, 21, 22],
      [23, 27, 28, 29, 30],
    ],
    y: [0, 260, 501, 756, 984, 1254],
    x: [
      [0, 266, 495, 742, 978, 1254],
      [0, 261, 505, 738, 973, 1254],
      [0, 262, 501, 750, 979, 1254],
      [0, 264, 492, 746, 981, 1254],
      [0, 244, 496, 747, 980, 1254],
    ],
  },
  wares: {
    x: [
      [0, 247, 496, 752, 1009, 1254],
      [0, 247, 488, 762, 1003, 1254],
      [0, 247, 497, 764, 1003, 1254],
      [0, 251, 504, 727, 989, 1254],
      [0, 263, 488, 762, 1003, 1254],
    ],
    rows: [
      [31, 32, 33, 34, 35],
      [36, 37, 38, 39, 41],
      [42, 43, 44, 46, 47],
      [48, 49, 50, 51, 52],
      [53, null, null, null, null],
    ],
  },
  farms: {
    y: [0, 251, 502, 752, 985, 1254],
    x: [
      [0, 249, 502, 745, 993, 1254],
      [0, 251, 502, 747, 993, 1254],
      [0, 247, 500, 747, 991, 1254],
      [0, 249, 502, 743, 997, 1254],
      [0, 251, 500, 734, 991, 1254],
    ],
    rows: [
      [801, 803, 804, 805, 807],
      [808, 809, 810, 811, 812],
      [813, 814, 815, 817, 818],
      [819, 820, 821, 822, 823],
      [824, 1001, 1002, 1004, 1005],
    ],
  },
  shops: {
    y: [0, 251, 502, 749, 997, 1254],
    x: [
      [0, 249, 502, 746, 1001, 1254],
      [0, 251, 496, 747, 991, 1254],
      [0, 249, 492, 743, 991, 1254],
      [0, 245, 492, 746, 991, 1254],
      [0, 249, 493, 745, 993, 1254],
    ],
    rows: [
      [1006, 1008, 1009, 1012, 1013],
      [null, 1017, 1018, 1019, 1022],
      [1023, 1027, 1028, 1029, 1030],
      [1034, 1035, 1036, 1037, 1039],
      [1203, 1205, 1206, 1210, 1212],
    ],
  },
  mines: {
    rows: [
      [1214, 1217],
      [null, null],
    ],
  },
  industry: { rows: [[1014, 1216]], x: [[0, 861, 1774]] },
}
const sources = new Map()
for (const id of art.products) sources.set(id, "public/sprites/good-" + id + ".png")
for (const id of [...art.buildings, ...art.stands, ...art.plots])
  sources.set(id, "public/sprites/model-" + id + "-0.png")
const cuts = (n, extent) => Array.from({ length: n + 1 }, (_, i) => Math.round((i * extent) / n))
for (const [name, sheet] of Object.entries(sheets)) {
  const { data, info } = await sharp(original(name))
    .ensureAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true })
  const y = sheet.y ?? cuts(sheet.rows.length, info.height)
  for (const [r, row] of sheet.rows.entries()) {
    const x = sheet.x?.[r] ?? cuts(row.length, info.width)
    for (const [c, id] of row.entries()) {
      if (!id || art.buildings.includes(id) || art.products.includes(id)) continue
      if (sources.has(id)) throw Error("Duplicate illustration for " + id)
      const path = file(id + ".png")
      await sharp(data, { raw: info })
        .extract({
          left: x[c],
          top: y[r],
          width: x[c + 1] - x[c],
          height: y[r + 1] - y[r],
        })
        .png()
        .toFile(path)
      sources.set(id, path)
    }
  }
}
for (const { id, name } of [...goods, ...buildings]) {
  if (!sources.has(id))
    throw Error(`Missing public image for ${name} (${id}). Register a drawing or handbook illustration.`)
}
for (const [id, path] of sources) {
  const product = goods.some((g) => g.id === id)
  await preview(sharp(path), id + "-small", product ? 86 : 124)
  await preview(sharp(path), id, product ? 240 : 360, 89)
}
for (const path of readdirSync(dest)) if (!output.has(path)) unlinkSync(dest + path)
