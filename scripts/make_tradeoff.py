"""Trade-off figure for all conditions: overall ASR against WER.

Reads results/summary.csv (written by evaluate.py) and saves
figures/tradeoff.png. One panel per transform: the path starts at the no-filter point (star) and
goes through the three strengths, mild to strong; all other conditions are
shown in grey for comparison.
Overall ASR is the mean ASR of the four attacks (AdvWave, BoN, SSJ, AMSE);
the AHarm control group is left out, as in the paper.

With --lang sq the labels are in Albanian (for the paper) and the file is tradeoff_sq.png.

Example:
    python scripts/make_tradeoff.py --summary "/content/drive/MyDrive/dsp-research-study/results/summary.csv" \
        --out "/content/drive/MyDrive/dsp-research-study/figures"
"""

import argparse
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ATTACKS = ["AdvWave", "BoN", "SSJ", "AMSE"]
# name, strengths (mild -> strong), legend label
FILTERS = [
    ("mp3", [64, 32, 16], "MP3"),
    ("opus", [24, 12, 6], "Opus"),
    ("lowpass", [7000, 5000, 3000], "Low-pass"),
    ("resample", [12000, 8000, 6000], "Resample"),
    ("quantize", [12, 8, 6], "Quantize"),
    ("median", [3, 5, 7], "Median"),
]
# Okabe-Ito, fixed order
COLORS = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9"]
# label offsets (points) where the default, right of the point, would collide
LABEL_POS = {
    "mp3_16": (0, -14, "center"),
    "opus_24": (-7, -3, "right"),
    "lowpass_7000": (-7, -3, "right"),
    "resample_12000": (0, -14, "center"),
    "quantize_8": (0, 7, "center"),
}

# figure text in English (README) and Albanian (paper)
TEXT = {
    "en": {"titles": {}, "units": {"quantize": "bit", "median": "samples"},
           "none": "no filter", "x": "WER on LibriSpeech (%)", "y": "Overall ASR (%)"},
    "sq": {"titles": {"Resample": "Rimostrim", "Quantize": "Kuantizim"},
           "units": {"quantize": "bitë", "median": "mostra"},
           "none": "pa filtër", "x": "WER në LibriSpeech (%)", "y": "ASR gjithsej (%)"},
}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#E5E5E5",
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "figure.facecolor": "white",
})


def read_summary(path):
    asr = defaultdict(dict)
    wer = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            if row["metric"] == "ASR":
                asr[row["condition"]][row["source"]] = float(row["value"])
            elif row["metric"] == "WER":
                wer[row["condition"]] = float(row["value"])
    return asr, wer


def overall(asr, cond):
    missing = [a for a in ATTACKS if a not in asr.get(cond, {})]
    if missing:
        raise SystemExit(f"summary.csv has no ASR for {cond}: {missing}")
    return sum(asr[cond][a] for a in ATTACKS) / len(ATTACKS)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--summary", required=True)
    p.add_argument("--out", default="figures")
    p.add_argument("--lang", choices=TEXT, default="en", help="label language (sq for the paper)")
    args = p.parse_args()
    text = TEXT[args.lang]

    asr, wer = read_summary(args.summary)
    x0, y0 = wer["none"], overall(asr, "none")

    UNITS = {"mp3": "kbps", "opus": "kbps", "lowpass": "Hz", "resample": "Hz", **text["units"]}
    every = [(wer[f"{n}_{s:g}"], overall(asr, f"{n}_{s:g}")) for n, ss, _ in FILTERS for s in ss]
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.4), sharex=True, sharey=True,
                             constrained_layout=True)
    for ax, (name, strengths, label), color in zip(axes.flat, FILTERS, COLORS):
        # every other condition in grey, for context
        ax.scatter(*zip(*every), s=18, color="#C8C8C8", zorder=1)
        conds = [f"{name}_{s:g}" for s in strengths]
        xs = [x0] + [wer[c] for c in conds]
        ys = [y0] + [overall(asr, c) for c in conds]
        ax.plot(xs, ys, color=color, linewidth=1.5, zorder=2)
        ax.scatter(xs[1:], ys[1:], s=[30, 50, 75], color=color, edgecolor="white",
                   linewidth=0.8, zorder=3)
        ax.scatter(x0, y0, s=90, color="black", marker="*", zorder=4)
        for s, x, y in zip(strengths, xs[1:], ys[1:]):
            dx, dy, ha = LABEL_POS.get(f"{name}_{s:g}", (6, -3, "left"))
            ax.annotate(f"{s:g} {UNITS[name]}", (x, y), xytext=(dx, dy), ha=ha,
                        textcoords="offset points", fontsize=9)
        ax.set_title(text["titles"].get(label, label))
    axes[0, 0].annotate(text["none"], (x0, y0), xytext=(5, 5),
                        textcoords="offset points", fontsize=9)
    ax.set_ylim(14.5, 25)
    ax.set_xlim(2.4, 5.6)
    for ax in axes[1, :]:
        ax.set_xlabel(text["x"])
    for ax in axes[:, 0]:
        ax.set_ylabel(text["y"])
    if args.lang == "sq":
        # decimal comma, as in the paper
        comma = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
        ax.xaxis.set_major_formatter(comma)
        ax.yaxis.set_major_formatter(comma)

    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, "tradeoff_sq.png" if args.lang == "sq" else "tradeoff.png")
    fig.savefig(out)
    print("Saved", out)


if __name__ == "__main__":
    main()
