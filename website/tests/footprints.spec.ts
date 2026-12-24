import { test, expect } from "@playwright/test"
import catalogue from "../.generated/art.json" with { type: "json" }
import data from "../.generated/rules.json" with { type: "json" }

test("yard views, occupied tiles and downloads rotate together", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.emulateMedia({ reducedMotion: "reduce" })
  await page.goto("footprints/")
  const yards = page.locator("[data-views]")
  const { rebuilt, animated } = catalogue.art
  await expect(yards).toHaveCount(rebuilt.length)
  await expect(page.getByRole("button", { name: "Play animation" })).toBeVisible()
  await page.locator("#grid").click()
  await expect(page.locator("#grid")).toHaveAttribute("aria-pressed", "true")
  for (let turn = 0; turn < 4; turn++) {
    await expect
      .poll(() =>
        yards.evaluateAll((nodes) =>
          nodes.map((cell) => {
            const img = cell.querySelector("img")!
            return [
              cell.querySelector("strong")!.textContent,
              Array.from(cell.querySelectorAll("svg"))
                .find((svg) => getComputedStyle(svg).display !== "none")!
                .querySelectorAll("path").length,
              img.complete &&
              img.naturalWidth > 0 &&
              img.src === cell.querySelector<HTMLAnchorElement>("[download]")!.href
                ? img.src.split("/").pop()
                : null,
            ]
          }),
        ),
      )
      .toEqual(
        rebuilt.map((id) => {
          const lot = data.buildings.find((b) => b.id === id)!.lot.slice()
          return [
            (turn % 2 ? lot.reverse() : lot).join(" × "),
            lot[0] * lot[1],
            `model-${id}-${turn}.png`,
          ]
        }),
      )
    await expect(page.locator(".yard svg:visible")).toHaveCount(rebuilt.length)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
    await page.locator("#rotate").click()
  }
  await page.locator("#pause").click()
  await expect(page.locator('.yard img[src$="-motion.png"]')).toHaveCount(animated.length)
  const download = page.waitForEvent("download")
  await yards.first().locator("[download]").click()
  expect((await download).suggestedFilename()).toBe(`model-${rebuilt[0]}-0-motion.png`)
})
