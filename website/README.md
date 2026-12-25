# Anno 1503 Plus player handbook

The site uses Astro and TypeScript. Build it from a checkout of the whole repository with Node 24, npm, Python 3.11+ with Pillow and a C11 compiler available as `cc` (or set `CC`). It needs no game installation. The output is plain HTML, CSS, JS, JSON, fonts and illustrations. No server process or API is required on the host.

## Preview and check

From the repository root, run these commands.

```sh
cd website
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
npm ci
npm run dev
```

Open the URL printed by Astro. The development server watches the mod sources, root README, docs and export scripts. After editing a rule, check the terminal for any exporter errors.

```sh
npm run check
npm run test:sync
npm run build
npx playwright install chromium
npm test
npm run preview
```

Each build verifies internal links, fragments and search destinations. Playwright checks the built pages in Chromium at desktop and mobile widths. The sync test changes the fish price, adds a topic and reverses both in a temporary copy. It checks the resulting HTML, page removal and search index.

## Keep the guide current

- Edit the game first. `scripts/guide.c` uses the native economy and production functions. `scripts/export.py` combines their results with the farm and cargo tables. The installer, rival planner and handbook share production rates and operating costs in `native/industry.def`. Special recipes live in `native/flows.h`. This supplies goods, producers, recipes, rates, running costs, unlocks, stand and trade prices, spoilage, promotion requirements and victory targets. Generated data lives in `.generated/`. Never edit it directly.
- For a new game mechanic, explain its effects in the same change. `src/lib/guide.ts` selects installation, world and LAN instructions from the root README and groups sections of `docs/phase-N.md` by subject. It replaces supported Markdown tables with live values. Check the narrative examples whenever a rule changes. Arbitrary code changes cannot generate explanations.
- To add a chapter, create `docs/guide/your-topic.md` with a unique filename, a single `# Title` and descriptive `## Headings` with text. The filename becomes the URL. Navigation, search and pages follow the file automatically. Remove inbound links when deleting a chapter.
- For a new data format, original building name or special production mode, update the exporter, the display logic in `src/lib/game.ts` and the relevant tests. Extend the table mappings when adding a new type of table. Generated production pages use ideal rates, so travel delays and interruptions must be explained separately.
- Serve the contents of `dist/` over HTTP. Opening the files directly from disk will break absolute paths and search.

## Game artwork

The default build renders the original Plus models, field stages, icons and animated chicken yard through `native/plus_art.py`. Register new models and sheets there and add the corresponding catalogue entry. The exporter uses the native camera angles, timings and frame sizes. The gallery, directories, calculators and guide tables share these files. Full sheets are available from the gallery. The public sprites show the original colours before the game maps them to its palettes.

For the installed colours, original goods, building models and interface previews on the game PC, run `npm run dev:game -- --port 15806`. This extra view requires the [interface workshop](../docs/ui-preview.md) and its local dependencies. Keep it on loopback at the domain root. The first run renders the workshop. Later starts reuse its last successful render while refreshing the views. Changes under `native/` trigger a new render. Restart the preview if the installation itself changes.

The interface examples use simulated stock values. Two original mines use construction thumbnails because their base sprite cannot be decoded. Local game images stay in `target/handbook-game/`. Only the local development server serves them. A static build never includes these files. The link checker rejects panel metadata in the static site.

## Hosting

[The handbook workflow](../.github/workflows/handbook.yml) builds and tests both URL layouts on pushes and pull requests. The downloadable `anno-1503-plus-handbook` artifact contains the root build. Publishing is off by default.

**GitHub Pages**. For a project site, enable Pages with GitHub Actions as the source, then set the repository variable `HANDBOOK_PAGES_BRANCH` to the branch to publish. Run the workflow on that branch. It uses `/${repository-name}/` as its path. To reproduce this layout locally, run `GUIDE_BASE=/anno-1503-plus/ npm run build` and `GUIDE_BASE=/anno-1503-plus/ npm test`.

**Cloudflare Pages**. Use the root artifact for a direct upload or connect the repository and keep the build root at the repository root. Use `cd website && python3 -m pip install -r requirements.txt && npm ci && npm run build` with output directory `website/dist`, Node 24, Python 3 and a C compiler. Leave `GUIDE_BASE` unset for a domain root. Ensure changes outside `website/` also trigger builds.

The artwork page links to the full-resolution original illustrations. Fonts and icons are bundled with their licenses under `licenses/`.

For the public catalogue, `scripts/pictures.mjs` packages the original Plus drawings and separate handbook illustrations in `public/original/`. The latter depict base-game goods and buildings independently and have a single view. Register each new illustration by catalogue ID in its sheet's row and column. The exporter prefers a Plus sprite when one exists and checks coverage of both directories. Cards use small WebP thumbnails, detail pages use larger previews, and the viewer and gallery link to full-resolution PNGs.
