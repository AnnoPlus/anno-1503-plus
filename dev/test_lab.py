import unittest

from diagnostics import inspect
from margins import estimate, price_changes


def sample(n, seat=0):
    return {
        "tick": n * 2000,
        "seat": seat,
        "island": 4,
        "cash": 100,
        "population64": [64 * 100, 0, 0, 0, 0],
        "income": 1,
        "buildings": {"1054": 1},
        "hungry": 0,
        "goods": {},
        "lab": {
            "elapsed_ms": n * 1000,
            "read_us": 23,
            "workshops": [
                {"id": 1054, "x": 3, "y": 6, "outputs": [[90, 256]], "inputs": []}
            ],
        },
    }


def warnings(rows):
    return [r["detail"] for r in inspect(rows) if r["status"] == "watch"]


class LabTests(unittest.TestCase):
    def test_reprice_all_islands(self):
        rows = []
        for n in range(17):
            town = sample(n)
            town.update(income=10, expense=3, goods={"26": [9000, 100, 25, 128]})
            if n == 1:
                town["income"] = 1000  # Initial shopping, outside the test window.
            colony = sample(n)
            colony.update(island=2, income=0, expense=2, population64=[0] * 5)
            rows.extend([town, colony, sample(n, seat=1)])
        changes = price_changes([(26, -4), (62, 20)])
        ports = estimate(rows, 0, 4, 60, changes)
        self.assertEqual(ports[4], ([100, 0, 0, 0, 0], 105, 75))
        self.assertEqual(ports[2], ([0] * 5, -30, -30))
        self.assertEqual(sum(r[2] for r in ports.values()), 45)

    def test_repricing_rejects_missing_observations(self):
        rows = [dict(sample(n), expense=1) for n in range(16)]
        with self.assertRaises(ValueError):
            estimate(rows, 0, 0, 61, {})
        with self.assertRaises(ValueError):
            estimate(rows[:10] + rows[-1:], 0, 0, 50, {})
        rows[7]["income"] = None
        with self.assertRaises(ValueError):
            estimate(rows, 0, 0, 60, {})
        for changes in [[(28, -10)], [(24, 1), (24, 2)]]:
            with self.assertRaises(ValueError):
                price_changes(changes)

    def test_persistent_pickup_requires_continuous_backlog(self):
        rows = [sample(n, 1) for n in range(151)]
        for row in rows:
            row["lab"]["workshops"][0]["outputs"] = [[41, 5 * 256]]
            row["capacity"] = 100 * 256
        self.assertTrue(any("unchanged for 10 min" in w for w in warnings(rows)))
        rows[60]["goods"] = {"41": [100 * 256]}
        self.assertFalse(any("unchanged for 10 min" in w for w in warnings(rows)))
        rows[60]["goods"] = {}
        rows[60]["lab"]["workshops"][0]["outputs"] = [[41, 0]]
        self.assertFalse(any("unchanged for 10 min" in w for w in warnings(rows)))

    def test_timing_and_pickup(self):
        rows = [sample(i) for i in range(31)]
        self.assertIn("4.00×", inspect(rows)[0]["detail"])
        self.assertIn("pickup", warnings(rows)[0])
        rows[10]["lab"]["workshops"] = []
        self.assertFalse(warnings(rows))
        rows[10] = sample(10)
        rows[10]["income"] = None
        self.assertFalse(warnings(rows))

    def test_full_store_restarts_pickup_timer_for_that_good_only(self):
        rows = [sample(i) for i in range(62)]
        for row in rows:
            row["capacity"] = 512
            row["goods"]["90"] = [512 if row["tick"] <= 60000 else 256, 0, 0, 0]
            row["goods"]["42"] = [512, 0, 0, 0]
        self.assertFalse(warnings(rows[:-1]))
        self.assertIn("pickup", warnings(rows)[0])

    def test_legacy_and_growth(self):
        rows = [sample(i, 1) for i in range(151)]
        for row in rows:
            del row["lab"]
        self.assertEqual(len(warnings(rows)), 1)
        self.assertIn("ten minutes", warnings(rows)[0])
        rows[-1]["population64"][0] = 20 * 64
        rows[-1]["cash"] = -300
        self.assertEqual(len(warnings(rows)), 2)

    def test_dry_tavern_supply_and_recovery(self):
        rows = [sample(i, 2) for i in range(31)]
        for row in rows:
            row["lab"]["workshops"] = []
            row["population64"] = [0, 40 * 64, 0, 0, 0]
            row["buildings"]["1335"] = 1
            row["drinks"] = [0, 0, 0]
            row["goods"]["29"] = [255]
        self.assertTrue(any("Empty taverns" in w for w in warnings(rows)))
        for key, value in (
            ("goods", {"29": [255], "68": [1]}),
            ("drinks", [0, 0, 1]),
            ("income", None),
            ("drinks", None),
        ):
            previous = rows[15][key]
            rows[15][key] = value
            self.assertFalse(any("Empty taverns" in w for w in warnings(rows)))
            rows[15][key] = previous

    def test_human_services_and_separate_invoices(self):
        rows = [sample(i) for i in range(31)]
        for row in rows:
            row["lab"] = dict(row["lab"], workshops=[], overdue=17)
            row["population64"] = [0, 0, 40 * 64, 0, 0]
            row["buildings"]["1335"] = 1
            row["drinks"] = [0, 0, 0]
        self.assertEqual(len(warnings(rows)), 3)
        rows[15]["lab"]["overdue"] = 16
        rows[15]["drinks"][0] = 256
        self.assertEqual(warnings(rows), ["+120 s · Repairs overdue for two minutes"])
        del rows[15]["lab"]["overdue"]
        self.assertFalse(warnings(rows))

    def test_missing_counter_respects_combined_markets(self):
        rows = [sample(i, 1) for i in range(31)]
        for row in rows:
            row["hungry"] = 1
            row["goods"] = {"24": [2 * 256], "26": [4 * 256]}
        self.assertTrue(any("no animal counter" in w for w in warnings(rows)))
        for key in ("1310", "1322", "1323", "1324", "3311"):
            rows[15]["buildings"][key] = 1
            self.assertFalse(any("no animal counter" in w for w in warnings(rows)))
            del rows[15]["buildings"][key]
        rows[15]["income"] = None
        self.assertFalse(any("no animal counter" in w for w in warnings(rows)))

    def test_shortage_timeline(self):
        rows = [sample(i) for i in range(60)]
        for i, row in enumerate(rows):
            row["lab"]["workshops"] = [
                {
                    "id": 1058,
                    "x": 1,
                    "y": 1,
                    "outputs": [[94, 256 if i >= 40 else 0]],
                    "inputs": [[23, 256 if i >= 38 else 0]],
                }
            ]
            if i >= 45:
                row["goods"]["94"] = [256, 0, 0, 0]

        def checks():
            return {r["title"]: r["status"] for r in inspect(rows, "shortage")}

        self.assertEqual(checks()["Glass delivery"], "pass")
        self.assertEqual(checks()["Charcoal withheld"], "pass")
        rows[10]["goods"]["94"] = [256, 0, 0, 0]
        self.assertEqual(checks()["Glass delivery"], "fail")
        self.assertEqual(checks()["Charcoal withheld"], "fail")

    def test_recovery(self):
        rows = [sample(i) for i in range(32)]
        rows[-1]["lab"]["workshops"][0]["outputs"][0][1] = 0
        self.assertIn("later decreased", warnings(rows)[0])
        rows[-1]["lab"]["workshops"] = []
        rows[-2]["capacity"] = 512
        self.assertIn("Building absent", warnings(rows)[0])
        self.assertIn("town 0.00 t of 2 t", warnings(rows)[0])

    def test_ore_monopoly(self):
        rows = []
        for i in range(226):
            player, village = sample(i), sample(i, 2)
            player["population64"] = [640, 795 * 64, 0, 0, 0]
            player["settlers"] = {"occupied": 53}
            village["buildings"] = {"3311": 3}
            village["population64"][0] = 56 * 64
            rows.extend([player, village])
        rows[1]["goods"]["26"] = [0, 0, 0, 256]

        def checks():
            return {r["title"]: r["status"] for r in inspect(rows, "shortage")}

        result = checks()
        for title in ("Settler retention", "Settler recovery", "Village food"):
            self.assertEqual(result[title], "pass")
        self.assertNotIn(
            "Village · island 4",
            [
                r["title"]
                for r in inspect(rows)
                if r["status"] == "watch" and "ten minutes" in r["detail"]
            ],
        )
        rows[40]["population64"][1] = 784 * 64
        self.assertEqual(checks()["Settler occupancy"], "watch")
        rows[40]["settlers"]["occupied"] = 52
        rows[-2]["population64"][1] = 790 * 64
        rows[1]["goods"].clear()
        result = checks()
        for title in ("Settler retention", "Settler recovery", "Village food"):
            self.assertEqual(result[title], "fail")
        rows[-1]["goods"]["26"] = [0, 0, 0, 256]
        rows[13]["hungry"] = 1
        self.assertEqual(checks()["Village food"], "fail")

    def test_rival_recovery_and_pickup(self):
        rows = [sample(i, 1) for i in range(151)]
        for row in rows:
            row["population64"] = [0, 80 * 64, 0, 0, 0]
            row["expense"] = 2
            row["lab"]["workshops"][0]["outputs"] = [[59, 1024], [60, 1024]]
        rows[-1]["population64"] = [60 * 64, 0, 0, 0, 0]
        rows[-1]["goods"]["60"] = [256, 0, 0, 0]
        rows[-1]["hungry"] = 3
        rows[-1]["goods"]["26"] = [5 * 256, 0, 0, 0]
        rows[-1]["goods"]["24"] = [256, 0, 0, 0]
        rows[-2]["income"] = None
        results = {r["title"].split(" · ")[-1]: r for r in inspect(rows, "rivals")}
        self.assertEqual(results["advancement"]["status"], "watch")
        self.assertIn(
            "-15 gold/min · 149 cycles", results["last ten minutes"]["detail"]
        )
        self.assertEqual(results["food access"]["status"], "watch")
        self.assertEqual(results["Eggs"]["status"], "watch")
        self.assertEqual(results["Poultry"]["status"], "info")
        rows[-1]["population64"] = [0, 0, 80 * 64, 0, 0]
        self.assertFalse(
            any(
                r["status"] == "watch" and "advancement" in r["title"]
                for r in inspect(rows, "rivals")
            )
        )

    def test_first_citizen_is_separate_from_survival(self):
        rows = [sample(0, 1), sample(900, 1)]
        rows[-1]["population64"] = [0, 240 * 64, 0, 0, 0]

        def advancement():
            return next(
                r for r in inspect(rows, "rivals") if "advancement" in r["title"]
            )

        self.assertEqual(advancement()["status"], "watch")
        rows[0]["population64"] = [0, 240 * 64, 18 * 64, 0, 0]
        self.assertEqual(advancement()["status"], "info")
        self.assertIn("citizens or higher 0 · peak 18", advancement()["detail"])

    def test_meat_sales_do_not_hide_missing_produce(self):
        rows = [sample(i, 1) for i in range(230)]
        for n in (10, 50):
            rows[n]["buildings"]["825"] = 1
        rows[-1]["goods"].update({"40": [2048, 0, 0, 0], "24": [128, 0, 0, 128]})

        def warnings_for_town():
            return [r["title"].split(" · ")[-1] for r in inspect(rows, "rivals")
                    if r["status"] == "watch"]

        self.assertIn("potato access", warnings_for_town())
        self.assertIn("vegetable supply", warnings_for_town())
        rows[-1]["goods"]["40"][3] = 93
        self.assertIn("potato access", warnings_for_town())
        rows[-1]["goods"]["40"][3] = 256
        rows[-1]["goods"]["57"] = [128, 0, 0, 128]
        self.assertNotIn("potato access", warnings_for_town())
        self.assertNotIn("vegetable supply", warnings_for_town())

    def test_short_lived_replacement_farms(self):
        rows = [sample(i, 1) for i in range(20)]
        for i in (2, 3, 10):
            rows[i]["buildings"]["809"] = 1

        def losses():
            return [r for r in inspect(rows, "rivals") if "potato farms" in r["title"]]

        self.assertEqual(len(losses()), 1)
        for i in (2, 10):
            rows[i]["buildings"]["825"] = 1
        self.assertTrue(
            any("vegetable farms" in r["title"] for r in inspect(rows, "rivals"))
        )
        rows[3]["income"] = None
        self.assertFalse(losses())
        rows[3]["income"] = 1
        for row in rows[10:18]:
            row["buildings"]["809"] = 1
        self.assertFalse(losses())

    def test_house_deliveries_are_independent_of_stock(self):
        rows = [sample(i, 2) for i in range(2)]
        for r in rows:
            r["population64"] = [0, 240 * 64, 0, 0, 0]
            r["goods"]["7"] = [6 * 256]

        def deliveries():
            return [
                r["detail"]
                for r in inspect(rows, "rivals")
                if "settler deliveries" in r["title"]
            ]

        self.assertFalse(deliveries())
        rows[0]["settlers"] = {"occupied": 1, "citizen_diet": 0}
        self.assertIn("vegetables", deliveries()[0])
        rows[1]["settlers"] = {"occupied": 1, "citizen_diet": 1, "vegetables": 1}
        self.assertNotIn("vegetables", deliveries()[0])
        self.assertIn("preserved food", deliveries()[0])

    def test_simultaneous_church_materials(self):
        rows = [sample(i, 2) for i in range(2)]
        rows[0]["population64"] = [0, 240 * 64, 0, 0, 0]
        rows[0]["goods"]["92"] = [4 * 256]
        rows[1]["goods"]["94"] = [2 * 256]

        def materials():
            return [
                r["status"]
                for r in inspect(rows, "rivals")
                if "church materials" in r["title"]
            ]

        self.assertEqual(materials(), ["watch"])
        rows[1]["goods"]["92"] = [4 * 256]
        self.assertEqual(materials(), ["info"])
        rows[1]["buildings"]["1325"] = 1
        self.assertEqual(materials(), [])

    def test_rival_markets_need_customers_and_the_right_rank(self):
        rows = [sample(0, 1), sample(226, 1)]

        def markets():
            return {
                r["title"].split(" · ")[-1]: r["status"] for r in inspect(rows, "rivals")
            }

        rows[-1]["goods"]["26"] = [9000, 200, 0, 0]
        self.assertEqual(markets()["staple sales"], "watch")
        rows[-1]["buildings"]["1324"] = 1
        self.assertEqual(markets()["early market"], "watch")
        self.assertEqual(markets()["staple sales"], "watch")
        rows[-1]["goods"]["26"][3] = 128
        self.assertEqual(markets()["staple sales"], "info")
        capital = sample(0, 1)
        capital.update(island=2, population64=[0, 0, 0, 0, 500 * 64])
        rows.insert(1, capital)
        self.assertNotIn("early market", markets())

    def test_rival_survival_excludes_lost_towns_and_villages(self):
        towns = [sample(0, 1), sample(0, 2), sample(900, 2)]
        village = sample(900, 1)
        village["island"] = 5
        village["buildings"] = {"3311": 1}
        towns.append(village)
        checks = {r["title"]: r for r in inspect(towns, "progression")}
        self.assertEqual(checks["Settlement"]["status"], "pass")
        self.assertEqual(checks["Rival survival"]["status"], "watch")
        towns.append(sample(900, 1))
        checks = {r["title"]: r for r in inspect(towns, "progression")}
        self.assertEqual(checks["Rival survival"]["status"], "info")

    def test_rival_benchmark_counts_ports_and_requires_retention(self):
        rows = []
        for n in range(2701):
            town = sample(n, 1)
            town.update(expense=0, population64=[0, 0, 64 * 40, 0, 0])
            rows.append(town)

        def result():
            return next(
                r["status"] for r in inspect(rows, "progression")
                if r["title"] == "Rival 1 · three hours"
            )

        self.assertEqual(result(), "pass")
        rows[500]["population64"] = rows[501]["population64"] = [0] * 5
        self.assertEqual(result(), "watch")
        rows[500]["population64"] = rows[501]["population64"] = [64 * 40, 0, 0, 0, 0]
        rows[-1]["population64"] = [64 * 40, 0, 0, 0, 0]
        self.assertEqual(result(), "watch")
        rows[-1]["population64"] = [0, 0, 0, 64 * 40, 0]
        self.assertEqual(result(), "pass")
        for town in rows[1:]:
            rows.append(dict(town, island=2, income=0, expense=2, population64=[0] * 5))
        self.assertEqual(result(), "watch")

    def test_missing_placements(self):
        results = inspect([sample(0)], "production")
        self.assertEqual(sum(r["status"] == "fail" for r in results), 6)


if __name__ == "__main__":
    unittest.main()
