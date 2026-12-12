"""Participant measurements from Tables 1 and 2 of the paper."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).resolve().parents[1] / "data" / "trial.csv"


class Reading(NamedTuple):
    condition: str
    participant: int
    initial: float
    final: float
    seconds: int


def load(path: Path = DATA) -> list[Reading]:
    with open(path, newline="", encoding="utf-8") as fh:
        return [
            Reading(
                r["condition"],
                int(r["participant"]),
                float(r["initial_c"]),
                float(r["final_c"]),
                int(r["peltier_seconds"]),
            )
            for r in csv.DictReader(fh)
        ]


HEAT = [r for r in load() if r.condition == "heat"]
REST = [r for r in load() if r.condition == "rest"]
