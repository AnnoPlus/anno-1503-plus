"""Exercise the browser report without requiring an active world."""

import shutil
import tempfile
from pathlib import Path

from lab import Run
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp:
    run = Run("review")
    run.out.rmdir()
    run.out = Path(tmp)
    run.add("fail", "Simulated crash", "</script><script>window.injected=true</script>")
    run.add("watch", "Example pickup", "Check storage")
    run.add("pass", "Test", "Passed", "towns.html")
    assert run.report() == 1
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        page = browser.new_page()
        page.goto((run.out / "index.html").as_uri())
        assert page.locator("article").count() == 3
        assert not page.evaluate("window.injected")
        for width in (1280, 380):
            page.set_viewport_size({"width": width, "height": 780})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click('button[value="watch"]')
        assert page.locator("article").count() == 1
        page.fill("input", "test")
        assert page.locator("article").count() == 0
        page.click('button[value="all"]')
        assert page.locator("article a").get_attribute("href") == "towns.html"
        browser.close()
print("Desktop, phone, HTML escaping, status filters and search passed")
