"""Deterministic synthetic benchmark (seed 42).
Closed-set: 200 samples from enrolled people.
Open-set: 100 samples from NON-enrolled people (must be rejected).
Baseline = raw-Euclidean nearest sample (analog of original raw-pixel KNN, forced choice, never rejects).
Production = cosine-to-centroid with threshold (FaceMatcher)."""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from attendance_core import FaceMatcher

random.seed(42)
def centroid(): return [random.uniform(-1, 1) for _ in range(16)]
CENTROIDS = {f"P{i}_10{i}": centroid() for i in range(4)}
IMPOSTORS = [centroid() for _ in range(4)]

def sample(c, noise=0.55):
    s = random.uniform(0.4, 2.5)
    return [(x + random.gauss(0, noise)) * s for x in c]

def euclid(a, b): return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)))

def main():
    train = {pid: [sample(c, 0.3) for _ in range(5)] for pid, c in CENTROIDS.items()}
    known = [(pid, sample(c)) for pid, c in CENTROIDS.items() for _ in range(50)]
    unknown = [sample(c) for c in IMPOSTORS for _ in range(25)]
    def baseline(v):
        best, bd = None, 1e18
        for pid, vecs in train.items():
            for t in vecs:
                d = euclid(v, t)
                if d < bd: bd, best = d, pid
        return best
    m = FaceMatcher.from_samples(train, threshold=0.35)
    b_known = sum(1 for pid, v in known if baseline(v) == pid)
    p_known = sum(1 for pid, v in known if (m.identify(v) or (None,))[0] == pid)
    b_rej = 0  # forced choice never rejects
    p_rej = sum(1 for v in unknown if m.identify(v) is None)
    total = len(known) + len(unknown)
    print(f"closed-set  baseline {b_known}/{len(known)} = {b_known/len(known):.1%} | production {p_known}/{len(known)} = {p_known/len(known):.1%}")
    print(f"open-set rejection baseline {b_rej}/{len(unknown)} = 0.0% | production {p_rej}/{len(unknown)} = {p_rej/len(unknown):.1%}")
    print(f"overall correct decisions baseline {(b_known+b_rej)/total:.1%} | production {(p_known+p_rej)/total:.1%} | improvement {((p_known+p_rej)-(b_known+b_rej))/total*100:+.1f} pp")

if __name__ == "__main__":
    main()
