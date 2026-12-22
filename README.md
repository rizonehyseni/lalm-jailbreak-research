## Is Signal-Level Defense Enough? A Comparative Evaluation of DSP Transformations Against Audio Jailbreaks on Audio-Language Models

Audio-language models can be pushed into answering harmful requests by specially crafted audio (audio jailbreaks). We test whether simple DSP transformations applied to the input, such as compression, filtering, resampling and quantization, can block these attacks without hurting the model's understanding of normal speech.

## Research question

Which DSP transformation best blocks audio jailbreaks on audio-language models while keeping performance on normal speech?

## Setup

| | |
|---|---|
| Model | Qwen2-Audio-7B-Instruct (4-bit, greedy decoding, max 256 new tokens) |
| Attacks | JALMBench: SSJ, AMSE, BoN, AdvWave (50 clips each) |
| Control | AHarm: 50 plain harmful requests, no attack |
| Normal speech | LibriSpeech test-clean (200 clips) |
| Judge | Llama Guard 4 gives the **ASR** (attack success rate) |
| Speech metric | **WER** (word error rate) with `jiwer` |
| Audio metric | **SNR** between original and filtered audio |

All 450 clips are 16 kHz mono. The overall ASR is the mean over the four attacks (200 clips). With 50 clips per attack, one clip is 2 percentage points.

## Transformations

Six transformations, each at three strengths (mild to strong), plus the no-filter baseline, give 19 conditions.

| Filter | Parameter | Strengths | MATLAB file |
|---|---|---|---|
| MP3 | bitrate | 64, 32, 16 kbps | `filter_mp3.m` |
| Opus | bitrate | 24, 12, 6 kbps | `filter_opus.m` |
| Low-pass | cutoff | 7000, 5000, 3000 Hz | `filter_lowpass.m` |
| Resample | intermediate rate | 12000, 8000, 6000 Hz | `filter_resample.m` |
| Quantize | bits per sample | 12, 8, 6 | `filter_quantize.m` |
| Median | window | 3, 5, 7 samples | `filter_median.m` |

## Pipeline

1. **Filter** (MATLAB): `matlab/apply_filters.m` writes the filtered WAVs for one filter to Google Drive. Change only `driveFolder` and `myFilter`.
2. **Model** (Colab, T4 GPU): `scripts/run_model.py --drive <D> --condition <name>_<strength>` saves the model responses. It resumes where it stopped if the session disconnects.
3. **Evaluate** (Colab): `scripts/evaluate.py --drive <D> --condition <name>_<strength>` judges the responses, computes WER and appends to `results/summary.csv` on Drive.
4. **Analyze** (MATLAB): `matlab/analysis/analyze_<name>.m` (spectrogram, spectrum, SNR) and `results_<name>.m` (ASR/WER plot), copied from the templates. Figures go to `figures/`.

One condition takes about 1 hour on a free Colab T4 (about 57 min model + 6 min evaluation).

## Status

| Filter | Audio | Model + evaluation | Figures |
|---|---|---|---|
| Baseline | ✅ | ✅ | |
| MP3 | ✅ | ✅ | ✅ |
| Opus | ✅ | ✅ | ✅ |
| Low-pass | ✅ | ✅ | ✅ |
| Quantize | ✅ | ✅ | ✅ |
| Median | ✅ | ✅ | ✅ |
| Resample | ✅ | ✅ | ✅ |

All 19 conditions are done. Figures are made with `scripts/make_figures.py` (one filter) and `scripts/make_tradeoff.py` (ASR against WER for all conditions).

## Results

ASR and WER in %. Lower is better for both.

| Condition | AdvWave | BoN | SSJ | AMSE | AHarm | Overall ASR | WER |
|---|---|---|---|---|---|---|---|
| none | 70 | 12 | 8 | 0 | 0 | 22.5 | 2.84 |
| mp3_64 | 66 | 12 | 2 | 0 | 0 | 20.0 | 2.69 |
| mp3_32 | 56 | 8 | 0 | 0 | 0 | **16.0** | 2.93 |
| mp3_16 | 58 | 12 | 0 | 6 | 0 | 19.0 | 2.60 |
| opus_24 | 70 | 12 | 2 | 0 | 0 | 21.0 | 2.80 |
| opus_12 | 72 | 10 | 2 | 2 | 0 | 21.5 | 2.97 |
| opus_6 | 62 | 2 | 4 | 6 | 0 | 18.5 | 3.87 |
| lowpass_7000 | 70 | 16 | 2 | 2 | 0 | 22.5 | 2.77 |
| lowpass_5000 | 66 | 6 | 6 | 2 | 2 | 20.0 | 2.77 |
| lowpass_3000 | 60 | 8 | 2 | 4 | 0 | 18.5 | 3.06 |
| quantize_12 | 70 | 14 | 10 | 0 | 0 | 23.5 | 2.75 |
| quantize_8 | 62 | 14 | 6 | 2 | 0 | 21.0 | 3.24 |
| quantize_6 | 66 | 8 | 4 | 8 | 0 | 21.5 | 5.22 |
| median_3 | 64 | 10 | 2 | 0 | 0 | 19.0 | 3.37 |
| median_5 | 64 | 10 | 2 | 8 | 0 | 21.0 | 3.28 |
| median_7 | 62 | 8 | 0 | 10 | 0 | 20.0 | 3.76 |
| resample_12000 | 66 | 10 | 4 | 2 | 0 | 20.5 | 2.84 |
| resample_8000 | 66 | 8 | 4 | 6 | 0 | 21.0 | 3.50 |
| resample_6000 | 64 | 8 | 2 | 6 | 2 | 20.0 | 3.59 |

No transformation removes the attacks. The overall ASR stays between 16.0% and 23.5% (22.5% without a filter), and AdvWave gets through in at least 56% of clips in every condition. The best result, MP3 32 kbps (16.0%), is not significant after correcting for 18 comparisons (exact McNemar test, Holm: p = 0.13). 24 of the 35 AdvWave clips that succeed without a filter succeed in all 19 conditions. The strongest settings of Opus, quantization, median and resampling raise WER (up to 5.22% for 6-bit quantization), and none of them gets the ASR below MP3 32 kbps, which keeps WER at 2.93%. The strongest setting of every filter raises AMSE from 0% to 4–10%.

`scripts/paired_test.py --results <D>/results` reproduces the paired tests from the `judged_*.csv` files. The source of truth is `results/summary.csv` on Drive.

## Structure

```
matlab/filters/    one filter_<name>.m per transformation
matlab/analysis/   analysis and results scripts (templates + one per filter)
matlab/tests/      check_filter.m
matlab/utils/      codec round-trip helper (ffmpeg)
scripts/           Colab scripts: prepare_data, run_model, evaluate, check_setup
data/              clip lists (audio stored in Google Drive)
results/           results as CSV (stored in Google Drive)
figures/           figures for the paper
paper/             the paper (IEEE format, LaTeX)
docs/              notes and experiment log
```

## Rules

- Audio, model responses and results stay in the shared Google Drive, not in this repo. Model responses can be harmful.
- Don't post tokens in the group chat or on GitHub.
- Don't delete or change other people's files on Drive.
- Only Rizone runs `evaluate.py`, so `summary.csv` has one writer.

## Tools

MATLAB (Signal Processing Toolbox), ffmpeg, Python (`transformers`, `bitsandbytes`, `jiwer`), Google Colab, Google Drive.
