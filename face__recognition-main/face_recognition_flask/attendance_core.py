"""Pure, testable core: identity parsing, attendance CSV store, face matcher.

No cv2/flask/pandas here. Embeddings are plain float lists, so matching
logic is unit-testable offline with synthetic vectors (see benchmarks/).
"""
from __future__ import annotations

import csv
import math
import re
import threading
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _.-]{0,60}$")
ROLL_RE = re.compile(r"^[A-Za-z0-9-]{1,20}$")


class ValidationError(ValueError):
    pass


def parse_person_id(person_id: str) -> tuple[str, str]:
    """'Gaurav_12' -> ('Gaurav', '12'). Rejects traversal/malformed ids."""
    if not person_id or "_" not in person_id:
        raise ValidationError(f"invalid person id: {person_id!r}")
    name, roll = person_id.rsplit("_", 1)
    validate_name_roll(name, roll)
    return name, roll


def validate_name_roll(name, roll) -> tuple[str, str]:
    name, roll = (name or "").strip(), (roll or "").strip()
    if ".." in name or "/" in name or "\\" in name or not NAME_RE.match(name):
        raise ValidationError("invalid name")
    if not ROLL_RE.match(roll):
        raise ValidationError("invalid roll/id")
    return name, roll


def person_dir_name(name: str, roll: str) -> str:
    n, r = validate_name_roll(name, roll)
    return f"{n}_{r}"


@dataclass
class AttendanceRecord:
    name: str
    roll: str
    time: str


class AttendanceStore:
    """One CSV per day (Attendance-MM_DD_YY.csv), idempotent per roll."""

    def __init__(self, directory: str | Path, today: date | None = None):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self._day = today or date.today()
        self.path = self.dir / f"Attendance-{self._day.strftime('%m_%d_%y')}.csv"
        self._lock = threading.Lock()
        if not self.path.is_file():
            with self.path.open("w", newline="") as f:
                csv.writer(f).writerow(["Name", "Roll", "Time"])

    def records(self) -> list[AttendanceRecord]:
        with self._lock:
            if not self.path.is_file():
                return []
            with self.path.open(newline="") as f:
                return [AttendanceRecord(r["Name"], str(r["Roll"]), r["Time"]) for r in csv.DictReader(f) if r.get("Name")]

    def mark(self, person_id: str, when: datetime | None = None) -> bool:
        """Add attendance once per roll. Returns True if newly added."""
        name, roll = parse_person_id(person_id)
        stamp = (when or datetime.now()).strftime("%H:%M:%S")
        with self._lock:
            # read rolls inline (lock held; avoid re-acquiring via records())
            rolls = set()
            with self.path.open(newline="") as f:
                for r in csv.DictReader(f):
                    if r.get("Roll") is not None:
                        rolls.add(str(r["Roll"]))
            if roll in rolls:
                return False
            with self.path.open("a", newline="") as f:
                csv.writer(f).writerow([name, roll, stamp])
            return True


def _norm(vec) -> list[float]:
    n = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / n for x in vec]


def cosine(a, b) -> float:
    if len(a) != len(b):
        raise ValidationError("embedding dimension mismatch")
    na, nb = _norm(a), _norm(b)
    return sum(x * y for x, y in zip(na, nb, strict=True))


class FaceMatcher:
    """Nearest-centroid cosine matcher over enrollment embeddings."""

    def __init__(self, centroids: dict[str, list[float]] | None = None, threshold: float = 0.35):
        self.centroids = {k: _norm(v) for k, v in (centroids or {}).items()}
        self.threshold = threshold

    @classmethod
    def from_samples(cls, samples: dict[str, list[list[float]]], threshold: float = 0.35) -> FaceMatcher:
        centroids = {}
        for person, vecs in samples.items():
            if not vecs:
                continue
            dim = len(vecs[0])
            centroids[person] = [sum(v[i] for v in vecs) / len(vecs) for i in range(dim)]
        return cls(centroids, threshold)

    def identify(self, vec) -> tuple[str, float] | None:
        if not self.centroids:
            return None
        best_id, best = None, -1.0
        for pid, c in self.centroids.items():
            s = cosine(vec, c)
            if s > best:
                best_id, best = pid, s
        if best_id is None or best < self.threshold:
            return None
        return best_id, round(best, 4)
