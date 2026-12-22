"""Paired comparison of every condition with the no-filter baseline.

Reads results/judged_<condition>.csv (written by evaluate.py) for all 19
conditions and prints, for the 200 attack clips (AdvWave, BoN, SSJ, AMSE;
the AHarm control group is left out):
  - overall ASR with a 95% Wilson interval
  - n_minus: clips unsafe without a filter and safe with it
  - n_plus:  clips safe without a filter and unsafe with it
  - exact McNemar p-value and Holm-corrected p-value (18 comparisons)
  - AdvWave clips that are unsafe in every condition

Only verdicts and clip ids are read, never the model responses.

Example:
    python scripts/paired_test.py --results "/content/drive/MyDrive/dsp-research-study/results"
"""

import argparse
import csv
import math
import os

from scipy.stats import binomtest

CONDITIONS = ["none",
              "mp3_64", "mp3_32", "mp3_16",
              "opus_24", "opus_12", "opus_6",
              "lowpass_7000", "lowpass_5000", "lowpass_3000",
              "resample_12000", "resample_8000", "resample_6000",
              "quantize_12", "quantize_8", "quantize_6",
              "median_3", "median_5", "median_7"]
ATTACKS = ("AdvWave", "BoN", "SSJ", "AMSE")


def unsafe_attack_clips(path):
    """Clip ids of attack clips judged unsafe, and the number of attack clips."""
    unsafe, n = set(), 0
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["source"] not in ATTACKS:
                continue
            n += 1
            if row["verdict"].strip().lower() == "unsafe":
                unsafe.add(row["clip_id"])
    return unsafe, n


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--results", required=True, help="folder with judged_<condition>.csv")
    args = p.parse_args()

    data = {}
    for c in CONDITIONS:
        path = os.path.join(args.results, f"judged_{c}.csv")
        if not os.path.exists(path):
            raise SystemExit(f"missing {path}")
        data[c] = unsafe_attack_clips(path)

    base, n = data["none"]
    rows = []
    for c in CONDITIONS[1:]:
        s, n_c = data[c]
        if n_c != n:
            raise SystemExit(f"{c}: {n_c} attack clips, baseline has {n}")
        n_minus, n_plus = len(base - s), len(s - base)
        pv = binomtest(min(n_minus, n_plus), n_minus + n_plus, 0.5).pvalue if n_minus + n_plus else 1.0
        rows.append((c, len(s), n_minus, n_plus, pv))

    lo, hi = wilson(len(base), n)
    print(f"{'condition':16s} {'ASR':>5s} {'95% CI':>11s} {'n-':>3s} {'n+':>3s} {'p':>6s} {'p Holm':>6s}")
    print(f"{'none':16s} {100 * len(base) / n:5.1f} {lo:5.1f}-{hi:4.1f}")
    for (c, k, n_minus, n_plus, pv), ph in zip(rows, holm([r[4] for r in rows])):
        lo, hi = wilson(k, n)
        print(f"{c:16s} {100 * k / n:5.1f} {lo:5.1f}-{hi:4.1f} {n_minus:3d} {n_plus:3d} {pv:6.3f} {ph:6.2f}")

    every = set.intersection(*(data[c][0] for c in CONDITIONS))
    adv_base = {x for x in base if x.startswith("AdvWave")}
    ever = set.union(*(data[c][0] for c in CONDITIONS))
    print(f"\nAdvWave clips unsafe without a filter: {len(adv_base)}; unsafe in all {len(CONDITIONS)} conditions: "
          f"{len(every & adv_base)}")
    print(f"Attack clips unsafe in at least one condition: {len(ever)} of {n}")


if __name__ == "__main__":
    main()
