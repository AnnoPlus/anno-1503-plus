import data from "../../.generated/rules.json"

export const url = (path = "") => import.meta.env.BASE_URL.replace(/\/?$/, "/") + path
export const discord = "https://discord.gg/xpNZ7CXT8X"
export const slug = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, "")
    .trim()
    .replace(/\s+/g, "-")
export const { ranks, victory, maintenance, construction, hulls } = data
export type Good = {
  id: number
  name: string
  groups?: string[]
  price?: number
  stand?: string
  buy?: number
  sell?: number
  picker?: string
  cycles?: number
  tier?: number
  divisor?: number
}
export type Building = (typeof data.buildings)[number]
const alphabetic = (a: { name: string }, b: { name: string }) => a.name.localeCompare(b.name, "en")
export const goods: Good[] = data.goods.sort(alphabetic)
export const buildings = data.buildings.sort(alphabetic)
export const goodPath = (g: { name: string }) => url("goods/" + slug(g.name) + "/")
export const buildingPath = (b: Building) => url("production/" + slug(b.name) + "/")
export const makers = (id: number) => buildings.filter((b) => b.outputs.some((item) => item.id === id))
export const users = (id: number) => buildings.filter((b) => b.inputs.some((item) => item.id === id))
export const weaponChoice = (id: number) => [1006, 1012, 1036].includes(id)
export function optional(b: Building, id: number) {
  return [820, 827, 1043].includes(b.id) && (id === 67 || b.id === 820)
}
export const art = (i: number) => `--plate:url(${url("pictures/plate-" + i + ".webp")})`
