# Seabird Detector

A PySide6 desktop interface for the [SPL-FORTH-ICS Seabirds detector](https://github.com/SPL-FORTH-ICS/Seabirds-detection). It analyzes Scopoli’s and Yelkouan shearwater calls using the original YAMNet predictor and trained weights.

![Seabird Detector setup](resources/desktop.png)

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from this directory. The locked environment uses Python 3.11 and TensorFlow 2.15.

```sh
uv sync --locked
uv run --locked seabird
```

The original launch command `uv run --locked python main.py` also works. The editable install uses the model and resources from this checkout. Keep those directories alongside `src/`. With Python 3.11 and pip, use `python -m pip install -e .` from the repository root.

## Project structure

```text
main.py                       Desktop launcher
src/seabird/
    app.py                    Qt startup and multiprocessing setup
    ui/
        window.py             Setup and review screens
        results_model.py      Qt table model
        preview.py            Playback, waveform and spectrogram
        theme.py              Styling and shared widgets
        worker.py             Qt background worker
    analysis/
        settings.py           Paths and run settings
        files.py              Recording discovery and output names
        pipeline.py           Per-recording detection and batch execution
        results.py            Filtering and duration summaries
        exports.py            Reports and TXT/Excel exports
    detector/                 Original YAMNet processing and model code
model/                        Trained weights
resources/                    Icons and screenshots
legacy/                       PyQt5 application and its separate requirements
tests/                        Analysis and desktop tests
```

The analysis modules can run without a Qt application. TensorFlow loads inside the detection workers. The optional argument to `uv run seabird /path/to/checkout` points to a trusted original checkout with `src/lib.py` and `model/model2run.hdf5`.

## Analyze recordings

1. Drop a folder or browse for WAV files. The app accepts either case for the extension. Use mono or stereo recordings at least 0.96 seconds long. Optionally include subfolders or skip file names containing timestamps like `00h15m32s`.
2. Select an output folder. Choose whether to save individual WAV clips and Praat TextGrid annotations.
3. Expand **Advanced settings** to adjust the probability threshold (initially 0.75) or parallel processing. Each process loads TensorFlow and the model. Start with **Off** for lower memory use. Preferences and dark mode persist across launches.
4. Choose **Start analysis**. Progress counts completed recordings. Wait for processing to finish before closing the app.

## Review and export

Each run creates a separate `Seabird_YYYYMMDD_HHMMSS_ffffff` folder containing a text report and any requested clips and annotations. Generated run folders are skipped during recursive input scans. The adapter passes the original model and parameters directly to the predictor, bypassing its Windows-specific CSV wrapper.

Select a row to see a waveform and spectrogram and play up to 30 seconds from the source WAV. The plots average stereo channels. Keep the original recordings in place for review.

Search by recording name, sort columns or filter by species. Both species selected shows all classes. **Total duration per recording** sums intervals by species and recording across both species, including overlapping time. **Export TXT** and **Export Excel** save the current filtered data or duration summary. TXT is tab-separated. Export the table before starting a new analysis.

## Tests

Run `uv run --locked python -m unittest discover -s tests` for the analysis tests and the offscreen UI test using synthetic audio and example result rows. It checks filtering, audio preview, duration summaries, exports and empty results independently of model accuracy.

## Training data

The original classifier uses pretrained YAMNet weights and annotated recordings from Malta and Croatia. The table shows hours of stereo audio used for training.

| Origin | Scopoli| Yelkouan | Noise |
|----------|----------|----------|---------|
| Malta    | 1.79    | 1.76    | 8.12    |
| Croatia    | 0.84   | 0.75    | 3.50    |
| External    | 0.00    | 0.00    | 4.97    |
| **Total**  | **2.63** | **2.51** | **16.60**  |
