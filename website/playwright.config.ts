import { defineConfig } from "@playwright/test"
import { existsSync } from "node:fs"
const systemBrowser = ["/usr/sbin/chromium", "/usr/bin/chromium"].find((p) => existsSync(p))
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:15805" + (process.env.GUIDE_BASE || "/").replace(/\/?$/, "/"),
    launchOptions: { executablePath: process.env.CI ? undefined : systemBrowser },
  },
  webServer: { command: "python3 scripts/test_server.py", port: 15805 },
})
