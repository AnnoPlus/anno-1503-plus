"""One set of whole-ton bills shared by the patcher, handbook and native hooks."""
import re
from pathlib import Path


def bills():
    result = {}
    for line in Path(__file__).with_suffix(".def").read_text().splitlines():
        if line.startswith("//") or not line:
            continue
        if not re.fullmatch(r"BUILD\(\d{3,4}(?:, \d{1,2}){6}\)", line):
            raise ValueError(f"Invalid construction recipe {line}")
        ident, *costs = map(int, re.findall(r"\d+", line))
        if ident in result:
            raise ValueError(f"Duplicate construction recipe {ident}")
        result[ident] = tuple(costs)
    return result


BILLS = bills()
MATERIALS = (42, 70, 73, 92, 94, 95)


def hulls():
    lines = Path(__file__).with_name("hulls.def").read_text().splitlines()
    result = []
    for line in lines:
        if line.startswith("//"):
            continue
        match = re.fullmatch(r"HULL\((\d+), (\d+), (\d+)\)", line)
        if not match or int(match[1]) != 122 + len(result):
            raise ValueError(f"Unexpected ship order {line}")
        result.append((int(match[2]), int(match[3])))
    if len(result) != 6:
        raise ValueError("Incomplete shipyard")
    return result


HULLS = hulls()
