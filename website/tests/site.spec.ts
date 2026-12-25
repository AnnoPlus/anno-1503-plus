import { test, expect } from "@playwright/test"
import catalogue from "../.generated/art.json" with { type: "json" }
import data from "../.generated/rules.json" with { type: "json" }
const { art } = catalogue
test("the handbook can find a good and follow its suppliers", async ({ page }) => {
  await page.goto("./")
  await page.keyboard.press("/")
  const box = page.getByRole("searchbox")
  await expect(box).toBeFocused()
  await box.fill("books")
  await expect(page.locator(".chosen span")).toHaveText("Books")
  await box.press("Enter")
  await expect(page.getByRole("heading", { name: "Books", exact: true })).toBeVisible()
  await expect(page.locator("article")).toContainText("Promotion to Merchants")
  await page.getByText("Printing press", { exact: false }).first().click()
  await expect(page.getByRole("heading", { name: "Printing press" })).toBeVisible()
  const press = data.buildings.find((b) => b.name === "Printing press")!
  const expected = (minutes: number) => [
    ...press.inputs.map((t) => Math.ceil((t.rate * minutes) / 1000) + " t"),
    ...press.outputs.map((t) => Math.floor((t.rate * minutes) / 1000) + " t"),
  ]
  await page.locator("#count").fill("3")
  await page.locator("#eff").fill("50")
  await expect(page.locator("output[data-rate]")).toHaveText(expected(12))
  await page.locator("#duration").fill("1")
  await expect(page.locator("output[data-rate]")).toHaveText(expected(1.5))
  await page.locator("#reset").click()
  await expect(page.locator("output[data-rate]")).toHaveText(expected(8))
  await page.getByRole("link", { name: /^Paper / }).click()
  await expect(page).toHaveURL(/goods\/paper\/$/)
})
test("directories follow the source catalogue and support filters", async ({ page }) => {
  for (const [path, count] of [
    ["goods", data.goods.length],
    ["production", data.buildings.length],
  ] as const) {
    await page.goto(path + "/")
    const rows = page.locator("#entries a:visible")
    await expect(rows).toHaveCount(count)
    const pictures = rows.locator("img.entry-icon")
    await expect(pictures).toHaveCount(count)
    const urls = await pictures.evaluateAll((images) => images.map((i) => i.getAttribute("src")))
    expect(new Set(urls).size).toBe(count)
    expect(urls.every((url) => url?.endsWith("-small.webp"))).toBe(true)
    const filter = page.getByLabel("Filter directory")
    await filter.fill("nonexistent")
    await expect(rows).toHaveCount(0)
    await page.getByText("Clear filters").click()
    await expect(rows).toHaveCount(count)
    await filter.fill("cheese")
    await expect(rows.first()).toBeVisible()
  }
  await page.goto("food/")
  for (const item of data.goods) {
    if (!("price" in item)) continue
    const row = page
      .locator("tr")
      .filter({ has: page.getByRole("link", { name: item.name, exact: true }) })
    await expect(row.filter({ hasText: item.stand }).getByRole("cell").last()).toHaveText(
      String(item.price),
    )
  }
})
test("mobile menu, chapter anchors and layouts", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto("./")
  await page.getByLabel("Navigation", { exact: true }).click()
  await page.locator("summary").click()
  await page.locator("nav").getByText("Population & needs").click()
  await page.locator("aside").getByText("Construction and education").click()
  await expect(page).toHaveURL(/population\/#construction-and-education/)
  const pages = await page
    .locator(".choices a")
    .evaluateAll((nodes) => nodes.map((n) => n.getAttribute("href")!))
  for (const href of [
    "./",
    ...pages,
    "production/",
    "goods/",
    "goods/books/",
    "production/printing-press/",
  ]) {
    await page.goto(href)
    expect(await page.evaluate(() => document.documentElement.scrollWidth), href).toBeLessThanOrEqual(
      375,
    )
  }
})

test("the artwork gallery serves every view, the chicken cycle and the source sheets", async ({
  page,
}) => {
  await page.goto("artwork/")
  await expect(page.locator("#interface")).toHaveCount(0)
  const drawings = page.locator("[data-drawing]")
  const paths = await drawings.evaluateAll((nodes) =>
    nodes.flatMap((node) => {
      const item = JSON.parse((node as HTMLElement).dataset.drawing!)
      return [...item.frames, ...(item.motion || [])]
    }),
  )
  expect(new Set(paths).size).toBe(paths.length)
  expect(paths.length).toBe(
    (art.buildings.length + art.stands.length + art.plots.length) * 4 +
      art.products.length +
      4 * art.animated.length,
  )
  await page.getByRole("button", { name: "View Chicken farm" }).click()
  const modal = page.locator("#viewer")
  await expect(modal).toBeVisible()
  const image = modal.locator("#enlarged")
  await expect(image).toHaveAttribute("src", /1043-0-motion.png$/)
  await page.keyboard.press("ArrowLeft")
  await expect(image).toHaveAttribute("src", /1043-3-motion.png$/)
  await modal.getByText("Pause chickens").click()
  await expect(image).toHaveAttribute("src", /1043-3.png$/)
  const [file] = await Promise.all([
    page.waitForEvent("download"),
    modal.getByText("Download PNG").click(),
  ])
  expect(file.suggestedFilename()).toBe("model-1043-3.png")
  expect(await file.failure()).toBeNull()
  await modal.getByText("Open guide").click()
  await expect(page).toHaveURL(/production\/chicken-farm\/$/)
  await expect(page.locator(".banner img[src$='pictures/1043.webp']")).toHaveCount(1)
  await page.goto("artwork/")
  await expect(page.locator("#originals a[download]")).toHaveCount(art.sheets.length + 9)
  await page.setViewportSize({ width: 375, height: 812 })
  await page.getByRole("button", { name: "View Cheese" }).click()
  await expect(image).toHaveAttribute("src", /good-55.png$/)
  await expect(modal.getByRole("button", { name: "Next view" })).toBeHidden()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  await page.keyboard.press("Escape")
  await expect(modal).toBeHidden()
})

test("the Discord community link is integrated across navigation, home, chapters and search", async ({
  page,
}) => {
  const invite = "https://discord.gg/xpNZ7CXT8X"
  await page.goto("./")
  for (const link of [
    page.locator("header nav").getByRole("link", { name: "Discord" }),
    page.locator(".community-card"),
    page.locator("footer").getByRole("link", { name: "Discord" }),
  ]) {
    await expect(link).toBeVisible()
    await expect(link).toHaveAttribute("href", invite)
    await expect(link).toHaveAttribute("target", "_blank")
    await expect(link).toHaveAttribute("rel", /noopener/)
  }
  for (const width of [901, 1080, 1280, 375]) {
    await page.setViewportSize({ width, height: 812 })
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      `width ${width}`,
    ).toBeLessThanOrEqual(width)
  }
  await page.setViewportSize({ width: 1280, height: 812 })
  await page.keyboard.press("/")
  const box = page.getByRole("searchbox")
  await box.fill("discord")
  const hit = page.locator(".resultlist a.chosen")
  await expect(hit.locator("span")).toHaveText("Discord community")
  await expect(hit).toHaveAttribute("href", invite)
  await expect(hit).toHaveAttribute("target", "_blank")
  await page.keyboard.press("Escape")
  for (const chapter of ["multiplayer/", "troubleshooting/"]) {
    await page.goto(chapter)
    const noticeLink = page.locator(".notice a")
    await expect(noticeLink).toHaveAttribute("href", invite)
    await expect(noticeLink).toHaveAttribute("target", "_blank")
  }
})

test("goods connect to illustrated workshops and retail stalls", async ({ page }) => {
  await page.goto("goods/fish/")
  await expect(
    page.locator(".chain a").filter({ hasText: "Butcher & fishmonger" }).locator("img"),
  ).toBeVisible()
  await page.goto("goods/flour/")
  await expect(page.locator(".chain a img")).toHaveCount(await page.locator(".chain a").count())
  await page.getByRole("button", { name: "View Flour" }).click()
  await expect(page.locator("#picture-type")).toHaveText("Handbook illustration")
  await expect(page.locator("#save-art")).toHaveAttribute("href", /pictures\/14\.png$/)
  await expect(page.getByLabel("Next view")).toBeHidden()
})
