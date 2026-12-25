import { readFileSync } from "node:fs"
import { art } from "../../.generated/art.json"
import { buildings, goods, buildingPath, goodPath, url } from "./game"

export { art }
type WorkshopPage = {
  title: string
  group: string
  states: { name: string; views: { name: string; file: string }[] }[]
}
const installed: { pages: WorkshopPage[]; thumbnails: number[] } | null =
  import.meta.env.DEV && process.env.GUIDE_GAME === "1"
    ? JSON.parse(readFileSync("../target/handbook-game/views.json", "utf8"))
    : null
export const panels = installed?.pages || []
export const local = !!installed
export const nativeURL = (file: string) => url("game-views/" + file)
export const sheetURL = (name: string) => url("sprites/sheet-" + name + ".png")
export type Drawing = {
  product: boolean
  illustration: boolean
  thumb: string
  preview: string
  name: string
  href: string
  frames: string[]
  motion?: string[]
  type: string
}
function drawing(id: number, name: string, href: string, type: string): Drawing {
  const product = type === "Goods"
  const thumbnail = installed?.thumbnails.includes(id)
  const src = local ? nativeURL : (file: string) => url("sprites/" + file)
  const illustration =
    !local &&
    (product ? !art.products.includes(id) : type === "Buildings" && !art.buildings.includes(id))
  const frames = illustration
    ? [url("pictures/" + id + ".png")]
    : product
      ? [src("good-" + id + ".png")]
      : Array.from({ length: thumbnail ? 1 : 4 }, (_, t) => src("model-" + id + "-" + t + ".png"))
  return {
    name,
    href,
    product,
    illustration,
    thumb: local ? frames[0] : url("pictures/" + id + "-small.webp"),
    preview: local ? frames[0] : url("pictures/" + id + ".webp"),
    type: illustration ? "Handbook illustration" : thumbnail ? "Construction button" : type,
    frames,
    ...(art.animated.includes(id)
      ? { motion: frames.map((f) => f.replace(".png", "-motion.png")) }
      : {}),
  }
}
export const models = new Map(
  buildings.map((b) => [b.id, drawing(b.id, b.name, buildingPath(b), "Buildings")]),
)
export const icons = new Map(goods.map((g) => [g.id, drawing(g.id, g.name, goodPath(g), "Goods")]))
export const fields = art.plots.map((id, i) =>
  drawing(
    id,
    (i < 4 ? "Vegetable beds" : "Fruit trees") + " · Stage " + ((i % 4) + 1),
    models.get(i < 4 ? 825 : 826)!.href,
    "Fields",
  ),
)
const counters = [...new Set(goods.flatMap((g) => (g.stand ? [g.stand] : [])))]
const civic = art.stands.map((id, i) =>
  drawing(
    id,
    ["Butcher & fishmonger", "Greengrocer", "Dairy stall", "Baker's stall",
      "Town market", "Grand market", "Aristocrats' market", "School", "Upgraded school", "University"][i],
    url(id >= 1346 ? "industry/#schools-and-universities" : "food/#food-stands-and-retail-prices"),
    id >= 1346 ? "Education" : "Food stands",
  ),
)
export const stands = civic.filter((item) => item.type === "Food stands")
if (counters.some((name) => !stands.some((s) => s.name === name))) throw Error("Review stand artwork names")
export const gallery = [
  { key: "buildings", title: "Production buildings", items: art.buildings.map((id) => models.get(id)!) },
  { key: "markets", title: "Food stands & markets", items: stands },
  { key: "education", title: "Schools & university", items: civic.filter((item) => item.type === "Education") },
  { key: "fields", title: "Fields & orchards", items: fields },
  { key: "products", title: "Goods", items: art.products.map((id) => icons.get(id)!) },
]
