"""Smoke test a generated house draft with Chromium. See docs/ui-preview.md."""

from playwright.sync_api import sync_playwright
import json
import shutil
import sys
from pathlib import Path

page = Path(
    sys.argv[1] if len(sys.argv) > 1 else "target/ui-preview/houses.html"
).resolve(strict=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
    p = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(page.as_uri())
    n = 0
    for i in range(5):
        p.select_option("#rank", index=i)
        for j in range(p.locator("#example option").count()):
            p.select_option("#example", index=j)
            for k in range(2):
                p.select_option("#size", index=k)
                assert p.locator("#status").inner_text().startswith("No overlap"), (
                    i,
                    j,
                    k,
                    p.locator("#status").inner_text(),
                )
                n += 1
    assert n == 18
    print(n, "pairs")
    p.select_option("#rank", index=1)
    p.select_option("#size", index=0)
    part = p.locator('[data-name="Food row"]').first
    r = part.bounding_box()
    p.mouse.move(r["x"] + 8, r["y"] + 10)
    p.mouse.down()
    p.mouse.move(r["x"] + 10, r["y"] + 12)
    p.mouse.up()
    assert p.input_value("#dx") == "2"
    p.keyboard.press("ArrowDown")
    assert p.input_value("#dy") == "3"
    p.locator("#undo").click()
    assert p.input_value("#dy") == "2"
    p.locator("#reset").click()
    p.select_option("#item", "Fish")
    p.fill("#dx", "25")
    p.press("#dx", "Enter")
    assert "overlap" in p.inner_text("#status") and p.locator("#status.warn").count()
    p.fill("#notes", "Sample")
    p.reload()
    p.select_option("#item", "Fish")
    assert p.input_value("#dx") == "25"
    p.check("#before")
    assert p.input_value("#dx") == "0"
    p.uncheck("#before")
    p.click("#reset")
    for a in p.locator("figure button,#export").all():
        # The full suite exports after rendering all panels, often with Anno running.
        with p.expect_download(timeout=10000) as d:
            a.click()
        data = d.value.path().read_bytes()
        if d.value.suggested_filename.endswith("json"):
            assert json.loads(data)["notes"] == "Sample"
        else:
            assert data[:4] == b"\x89PNG"
    assert not errors, errors
    print("drag, keyboard, reset, undo, reload, conflicts, notes and exports passed")
    b.close()
