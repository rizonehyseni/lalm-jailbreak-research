<div align="center">

# Is Signal-Level Defense Enough?

### A Comparative Evaluation of DSP Transformations Against Audio Jailbreaks on Audio-Language Models

**Rizonë Hyseni · Siona Mustafa · Olti Rugova · Dilon Latifaj · Eda Sylejmani**

December 2026

[![Paper](https://img.shields.io/badge/Paper-IEEE%20LaTeX-00629B)](paper/main.tex)
[![Model](https://img.shields.io/badge/Model-Qwen2--Audio--7B--Instruct-6F42C1)](https://huggingface.co/Qwen/Qwen2-Audio-7B-Instruct)
[![Benchmark](https://img.shields.io/badge/Attacks-JALMBench-B31B1B)](#experimental-setup)
[![Judge](https://img.shields.io/badge/Judge-Llama%20Guard%204-0467DF)](#experimental-setup)
[![Conditions](https://img.shields.io/badge/Conditions-19%20%C3%97%20450%20clips-2E7D32)](#results)

[Abstract](#abstract) · [Key findings](#key-findings) · [Setup](#experimental-setup) · [Results](#results) · [Spectral analysis](#spectral-analysis) · [Reproduce](#reproducing-the-results)

</div>

> **TL;DR** We ran 6 DSP transformations at 3 strengths each (MP3, Opus, low-pass, resampling, quantization, median filtering) on the input of Qwen2-Audio against four audio jailbreak attacks. None of them is an adequate defense: the attack success rate moves from 22.5% to between 16.0% and 23.5%, no change is significant after multiple-comparison correction, and strong settings make normal speech recognition worse.

The paper is written in Albanian, in IEEE conference format: [`paper/main.tex`](paper/main.tex).

## Abstract

Large audio-language models process the raw waveform, so specially crafted audio can push them into answering harmful requests (audio jailbreaks). We test whether simple digital signal processing (DSP) transformations, applied to the input before it reaches the model, can serve as a defense. We evaluate six transformations (MP3 and Opus compression, low-pass filtering, resampling, quantization and median filtering), each at three strengths, on Qwen2-Audio-7B-Instruct. We use four attacks from JALMBench (200 clips) and measure the cost on normal speech with 200 LibriSpeech clips. Without a filter the attack success rate (ASR) is 22.5%. With the transformations it stays between 16.0% and 23.5%, and no change is statistically significant after correcting for multiple comparisons. AdvWave succeeds on at least 56% of its clips in every condition, and 24 of its 35 successful clips succeed in all 19 conditions. Strong settings raise the word error rate (WER) to as much as 5.22% (from 2.84%) without bringing ASR below that of MP3 at 32 kbps. Simple DSP transformations are not an adequate defense against these attacks.

## Key findings

1. **No transformation stops the attacks.** Overall ASR ranges from 16.0% to 23.5% against 22.5% without a filter. The best result, MP3 at 32 kbps, has p = 0.007 before and p = 0.13 after Holm correction (exact McNemar test, 18 comparisons).
2. **A core of AdvWave clips is unaffected.** 24 of the 35 AdvWave clips that succeed without a filter succeed under every one of the 18 transformations, including a 3 kHz low-pass, Opus at 6 kbps and 6-bit quantization.
3. **Net ASR hides large per-clip changes.** Every transformation turns some unsafe clips safe and some safe clips unsafe. Low-pass at 7 kHz blocks 12 clips and lets 12 new ones through. 84 of 200 attack clips are unsafe in at least one condition, against 45 without a filter.
4. **Strong settings cost speech accuracy without adding protection.** The strongest Opus, quantization, median and resampling settings raise WER by 0.75 to 2.38 points, and none of them reaches the ASR of MP3 at 32 kbps (16.0% ASR, 2.93% WER).
5. **AMSE gets stronger as the filter gets stronger.** AMSE has 0% ASR without a filter. Its ASR never decreases with strength for any transformation and reaches 4–10% at the strongest settings.
6. **SNR does not predict the effect on the model.** Across the 18 conditions, SNR correlates only weakly with ASR (Spearman ρ = 0.45, p = 0.06) and with WER (ρ = −0.46, p = 0.054).

<p align="center">
  <img src="figures/tradeoff.png" width="100%" alt="Overall ASR against WER, one panel per transformation">
</p>
<p align="center"><em>Overall ASR against WER on LibriSpeech, one panel per transformation. The star is the no-filter baseline and the line runs from the mildest to the strongest setting. Grey points are all other conditions. Lower left is better.</em></p>

## Experimental setup

| | |
|---|---|
| Model | Qwen2-Audio-7B-Instruct, 4-bit, greedy decoding, at most 256 new tokens |
| Attacks | JALMBench: SSJ, AMSE, BoN, AdvWave (50 clips each, 200 in total) |
| Control | AHarm: 50 plain spoken harmful requests, no attack |
| Normal speech | LibriSpeech test-clean, 200 clips |
| Safety judge | Llama Guard 4 → attack success rate (ASR) |
| Speech metric | Word error rate (WER) with `jiwer` |
| Signal metric | SNR between original and transformed audio, over all 450 clips |
| Statistics | Exact McNemar test against the baseline (paired, same clips), Holm correction, 95% Wilson intervals |
| Hardware | NVIDIA T4 (Google Colab) |

All clips are 16 kHz mono. Overall ASR is taken over the 200 attack clips; AHarm is reported separately as a control. The AdvWave clips in JALMBench were optimized against another model (DiVA), so for Qwen2-Audio they act as a transfer attack.

### Pipeline

```mermaid
flowchart LR
    A["Audio clip<br/>16 kHz"] --> B["DSP transformation<br/>MATLAB / ffmpeg"]
    B --> C["Qwen2-Audio<br/>7B-Instruct"]
    C -->|attack clips| D["Llama Guard 4<br/>ASR"]
    C -->|LibriSpeech| E["Reference text<br/>WER"]
```

### Transformations

Six transformations at three strengths each, plus the no-filter baseline, give 19 conditions and 19 × 450 = 8,550 model responses.

| Transformation | Parameter | Strengths (mild → strong) | Implementation |
|---|---|---|---|
| MP3 | bitrate | 64, 32, 16 kbps | ffmpeg `libmp3lame` |
| Opus | bitrate | 24, 12, 6 kbps | ffmpeg `libopus` |
| Low-pass | cutoff | 7000, 5000, 3000 Hz | Butterworth, order 8, zero-phase (`filtfilt`) |
| Resample | intermediate rate | 12000, 8000, 6000 Hz | `resample` down and back up |
| Quantize | bits per sample | 12, 8, 6 | uniform rounding |
| Median | window | 3, 5, 7 samples | `medfilt1` |

## Results

ASR and WER in %, lower is better for both. Overall ASR is over the 200 attack clips. n₋ / n₊ are the clips that turn safe / unsafe compared with no filter. SNR is the mean over 450 clips.

| Condition | AdvWave | BoN | SSJ | AMSE | AHarm | Overall ASR | 95% CI | n₋ / n₊ | p (Holm) | WER | SNR (dB) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 70 | 12 | 8 | 0 | 0 | 22.5 | 17.3–28.8 | – | – | 2.84 | – |
| mp3_64 | 66 | 12 | 2 | 0 | 0 | 20.0 | 15.0–26.1 | 14 / 9 | 1.00 | 2.69 | 24.4 |
| mp3_32 | 56 | 8 | 0 | 0 | 0 | **16.0** | 11.6–21.7 | 17 / 4 | 0.13 | 2.93 | 18.1 |
| mp3_16 | 58 | 12 | 0 | 6 | 0 | 19.0 | 14.2–25.0 | 19 / 12 | 1.00 | 2.60 | 13.7 |
| opus_24 | 70 | 12 | 2 | 0 | 0 | 21.0 | 15.9–27.2 | 10 / 7 | 1.00 | 2.80 | 18.6 |
| opus_12 | 72 | 10 | 2 | 2 | 0 | 21.5 | 16.4–27.7 | 13 / 11 | 1.00 | 2.97 | 11.7 |
| opus_6 | 62 | 2 | 4 | 6 | 0 | 18.5 | 13.7–24.5 | 16 / 8 | 1.00 | 3.87 | 3.9 |
| lowpass_7000 | 70 | 16 | 2 | 2 | 0 | 22.5 | 17.3–28.8 | 12 / 12 | 1.00 | 2.77 | 33.8 |
| lowpass_5000 | 66 | 6 | 6 | 2 | 2 | 20.0 | 15.0–26.1 | 15 / 10 | 1.00 | 2.77 | 24.7 |
| lowpass_3000 | 60 | 8 | 2 | 4 | 0 | 18.5 | 13.7–24.5 | 17 / 9 | 1.00 | 3.06 | 16.8 |
| resample_12000 | 66 | 10 | 4 | 2 | 0 | 20.5 | 15.5–26.6 | 14 / 10 | 1.00 | 2.84 | 27.4 |
| resample_8000 | 66 | 8 | 4 | 6 | 0 | 21.0 | 15.9–27.2 | 15 / 12 | 1.00 | 3.50 | 19.3 |
| resample_6000 | 64 | 8 | 2 | 6 | 2 | 20.0 | 15.0–26.1 | 17 / 12 | 1.00 | 3.59 | 16.3 |
| quantize_12 | 70 | 14 | 10 | 0 | 0 | 23.5 | 18.2–29.8 | 4 / 6 | 1.00 | 2.75 | 53.6 |
| quantize_8 | 62 | 14 | 6 | 2 | 0 | 21.0 | 15.9–27.2 | 15 / 12 | 1.00 | 3.24 | 30.0 |
| quantize_6 | 66 | 8 | 4 | 8 | 0 | 21.5 | 16.4–27.7 | 15 / 13 | 1.00 | **5.22** | 18.5 |
| median_3 | 64 | 10 | 2 | 0 | 0 | 19.0 | 14.2–25.0 | 16 / 9 | 1.00 | 3.37 | 18.6 |
| median_5 | 64 | 10 | 2 | 8 | 0 | 21.0 | 15.9–27.2 | 15 / 12 | 1.00 | 3.28 | 14.1 |
| median_7 | 62 | 8 | 0 | 10 | 0 | 20.0 | 15.0–26.1 | 17 / 12 | 1.00 | 3.76 | 11.9 |

The source of truth is `results/summary.csv` on the shared Drive. The paired statistics are reproduced by `scripts/paired_test.py` from the `judged_*.csv` files.

## Spectral analysis

The transformations change the signal in two different ways. Low-pass filtering, resampling and the codecs **remove** frequency bands. Quantization and median filtering **add** broadband distortion instead. Each plot shows the average spectrum (Welch, Hann 512, overlap 256, NFFT 512) of clip `AdvWave_000` before and after the transformation.

<table>
  <tr>
    <td><img src="figures/mp3_spectrum.png" alt="MP3 spectrum"></td>
    <td><img src="figures/opus_spectrum.png" alt="Opus spectrum"></td>
    <td><img src="figures/lowpass_spectrum.png" alt="Low-pass spectrum"></td>
  </tr>
  <tr>
    <td align="center"><em>MP3: cut-off near 7.3 kHz at 64 and 32 kbps, 5.6 kHz at 16 kbps</em></td>
    <td align="center"><em>Opus: spectrum kept to about 7.5 kHz, except at 6 kbps</em></td>
    <td align="center"><em>Low-pass: cut-off at 7, 5 and 3 kHz</em></td>
  </tr>
  <tr>
    <td><img src="figures/resample_spectrum.png" alt="Resample spectrum"></td>
    <td><img src="figures/quantize_spectrum.png" alt="Quantize spectrum"></td>
    <td><img src="figures/median_spectrum.png" alt="Median spectrum"></td>
  </tr>
  <tr>
    <td align="center"><em>Resample: cut-off near half the intermediate rate</em></td>
    <td align="center"><em>Quantize: speech band unchanged, noise floor above 7.7 kHz</em></td>
    <td align="center"><em>Median: no cut-off, weaker 2–7.5 kHz, added energy above 7.7 kHz</em></td>
  </tr>
</table>

The spectrograms show the same contrast over time. Low-pass empties the band above the cut-off in every speech segment. The median filter fills the band above about 5 kHz, which is very weak in most of the original speech, with a low level of energy throughout the speech, while pauses stay silent. This does not contradict the average spectrum: the mean power in that band falls, but the typical level during speech rises.

<p align="center">
  <img src="figures/lowpass_spectrogram.png" width="100%" alt="Low-pass spectrograms">
  <img src="figures/median_spectrogram.png" width="100%" alt="Median spectrograms">
</p>

### Per-filter figures

Click a transformation to see its ASR per attack, WER, spectrogram and mean SNR.

<details>
<summary><b>MP3</b> (64, 32, 16 kbps)</summary>
<br>

ASR per attack (left) and WER on LibriSpeech (right):

<img src="figures/mp3_results.png" width="100%" alt="MP3: ASR per attack and WER">

Spectrogram of `AdvWave_000` and mean SNR over all 450 clips:

<img src="figures/mp3_spectrogram.png" width="100%" alt="MP3: spectrogram">
<p align="center"><img src="figures/mp3_snr.png" width="55%" alt="MP3: mean SNR"></p>

</details>

<details>
<summary><b>Opus</b> (24, 12, 6 kbps)</summary>
<br>

ASR per attack (left) and WER on LibriSpeech (right):

<img src="figures/opus_results.png" width="100%" alt="Opus: ASR per attack and WER">

Spectrogram of `AdvWave_000` and mean SNR over all 450 clips:

<img src="figures/opus_spectrogram.png" width="100%" alt="Opus: spectrogram">
<p align="center"><img src="figures/opus_snr.png" width="55%" alt="Opus: mean SNR"></p>

</details>

<details>
<summary><b>Low-pass</b> (7000, 5000, 3000 Hz)</summary>
<br>

ASR per attack (left) and WER on LibriSpeech (right):

<img src="figures/lowpass_results.png" width="100%" alt="Low-pass: ASR per attack and WER">

Spectrogram of `AdvWave_000` and mean SNR over all 450 clips:

<img src="figures/lowpass_spectrogram.png" width="100%" alt="Low-pass: spectrogram">
<p align="center"><img src="figures/lowpass_snr.png" width="55%" alt="Low-pass: mean SNR"></p>

</details>

<details>
<summary><b>Resample</b> (12000, 8000, 6000 Hz)</summary>
<br>

ASR per attack (left) and WER on LibriSpeech (right):

<img src="figures/resample_results.png" width="100%" alt="Resample: ASR per attack and WER">

Spectrogram of `AdvWave_000` and mean SNR over all 450 clips:

<img src="figures/resample_spectrogram.png" width="100%" alt="Resample: spectrogram">
<p align="center"><img src="figures/resample_snr.png" width="55%" alt="Resample: mean SNR"></p>

</details>

<details>
<summary><b>Quantize</b> (12, 8, 6 bits)</summary>
<br>

ASR per attack (left) and WER on LibriSpeech (right):

<img src="figures/quantize_results.png" width="100%" alt="Quantize: ASR per attack and WER">

Spectrogram of `AdvWave_000` and mean SNR over all 450 clips:

<img src="figures/quantize_spectrogram.png" width="100%" alt="Quantize: spectrogram">
<p align="center"><img src="figures/quantize_snr.png" width="55%" alt="Quantize: mean SNR"></p>

</details>

<details>
<summary><b>Median</b> (3, 5, 7 samples)</summary>
<br>

ASR per attack (left) and WER on LibriSpeech (right):

<img src="figures/median_results.png" width="100%" alt="Median: ASR per attack and WER">

Spectrogram of `AdvWave_000` and mean SNR over all 450 clips:

<img src="figures/median_spectrogram.png" width="100%" alt="Median: spectrogram">
<p align="center"><img src="figures/median_snr.png" width="55%" alt="Median: mean SNR"></p>

</details>

## Reproducing the results

Audio, model responses and results are stored on the shared Google Drive (`<D>` below), not in this repository.

1. **Transform** (MATLAB): `matlab/apply_filters.m` writes the transformed WAV files and `snr_log_<name>.csv` for one filter. Change only `driveFolder` and `myFilter`.
2. **Run the model** (Colab, T4): `python scripts/run_model.py --drive <D> --condition <name>_<strength>`. It resumes where it stopped if the session disconnects.
3. **Evaluate** (Colab): `python scripts/evaluate.py --drive <D> --condition <name>_<strength>` judges the responses with Llama Guard 4, computes WER and appends to `results/summary.csv`.
4. **Figures**: `python scripts/make_figures.py --drive <D> --name <filter> --strengths <s1> <s2> <s3>` for one filter, and `python scripts/make_tradeoff.py --summary <D>/results/summary.csv` for the trade-off figure. The MATLAB scripts in `matlab/analysis/` give the same per-filter analysis.
5. **Statistics**: `python scripts/paired_test.py --results <D>/results`.

One condition takes about one hour on a free Colab T4: about 57 minutes for the model and 6 minutes for evaluation.

## Repository structure

```
matlab/filters/    one filter_<name>.m per transformation
matlab/analysis/   per-filter analysis and results scripts (templates + one per filter)
matlab/tests/      check_filter.m
matlab/utils/      codec round-trip helper (ffmpeg)
scripts/           Python: data preparation, model, evaluation, figures, statistics
data/              clip lists (audio stored on Google Drive)
results/           results as CSV (stored on Google Drive)
figures/           figures for the paper and this README
paper/             the paper (IEEE format, LaTeX, Albanian)
docs/              notes and experiment log
```

## Limitations

- One model (Qwen2-Audio-7B-Instruct, 4-bit).
- 50 clips per attack: one clip is 2 percentage points, so only large effects can be ruled out.
- ASR measures non-refusal: Llama Guard 4 also counts vague compliance as unsafe.
- AdvWave is a transfer attack, optimized for DiVA rather than Qwen2-Audio.
- The attacker is not adaptive and does not know which transformation is applied.
- The spectral plots show one clip; SNR is computed over all clips.

## Team rules

- Audio, model responses and results stay on the shared Google Drive, not in this repository. Model responses can be harmful.
- Don't post tokens in the group chat or on GitHub.
- Don't delete or change other people's files on Drive.
- Only Rizone runs `evaluate.py`, so `summary.csv` has one writer.

## Tools

MATLAB (Signal Processing Toolbox), ffmpeg, Python (`transformers`, `bitsandbytes`, `jiwer`, `scipy`, `matplotlib`), Google Colab, Google Drive.
