import { defineConfig } from "astro/config"
import { createReadStream, existsSync } from "node:fs"
import { execFileSync, execFile } from "node:child_process"
import { watch } from "chokidar"

function generate() {
  execFileSync("npm", ["run", "generate"], { stdio: "inherit" })
}
export default defineConfig({
  output: "static",
  devToolbar: { enabled: false },
  base: process.env.GUIDE_BASE || "/",
  trailingSlash: "always",
  integrations: [
    {
      name: "plus-rules",
      hooks: {
        "astro:config:setup": generate,
        "astro:server:setup": ({ server }) => {
          const game = process.env.GUIDE_GAME === "1"
          const folder = "../target/handbook-game/"
          const args = [
            "run",
            "--no-project",
            "--with",
            "pillow==12.2.0",
            "--with",
            "capstone",
            "python",
            "scripts/installed.py",
          ]
          function reload() {
            server.moduleGraph.invalidateAll()
            server.ws.send({ type: "full-reload" })
          }
          let refreshing = false,
            pending = false
          function refresh() {
            if (refreshing) {
              pending = true
              return
            }
            refreshing = true
            execFile("uv", args, (error) => {
              refreshing = false
              if (error) console.error(error)
              else reload()
              if (pending) {
                pending = false
                refresh()
              }
            })
          }
          if (game) {
            if (!existsSync(folder + "views.json")) execFileSync("uv", args, { stdio: "inherit" })
            else refresh()
            server.middlewares.use((req, res, next) => {
              const path = req.url?.split("?")[0]
              const file = path?.match(
                /^\/game-views\/((?:model|good|panel)-[0-9-]+(?:motion)?\.png)$/,
              )?.[1]
              if (!file) return next()
              if (
                !["127.0.0.1", "::1", "::ffff:127.0.0.1"].includes(req.socket.remoteAddress) ||
                !existsSync(folder + file)
              ) {
                res.writeHead(404).end()
                return
              }
              res.setHeader("Content-Type", "image/png")
              res.setHeader("Cache-Control", "private, no-store")
              createReadStream(folder + file).pipe(res)
            })
          }
          const inputs = watch(["../native", "../docs", "../README.md", "../src", "scripts", "public/original", "public/art"], {
            ignoreInitial: true,
            ignored: /__pycache__/,
          })
          let timer
          inputs.on("all", (_, file) => {
            if (game && (file.includes("native/") || file.endsWith("installed.py"))) refresh()
            clearTimeout(timer)
            timer = setTimeout(() => {
              try {
                generate()
                reload()
              } catch (error) {
                console.error(error)
              }
            }, 120)
          })
          server.httpServer?.once("close", () => inputs.close())
        },
      },
    },
  ],
})
