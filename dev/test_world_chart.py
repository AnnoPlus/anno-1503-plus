"""Open the installed editor in Chromium and verify both read-only charts."""

import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with subprocess.Popen(
    [root / "dist/anno-1503-plus", "serve"],
    stdout=subprocess.PIPE,
    text=True,
    cwd=root,
) as server:
    try:
        url = server.stdout.readline().strip().split()[-1]
        assert url.startswith("http://127.0.0.1:")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1366, "height": 768})
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(url)
            page.wait_for_function("() => !!world && !!world.code")
            page.select_option("#sea", "5")
            page.wait_for_function("() => world?.code?.startsWith('P3-')")
            code = page.evaluate("world.code")
            assert page.evaluate("world.settings.sea") == 5
            assert not page.evaluate("reveal")
            page.click("[data-tab=saved]")
            for mode in ("solo", "lan"):
                page.click(f"#{mode}Chart")
                page.wait_for_function(
                    "mode => world?.chart?.toLowerCase() === mode", arg=mode
                )
                assert page.evaluate("world.islands.length === world.settings.count")
                assert not page.evaluate("reveal")
                page.click("#survey")
                assert page.evaluate("reveal")
                page.click("#survey")
            page.click("[data-tab=setup]")
            assert page.evaluate("world.code") == code
            page.click("#join")
            page.fill("#code", code)
            page.click("#paste button")
            page.wait_for_function("() => !document.querySelector('#dialog').open")
            assert page.evaluate("world.code") == code
            assert not errors, errors
            browser.close()
            print("Sea settings and both installed charts passed in Chromium.")
    finally:
        server.terminate()
