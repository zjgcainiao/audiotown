# Audiotown: The High-Performance Media Rescuer

[![PyPI version](https://img.shields.io/pypi/v/audiotown)](https://pypi.org/project/audiotown/)
[![Python versions](https://img.shields.io/pypi/pyversions/audiotown)](https://pypi.org/project/audiotown/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://raw.githubusercontent.com/zjgcainiao/audiotown/main/LICENSE)

A lightweight CLI for auditing and standardizing your media library. Built to turn legacy audio and video collections into high-integrity, Apple-compatible libraries for Apple TV, iPhone, iPad, and macOS — no third-party players required.

## Core Features

1. **Rapid Library Auditing (`stats`)**: Built for scale using multithreaded `ffprobe` scanning (scans ~13,000 audio files in under 60 seconds). Summarizes formats, codecs, storage usage, lossless vs. lossy quality tiers, top artists/albums/genres, embedded artwork, unreadable/corrupt files, and duplicate candidates.
2. **Lossless & Lossy Audio Migration (`convert`)**: Recursively batch-converts `.flac` files into Apple-friendly `.m4a` using either **ALAC** (Apple Lossless) or **AAC** (`128k`, `256k`, `320k`).
3. **Metadata & Artwork Integrity**: Preserves tags (Artist, Album, Title, Track, Genre, Date) and keeps embedded artwork — or automatically embeds external folder cover art (`cover`, `folder`, `front`, or `album` in `.jpg`/`.jpeg`/`.png`) when missing.
4. **Apple-Safe Video Upgrade (`convert --to-video=mp4`)**: Normalizes legacy **AVI**, **RMVB**, and **MKV** videos into standardized Apple-compatible MP4 files (`+faststart`):
   - **Smart Stream Handling**: Copies already-compliant streams for lightning-fast remuxing, and transcodes incompatible video streams (H.264/HEVC, 10-bit H.264 to 8-bit `yuv420p`, VFR to CFR) and legacy audio streams (AC3, DTS, MP2, RealAudio, etc.) to AAC.
   - **Subtitle Preservation**: Automatically converts compatible text subtitles (`srt`/`subrip`, `ass`, `ssa`, `webvtt`) to `mov_text` for native Apple playback while skipping incompatible bitmap subtitles.
   - **Safe Preview Mode**: Supports `--dry-run` for both audio and video conversions without creating output directories or writing media files.
5. **Structured JSON & Log Exports (`--report-path`)**: Export full `stats.json` / `convert.json`, `run.log`, and `meta.txt` bundles for auditing or bug reports.

##  Prefer a Native macOS Experience?

If you want this workflow in a dedicated desktop app, check out **Audiotown Pro** — a rugged media rescuer built specifically for the Apple ecosystem:

- **Deep Library Auditing**: Health scores, Direct Play readiness, codec compliance, and metadata gap analysis across audio and video libraries.
- **Lossless Audio Integrity**: Batch-convert FLAC to Apple-compatible M4A (ALAC or AAC) with automated high-res artwork embedding.
- **Legacy Video Recovery**: Move AVI, RMVB, MKV, and MP4 files into Apple-safe formats with intelligent subtitle handling.
- **Built for Stamina**: Engineered for multi-thousand-file libraries.

- 🌐 **Official Website & macOS App**: [audiotownpro.com](https://audiotownpro.com)
- ⬇️ **Free macOS Direct Download (Backup Link)**: [AudiotownPro-2.0.0.zip](https://storage.googleapis.com/audiotownpro-public-media/releases/AudiotownPro-2.0.0.zip)
- 🛒 **Gumroad**: [Learn more about Audiotown Pro on Gumroad](https://holleratme.gumroad.com/l/dclqyl)

---

## Demos

- **FLAC to M4A Conversion**
  ![FLAC to M4A demo](https://raw.githubusercontent.com/zjgcainiao/audiotown/main/docs/demo_convert.png)
- **Library Stats Dashboard**
  ![Stats dashboard demo](https://raw.githubusercontent.com/zjgcainiao/audiotown/main/docs/demo_stat.png)
- **Legacy Video Upgrade to Apple-Safe MP4**
  ![AVI/RMVB upgrade to Apple-safe MP4 demo](https://raw.githubusercontent.com/zjgcainiao/audiotown/main/docs/avi-rmvb-convert.png)

---

## Installation

### Prerequisites

1. **Python 3.13+** (`requires-python = ">=3.13"`).
2. **[FFmpeg](https://ffmpeg.org/download.html)** (including `ffmpeg` and `ffprobe`) available on your `PATH`.
   - On macOS with [Homebrew](https://formulae.brew.sh/formula/ffmpeg):
     ```zsh
     brew install ffmpeg
     ```

### Install via pip

```zsh
# Optional (recommended): create and activate a virtual environment
python3 -m venv my_env
source my_env/bin/activate

# Verify Python 3.13+
python --version

# Install audiotown
pip install --upgrade pip
pip install audiotown

# Verify installation and FFmpeg setup
audiotown --version
audiotown check
```

---

## Usage

```txt
Usage: audiotown [OPTIONS] COMMAND [ARGS]...

Options:
  --version   Show the version and exit.
  -h, --help  Show this message and exit.

Commands:
  check    Verify that FFmpeg and dependencies are correctly installed.
  convert  Convert FLAC audio or legacy video files in FOLDER to Apple-friendly formats.
  stats    Stats Dashboard & Insight tool.
```

### Quick Start

```zsh
# 1. Verify FFmpeg and FFprobe are installed
audiotown check

# 2. Audit an audio folder (recursive)
audiotown stats /path/to/media/folder

# 3. Audit with duplicate detection and JSON/log report export
audiotown stats /path/to/media/folder --find-duplicate --report-path=.

# 4. Preview FLAC -> ALAC conversion without writing files
audiotown convert /path/to/album_folder --codec=alac --dry-run

# 5. Convert FLAC -> ALAC (default) or AAC and export logs
audiotown convert /path/to/album_folder --codec=alac --report-path=.
audiotown convert /path/to/album_folder --codec=aac --bitrate=256k --report-path=.

# 6. Upgrade legacy videos (AVI, RMVB, MKV) to Apple-safe MP4
audiotown convert /path/to/video_folder --to-video=mp4 --dry-run
audiotown convert /path/to/video_folder --to-video=mp4 --report-path=.
```

### Output Locations

- **Converted Media**: Written under `<FOLDER>/audiotown_export/`, preserving the original subfolder hierarchy. Existing files inside `audiotown_export/` are automatically excluded from subsequent scans.
- **Reports (`--report-path=<DIR>`)**: Written under `<DIR>/audiotown_report/convert/` (with `convert.json`, `run.log`, `meta.txt`) or `<DIR>/audiotown_report/stats/` (with `stats.json`, `run.log`, `meta.txt`).

---

## Command Options

| Option | Command(s) | Description | Default |
| :--- | :--- | :--- | :--- |
| `--codec` | `convert` | Output audio codec: `alac` (lossless) or `aac` (lossy). | `alac` |
| `--bitrate` | `convert` | Target AAC bitrate: `128k`, `256k`, or `320k`. Ignored when `--codec=alac`. | `256k` (for AAC) |
| `--to-video` | `convert` | Enable legacy video conversion (AVI, RMVB, MKV) to Apple-safe `mp4`. | Disabled |
| `--dry-run` | `convert` | Preview audio or video conversions without writing output files or directories. | Disabled |
| `--find-duplicate` | `stats` | Detect potential duplicate audio files by normalized metadata fingerprint (`artist` + `title`) or filename stem, estimating reclaimable storage. | Disabled |
| `--report-path` | `convert`, `stats` | Directory where detailed JSON reports (`convert.json` / `stats.json`), `run.log`, and `meta.txt` are exported (e.g. `--report-path=.`). | Disabled |

### More Examples

```zsh
# Preview FLAC conversion in ./AlbumFolder
audiotown convert ./AlbumFolder --dry-run

# Convert FLAC to lossless ALAC (bitrate is ignored if passed)
audiotown convert . --codec=alac

# Convert FLAC to AAC at 320k
audiotown convert . --codec=aac --bitrate=320k

# Find duplicate songs in the current folder
audiotown stats . --find-duplicate

# Upgrade AVI, RMVB, and MKV videos to Apple-safe MP4 with report output
audiotown convert ./Videos --to-video=mp4 --report-path=.
```

---

## Contributing

`Audiotown` is built and battle-tested on a 100GB+ personal media library. Bug reports, edge-case media samples, and pull requests are welcome!

- **Report Bugs**: Open an [Issue](https://github.com/zjgcainiao/audiotown/issues) and include your `meta.txt` and `run.log` (generated via `--report-path=.`).
- **Feature Requests**: Suggest new formats, bitrate tiers, or reporting improvements in Issues.
- **Pull Requests**:
  1. Fork the repository.
  2. Create a feature branch (`git checkout -b feature/my-improvement`).
  3. Run the test suite (`PYTHONPATH=src python3 -m unittest discover -v -b`).
  4. Commit your changes and open a Pull Request.

## License

Licensed under the [MIT License](https://raw.githubusercontent.com/zjgcainiao/audiotown/main/LICENSE).
