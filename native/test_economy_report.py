"""Run the Linux CLI and check the offline report using synthetic town samples."""

import csv
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright


def sample(seat, step):
    return {
        "tick": step * 2000,
        "island": seat + 2,
        "seat": seat,
        "cash": 1000 - 4 * step,
        "population64": [64 * (80 + seat), 0, 0, 0, 0],
        "drinks": [256, 0, 0],
        "settlers": {
            "occupied": 3,
            "salt": int(step >= 5),
            "preserved": int(step >= 8),
            "school": 2,
            "luxuries": 0,
            "church": 0,
            "tavern": 3,
            "chapel": 2,
            "vegetables": int(step >= 6),
            "cloth": 2,
            "leather": 3,
            "citizen_diet": int(step >= 9),
        },
        "hungry": int(seat == 1 and step == 6),
        "orders": [
            {"sale": False, "good": 28, "price": 43, "slot": 2, "target": 1024},
            {"sale": True, "good": 7, "price": 31, "slot": 0, "target": 128},
        ] if seat == 1 and step >= 4 else [],
        "buildings": {"1311": 1, "1322": 2, "1347": 1, **({"825": 1} if step == 1 else {})},
        "capacity": 12800,
        "upkeep": 60,
        "sales_rate": 40,
        "income": 0 if step else None,
        "expense": 4 if step else None,
        "goods": {"7": [512 + 128 * step, 256, 96, 32]},
    }


def check(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(4000)
    page.goto(url)
    assert page.locator("#town option").count() == 2
    assert "Carrots,12,10,20,7.5,2.5" in export(page)
    page.select_option("#period", value="1")
    assert "Carrots,12,7.5,15,5.625,1.875" in export(page)
    page.select_option("#period", value="0")
    page.get_by_text("Building changes during this interval").click()
    farm = page.locator("#buildings tr").filter(has_text="Vegetable farm")
    assert farm.locator("td").all_text_contents()[1:] == ["–", "1", "1", "–"]
    assert not page.locator("#port").is_visible()
    page.select_option("#town", index=1)
    page.get_by_text("Port orders at the selected time").click()
    page.get_by_role("button", name="First salt bid", exact=False).click()
    assert page.input_value("#position") == "4"
    assert page.locator("#orders tr").first.locator("td").all_text_contents()[:4] == [
        "Buy 3", "Salt", "43", "4"
    ]
    assert page.locator("#orders tr").last.locator("td").all_text_contents()[:4] == [
        "Sell 1", "Carrots", "31", "0.5"
    ]
    page.get_by_role("button", name="First food shortage", exact=False).click()
    assert page.input_value("#position") == "6"
    assert page.locator("#metrics strong").nth(1).inner_text() == "1"
    for index in range(page.locator("#metric option").count()):
        page.select_option("#metric", index=index)
        assert page.locator("#legend span").count() > 0
    assert "School 2" in page.locator("#legend").inner_text()
    page.select_option("#metric", label="Settler homes preparing for citizenship")
    page.get_by_role("button", name="First citizen diet", exact=False).click()
    assert page.input_value("#position") == "9"
    assert "Citizen diet 1" in page.locator("#legend").inner_text()
    page.select_option("#metric", label="Settler homes with goods")
    page.get_by_role("button", name="Preserved food at home", exact=False).click()
    assert page.input_value("#position") == "8"
    assert "Preserved food 1" in page.locator("#legend").inner_text()
    page.select_option("#metric", label="Drinks inside taverns · t")
    assert "Potato spirits 1" in page.locator("#legend").inner_text()
    page.locator("canvas").click(position={"x": 58, "y": 30})
    assert page.input_value("#position") == "0"
    assert not page.locator("#port").is_visible()
    page.set_viewport_size({"width": 375, "height": 800})
    page.select_option("#metric", label="Food stands")
    legend = page.locator("#legend").inner_text()
    assert "Greengrocer 1" in legend and "Town market 2" in legend
    assert "Upgraded school" in page.locator("#buildings").text_content()
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    assert not errors, errors


def export(page):
    with page.expect_download() as download:
        page.click("#save")
    with download.value.path().open() as source:
        return [",".join(row) for row in csv.reader(source)]


if __name__ == "__main__":
    launcher = Path(__file__).resolve().parents[1] / "launch"
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        path = Path(work) / "town.jsonl"
        path.write_text(
            "".join(json.dumps(sample(s, i)) + "\n" for i in range(21) for s in range(2))
        )
        subprocess.run([launcher, "report", path], check=True)
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser.new_page(offline=True), path.with_suffix(".html").as_uri())
        older = sample(0, 0)
        for field in ("citizen_diet", "cloth", "leather", "vegetables"):
            del older["settlers"][field]
        path.write_text(json.dumps(older) + "\n")
        subprocess.run([launcher, "report", path], check=True)
        page = browser.new_page(offline=True)
        page.goto(path.with_suffix(".html").as_uri())
        assert page.locator("#metric option").count() == 11
        assert "citizenship" not in page.locator("#metric").inner_text()
        page.close()
        del older["settlers"]
        del older["orders"]
        path.write_text(json.dumps(older) + "\n")
        subprocess.run([launcher, "report", path], check=True)
        page = browser.new_page(offline=True)
        page.goto(path.with_suffix(".html").as_uri())
        assert page.locator("#metric option").count() == 9
        page.select_option("#metric", label="Drinks inside taverns · t")
        assert "Potato spirits 1" in page.locator("#legend").inner_text()
        browser.close()
        print("Offline town selector, chart, milestones, building changes and CSV passed.")
