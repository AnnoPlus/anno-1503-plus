"""One report per run, including failed checks and interrupted recordings."""

import argparse
import json
import os
import shutil
import subprocess as sp
import sys
import time
from datetime import datetime
from pathlib import Path

from clock_trial import FACTORS, batch, launch
from diagnostics import inspect, read_trace
from live import CASES, Driver

ROOT = Path("target/lab").resolve()
BINARY = ROOT / "rust/release/anno-1503-plus"
BUILD = [
    "cargo",
    "build",
    "--locked",
    "--release",
    "--features",
    "lab",
    "--target-dir",
    ROOT / "rust",
    "--bin",
    "anno-1503-plus",
]


class Run:
    def __init__(self, title):
        self.title = title
        self.out = ROOT / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.out.mkdir(parents=True)
        self.results = []
        self.trace = self.out / "towns.jsonl"
        print(self.out / "index.html", flush=True)

    def add(self, status, title, detail, link=None):
        print(status, title, detail, flush=True)
        self.results.append(
            {"status": status, "title": title, "detail": detail, "link": link}
        )

    def command(self, title, args, link=None):
        log = self.out / f"{len(self.results) + 1:02}.log"
        start = time.monotonic()
        try:
            with log.open("w") as f:
                sp.run(args, stdout=f, stderr=sp.STDOUT, check=True, timeout=300)
        except (OSError, sp.SubprocessError) as e:
            self.add("fail", title, str(e), log.name)
            return False
        lines = log.read_text(errors="replace").strip().splitlines()
        detail = f"{time.monotonic() - start:.2f} s"
        if lines:
            detail += " · " + lines[-1][:220]
        self.add("pass", title, detail, link or log.name)
        return True

    def checks(self, full, captures):
        if self.command(
            "Compile simulation fixtures", ["make", "-f", "dev/Makefile", "-j2"]
        ):
            self.command(
                "Accelerated production and economic stress", [ROOT / "bin/fast"]
            )
            self.command(
                "Progression, household demand, shortages and freight",
                [ROOT / "bin/test_household"],
            )
        py = sys.executable
        self.command("AI planning and competition", [py, "native/test_ai.py"])
        self.command("Recorder and warning rules", [py, "dev/test_lab.py"])
        if not full:
            return
        self.command(
            "Rust tools and recorder",
            [
                "cargo",
                "test",
                "--locked",
                "--features",
                "lab",
                "--target-dir",
                ROOT / "rust",
            ],
        )
        self.command("Solo clock steps and rollback", [py, "dev/test_clock.py"])
        self.command("Test report in Chromium", [py, "dev/test_report.py"])
        self.command("Installed world charts", [py, "dev/test_world_chart.py"])
        game = os.environ["ANNO1503_DIR"]
        self.command(
            "Cargo, automatic routes and foreign trade",
            [py, "native/test_cargo.py", game],
        )
        self.command(
            "Installed farms and menus", [py, "native/test_farms.py", game]
        )
        self.command("Panel bounds and artwork", [py, "native/test_ui_preview.py"])
        if captures and not captures.is_dir():
            raise ValueError(f"No capture directory at {captures}")
        preview = self.out / "ui"
        args = [py, "native/ui_preview.py", "--out", preview, "--strict"]
        if captures:
            args.extend(["--captures", captures])
        if self.command("Interface, rotations and zooms", args, "ui/index.html"):
            self.command(
                "House panels in Chromium",
                [py, "native/test_house_editor.py", preview / "houses.html"],
            )
        self.command("Town accounts in Chromium", [py, "native/test_economy_report.py"])

    def report(self):
        data = {"title": self.title, "run": self.out.name, "results": self.results}
        raw = json.dumps(data, indent=2)
        (self.out / "results.json").write_text(raw)
        template = Path("dev/report.html").read_text()
        (self.out / "index.html").write_text(
            template.replace("__RESULTS__", raw.replace("<", r"\u003c"))
        )
        print(self.out / "index.html", flush=True)
        return int(any(r["status"] == "fail" for r in self.results))

    def analyze(self, case=None):
        for row in inspect(read_trace(self.trace), case):
            self.add(**row)
        shot = self.out / "captures/mines.png"
        if shot.exists():
            self.command(
                "Live construction menu", [sys.executable, "dev/test_mines.py", shot]
            )
        self.command(
            "Interactive town accounts", [BINARY, "report", self.trace], "towns.html"
        )

    def record(self, seconds, case, speed_key="F7"):
        factor = batch()
        if factor > 1:
            self.add(
                "info",
                "Experimental solo clock",
                f"Repeating each AI and world step {factor} times",
            )
        driver = Driver(self.out) if case else None
        if driver:
            self.add(
                "info",
                "Live test",
                f"{case} · {seconds} simulation seconds · {speed_key} after setup",
            )
            driver.start(case, factor, speed_key)
        log = self.out / "record.log"
        deadline = time.monotonic() + (
            max(465, seconds * 2 + 120) if driver else max(120, seconds * 3)
        )
        change_speed = factor > 1 or speed_key != "F7"
        built = recovered = False
        with (
            log.open("w") as output,
            sp.Popen(
                [BINARY, "economy", str(seconds)],
                cwd=self.out,
                env={**os.environ, "ANNO_LAB_BATCH": str(factor)},
                stdout=output,
                stderr=sp.STDOUT,
            ) as proc,
        ):
            try:
                trace = None
                while proc.poll() is None:
                    if driver:
                        driver.guard()
                    if time.monotonic() > deadline:
                        raise TimeoutError(
                            "Wall limit reached. Check for pause, simulation stall or no towns."
                        )
                    if trace is None:
                        trace = next(
                            (self.out / "target/economy").glob("*.jsonl"), None
                        )
                    if trace and trace.stat().st_size:
                        if driver and time.time() - trace.stat().st_mtime > 20:
                            raise TimeoutError(
                                "No accounting update for 20 wall seconds"
                            )
                        if case in ("production", "shortage") and (
                            not built or (case == "shortage" and not recovered)
                        ):
                            rows = read_trace(trace)
                            elapsed = (rows[-1]["tick"] - rows[0]["tick"]) / 500
                            if not built and elapsed >= 10:
                                driver.build(case)
                                built = True
                                if change_speed and case == "production":
                                    driver.key(speed_key)
                            if case == "shortage" and not recovered and elapsed >= 140:
                                driver.build(case, recover=True)
                                recovered = True
                                if change_speed:
                                    driver.key(speed_key)
                    time.sleep(0.5)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=5)
                trace = next((self.out / "target/economy").glob("*.jsonl"), None)
                if trace:
                    trace.rename(self.trace)
        lines = log.read_text().splitlines()
        if proc.returncode or "Lab duration reached" not in lines:
            raise RuntimeError(
                "Recording stopped early. " + (lines[-1] if lines else "See record.log")
            )
        self.add(
            "pass",
            "Simulation clock",
            f"Reached {seconds} simulation seconds",
            "record.log",
        )
        if driver:
            title = driver.checkpoint(case)
            self.add("pass", "Saved with F5 selected", title, "checkpoint.txt")
            driver.finish()
            self.add("pass", "Returned to the test profile", title)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("fast", help="Accelerated rules and native unit tests")
    check = modes.add_parser("check", help="Full installed regression suite")
    check.add_argument("--captures", type=Path)
    review = modes.add_parser("review", help="Reopen an existing trace offline")
    review.add_argument("trace", type=Path)
    review.add_argument(
        "--case",
        choices=CASES,
        help="Reapply scenario checks to the saved observations",
    )
    margins = modes.add_parser("margins", help="Reprice a stable interval of recorded food sales")
    margins.add_argument("trace", type=Path)
    margins.add_argument("--seat", type=int, default=0, choices=range(4))
    margins.add_argument("--skip", type=int, default=300, help="Warmup seconds from first town")
    margins.add_argument("--seconds", type=int, default=300)
    margins.add_argument(
        "--delta", nargs=2, type=int, action="append", default=[],
        metavar=("GOOD_ID", "GOLD_PER_TON"),
    )
    shopping = modes.add_parser("shopping", help="Count food orders and home receipts for complete game minutes")
    shopping.add_argument("minutes", type=int)
    shopping.add_argument("--island", type=int, default=0)
    modes.add_parser("roads", help="Compare current entrances with any-edge road access in an open solo game")
    record = modes.add_parser("record", help="Read-only capture of an open solo game")
    record.add_argument("seconds", type=int)
    live = modes.add_parser(
        "live", help="Drive a fresh test on the the test PC plustest52 profile"
    )
    live.add_argument("case", choices=CASES)
    live.add_argument(
        "--seconds", type=int, help="Extend the case in simulation seconds"
    )
    live.add_argument(
        "--speed-key",
        choices=("F5", "F6", "F7", "F8"),
        default="F7",
        help="Game speed key after scripted construction",
    )
    clock = modes.add_parser(
        "clock", help="Launch an experimental solo session through Steam"
    )
    clock.add_argument(
        "factor",
        nargs="?",
        type=int,
        choices=FACTORS,
        help="Omit to restore an interrupted trial",
    )
    args = parser.parse_args()
    if args.mode == "shopping":
        sp.run(BUILD, check=True)
        return sp.call([BINARY, "shopping", str(args.island), str(args.minutes)])
    if args.mode == "roads":
        sp.run(BUILD, check=True)
        return sp.call([BINARY, "roads"])
    if args.mode == "margins":
        from margins import price_changes, report

        try:
            report(
                read_trace(args.trace), args.seat, args.skip, args.seconds,
                price_changes(args.delta),
            )
        except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
            parser.error(str(e))
        return 0
    if args.mode == "clock":
        try:
            launch(Path(os.environ["ANNO1503_DIR"]), args.factor)
        except (OSError, ValueError, RuntimeError, sp.SubprocessError) as e:
            parser.error(str(e))
        return 0
    if args.mode == "record" and not 1 <= args.seconds <= 86400:
        parser.error("Choose 1 to 86400 simulation seconds")
    if (
        args.mode == "live"
        and args.seconds is not None
        and not CASES[args.case] <= args.seconds <= 86400
    ):
        parser.error(f"Choose {CASES[args.case]} to 86400 simulation seconds")
    case = getattr(args, "case", None)
    run = Run(case or args.mode)
    try:
        if args.mode in ("fast", "check"):
            run.checks(args.mode == "check", getattr(args, "captures", None))
        elif run.command("Build recorder", BUILD):
            try:
                if args.mode == "review":
                    shutil.copyfile(args.trace, run.trace)
                else:
                    run.record(
                        args.seconds or CASES[case],
                        case,
                        getattr(args, "speed_key", "F7"),
                    )
            finally:
                if run.trace.exists() and run.trace.stat().st_size:
                    run.analyze(case)
    except (
        OSError,
        ValueError,
        RuntimeError,
        sp.SubprocessError,
        KeyError,
        TypeError,
        IndexError,
        KeyboardInterrupt,
    ) as e:
        run.add(
            "fail",
            "Run interrupted",
            str(e) or type(e).__name__,
            "record.log" if (run.out / "record.log").exists() else None,
        )
    return run.report()


if __name__ == "__main__":
    sys.exit(main())
