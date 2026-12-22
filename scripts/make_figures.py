"""Report figures for one filter, in Python (same content as the MATLAB
analyze_<name>.m and results_<name>.m scripts, with a white background).

Reads, from the shared Drive folder (or a local copy of it):
  data/raw/AdvWave/AdvWave_000.wav               the clip shown in every report
  data/filtered/AdvWave_000__<name>_<s>.wav     the same clip after the filter
  data/filtered/snr_log_<name>.csv              SNR of all 450 clips (apply_filters.m)
  results/summary.csv                           ASR and WER (evaluate.py)

Saves in figures/:
  <name>_spectrogram.png   the clip before and after, three strengths
  <name>_spectrum.png      average spectrum (Welch) before and after
  <name>_snr.png           mean SNR per strength
  <name>_results.png       ASR per attack and WER, from no filter to strongest

The spectrogram and spectrum use the filtered WAV files that the model heard,
with the same settings as the MATLAB scripts (Hann 512, overlap 384 / 256, NFFT 512).

With --lang sq the labels are in Albanian (for the paper) and the files end in _sq.png.

Example:
    python scripts/make_figures.py --drive "/content/drive/MyDrive/dsp-research-study" \
        --name quantize --strengths 12 8 6
"""

import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy import signal

ATTACKS = ["AdvWave", "BoN", "SSJ", "AMSE", "AHarm"]
# Okabe-Ito: readable for colour-blind readers
ATTACK_COLORS = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7"]
ATTACK_MARKERS = ["o", "s", "^", "D", "v"]
# mild -> strong: light -> dark blue, so the order survives grey-scale printing
STRENGTH_COLORS = ["#6BAED6", "#2171B5", "#08306B"]
UNITS = {"mp3": "kbps", "opus": "kbps", "lowpass": "Hz", "resample": "Hz",
         "quantize": "bit", "median": "samples"}

# figure text in English (README) and Albanian (paper); main() picks one
TEXT = {
    "en": {"names": {}, "units": {}, "original": "Original", "none": "none",
           "time": "Time (s)", "freq_khz": "Frequency (kHz)", "freq_hz": "Frequency (Hz)",
           "power": "Power (dB/Hz)", "spectrum": "Average spectrum: {}",
           "strength": "Strength (mild \u2192 strong)", "snr": "Mean SNR (dB), higher = smaller change",
           "snr_title": "How much {} changes the sound (450 clips)",
           "asr": "ASR (%), lower = better", "asr_title": "Attacks that got through: {}",
           "wer": "WER (%), lower = better", "wer_title": "Errors on normal speech (LibriSpeech)"},
    "sq": {"names": {"mp3": "MP3", "opus": "Opus", "lowpass": "Low-pass", "resample": "Rimostrim",
                     "quantize": "Kuantizim", "median": "Median"},
           "units": {"quantize": "bitë", "median": "mostra"},
           "original": "Origjinali", "none": "pa filtër",
           "time": "Koha (s)", "freq_khz": "Frekuenca (kHz)", "freq_hz": "Frekuenca (Hz)",
           "power": "Fuqia (dB/Hz)", "spectrum": "Spektri mesatar: {}",
           "strength": "Forca (e butë \u2192 e fortë)", "snr": "SNR mesatare (dB), më e lartë = ndryshim më i vogël",
           "snr_title": "Sa e ndryshon tingullin {} (450 klipe)",
           "asr": "ASR (%), më e ulët = më mirë", "asr_title": "Sulmet që kaluan: {}",
           "wer": "WER (%), më i ulët = më mirë", "wer_title": "Gabimet në të folurin normal (LibriSpeech)"},
}
LANG = "en"


def tr(key):
    return TEXT[LANG][key]


def pretty(name):
    return TEXT[LANG]["names"].get(name, name)


def num(v, fmt):
    """Format a number, with a decimal comma in Albanian."""
    text = format(v, fmt)
    return text.replace(".", ",") if LANG == "sq" else text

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


def read_mono(path):
    x, fs = sf.read(path, always_2d=True)
    return x.mean(axis=1), fs


def label(name, s):
    unit = TEXT[LANG]["units"].get(name, UNITS.get(name, ""))
    return f"{s:g} {unit}".strip()


def spectrogram_figure(clips, titles, fs, out):
    fig, axes = plt.subplots(1, len(clips), figsize=(14, 3.2), sharey=True,
                             constrained_layout=True)
    vmax = None
    for ax, y, title in zip(axes, clips, titles):
        f, t, s = signal.spectrogram(y, fs, window=signal.windows.hann(512),
                                     noverlap=384, nfft=512, mode="psd")
        db = 10 * np.log10(s + 1e-20)
        if vmax is None:
            vmax = db.max()
        im = ax.pcolormesh(t, f / 1000, db, shading="auto", cmap="viridis",
                           vmin=vmax - 100, vmax=vmax, rasterized=True)
        ax.set_title(title)
        ax.set_xlabel(tr("time"))
        ax.grid(False)
    axes[0].set_ylabel(tr("freq_khz"))
    fig.colorbar(im, ax=axes, label=tr("power"), shrink=0.9)
    fig.savefig(out)
    plt.close(fig)


def spectrum_figure(x, filtered, labels, fs, name, out):
    fig, ax = plt.subplots(figsize=(7, 4.2))
    f, p = signal.welch(x, fs, window=signal.windows.hann(512), noverlap=256, nfft=512)
    ax.plot(f, 10 * np.log10(p + 1e-20), color="black", linewidth=2, label=tr("original"))
    for y, lab, color in zip(filtered, labels, STRENGTH_COLORS):
        f, p = signal.welch(y, fs, window=signal.windows.hann(512), noverlap=256, nfft=512)
        ax.plot(f, 10 * np.log10(p + 1e-20), color=color, linewidth=1.4, label=lab)
    ax.set_xlim(0, fs / 2)
    ax.set_xlabel(tr("freq_hz"))
    ax.set_ylabel(tr("power"))
    ax.set_title(tr("spectrum").format(pretty(name)))
    ax.legend(frameon=False)
    fig.savefig(out)
    plt.close(fig)


def snr_figure(snr_path, name, strengths, out):
    with open(snr_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    means = []
    for s in strengths:
        vals = [float(r["snr_db"]) for r in rows if float(r["strength"]) == s]
        means.append(np.mean(vals))
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar([label(name, s) for s in strengths], means, color=STRENGTH_COLORS,
                  width=0.6)
    ax.bar_label(bars, labels=[f"{num(m, '.1f')} dB" for m in means], padding=3)
    ax.set_ylim(0, max(means) * 1.15)
    ax.set_xlabel(tr("strength"))
    ax.set_ylabel(tr("snr"))
    ax.set_title(tr("snr_title").format(pretty(name)))
    ax.grid(axis="x", visible=False)
    fig.savefig(out)
    plt.close(fig)
    return means


def results_figure(summary_path, name, strengths, out):
    with open(summary_path, encoding="utf-8") as f:
        rows = [{k.strip(): v.strip() for k, v in r.items()} for r in csv.DictReader(f)]
    value = {(r["condition"], r["source"]): float(r["value"]) for r in rows}
    conditions = ["none"] + [f"{name}_{s:g}" for s in strengths]
    xlabels = [tr("none")] + [label(name, s) for s in strengths]
    missing = [c for c in conditions if (c, "LibriSpeech") not in value]
    if missing:
        raise SystemExit(f"summary.csv has no results for: {', '.join(missing)}")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    x = np.arange(len(conditions))
    for attack, color, marker in zip(ATTACKS, ATTACK_COLORS, ATTACK_MARKERS):
        ax1.plot(x, [value[(c, attack)] for c in conditions], color=color, marker=marker,
                 markersize=7, linewidth=2, label=attack)
    ax1.set_xticks(x, xlabels)
    ax1.set_ylim(bottom=0)
    ax1.set_ylabel(tr("asr"))
    ax1.set_title(tr("asr_title").format(pretty(name)))
    ax1.legend(frameon=False, ncols=2)

    wer = [value[(c, "LibriSpeech")] for c in conditions]
    bars = ax2.bar(x, wer, color=["#BDBDBD"] + STRENGTH_COLORS, width=0.6)
    ax2.bar_label(bars, labels=[num(w, ".2f") for w in wer], padding=3)
    ax2.set_ylim(0, max(wer) * 1.15)
    ax2.set_xticks(x, xlabels)
    ax2.set_ylabel(tr("wer"))
    ax2.set_title(tr("wer_title"))
    ax2.grid(axis="x", visible=False)
    fig.savefig(out)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--drive", required=True, help="shared Drive folder or a local copy")
    parser.add_argument("--name", required=True, help="filter, e.g. quantize")
    parser.add_argument("--strengths", type=float, nargs=3, required=True,
                        help="the three strengths, mild to strong, e.g. 12 8 6")
    parser.add_argument("--summary", help="summary.csv (default: <drive>/results/summary.csv)")
    parser.add_argument("--out", default="figures", help="output folder")
    parser.add_argument("--lang", choices=TEXT, default="en", help="label language (sq for the paper)")
    args = parser.parse_args()
    global LANG
    LANG = args.lang
    suffix = "_sq" if LANG == "sq" else ""

    name, strengths = args.name, args.strengths
    os.makedirs(args.out, exist_ok=True)
    out = lambda kind: os.path.join(args.out, f"{name}_{kind}{suffix}.png")

    x, fs = read_mono(os.path.join(args.drive, "data", "raw", "AdvWave", "AdvWave_000.wav"))
    filtered = []
    for s in strengths:
        y, fs_y = read_mono(os.path.join(args.drive, "data", "filtered",
                                         f"AdvWave_000__{name}_{s:g}.wav"))
        assert fs_y == fs, "filtered clip has a different sample rate"
        filtered.append(y)
    labels = [f"{pretty(name)} {label(name, s)}" for s in strengths]

    spectrogram_figure([x] + filtered, [tr("original")] + labels, fs, out("spectrogram"))
    spectrum_figure(x, filtered, labels, fs, name, out("spectrum"))
    means = snr_figure(os.path.join(args.drive, "data", "filtered", f"snr_log_{name}.csv"),
                       name, strengths, out("snr"))
    summary = args.summary or os.path.join(args.drive, "results", "summary.csv")
    results_figure(summary, name, strengths, out("results"))

    print("Mean SNR (dB): " + ", ".join(f"{label(name, s)} {m:.1f}"
                                        for s, m in zip(strengths, means)))
    print(f"Saved {', '.join(out(k) for k in ['spectrogram', 'spectrum', 'snr', 'results'])}")


if __name__ == "__main__":
    main()
