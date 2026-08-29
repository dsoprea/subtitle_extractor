# vob_subtitle_extractor

Extract subtitle tracks from ripped DVD `VIDEO_TS` folders, Blu-ray `BDMV` folders, or disc images (`.iso` / `.udf`) to SubRip (`.srt`).

Pre-muxed `.mkv` files are **not** accepted as input.

## Docker (recommended)

`run.sh` builds the image on demand the first time it is needed (plain `docker build`, not buildx):

```bash
cd vob_subtitle_extractor
./script/run.sh list /path/to/rip-or-disc.iso
./script/run.sh extract /path/to/rip-or-disc.iso /tmp/subs en 0
```

To rebuild manually:

```bash
./script/build.sh
```

Override the image tag:

```bash
./script/build.sh my-registry/vob_subtitle_extractor:dev
./script/run.sh --image my-registry/vob_subtitle_extractor:dev list /path/to/disc
```

Extract flags (`--keep-intermediate`, `--ifo-filepath`, `--tesseract-lang`) pass through after `TRACK_INDEX`.

On first PGS OCR, PaddleOCR may download language models inside the container.

## Local install

```bash
cd vob_subtitle_extractor
pip install -e ".[dev]"
```

Python **3.11+** (see `.python-version`).

### External tools (local only)

| Tool | Used for |
|------|----------|
| [MKVToolNix](https://mkvtoolnix.download/) (`mkvmerge`, `mkvextract`) | Disc identification, subtitle-only temp MKV, track demux |
| [subtile-ocr](https://github.com/tpikonen/subtile-ocr) + [Tesseract](https://github.com/tesseract-ocr/tesseract) | DVD VobSub bitmap subtitles |
| [pgsocr](https://github.com/mohamedelgaar/pgsocr) | Blu-ray PGS bitmap subtitles |

Install `pgsocr` separately when not using Docker. For DVD VobSub OCR, install Tesseract and the matching `tessdata` language pack. Use `--tesseract-lang` when the Tesseract code differs from the track language (for example `eng` vs `en`).

## Usage

List subtitle tracks (0-based `track_index` among subtitle streams only):

```bash
vob_subtitle_extractor list /path/to/rip-or-disc.iso
```

Extract one track to `{OUTPUT_DIRECTORY_PATH}/{LANGUAGE}_{TRACK_INDEX}.srt`:

```bash
vob_subtitle_extractor extract /path/to/rip-or-disc.iso /tmp/subs en 0
```

Optional flags on `extract`:

- `--keep-intermediate` — retain temp MKV and mkvextract payloads
- `--ifo-filepath` — DVD IFO for VobSub palette (default: auto-discover under `VIDEO_TS/`)
- `--tesseract-lang` — Tesseract language code for `subtile-ocr`

## Input examples

DVD folder (contains `VIDEO_TS/`):

```bash
./script/run.sh list /media/dvd/MyMovie
```

Blu-ray folder (contains `BDMV/`):

```bash
./script/run.sh list /media/bluray/MyMovie
```

Disc image:

```bash
./script/run.sh list /media/MyMovie.iso
```

Blu-ray ISO images are tried with `bluray:` when a plain ISO identify fails.

## Tests

```bash
pytest
```

## Manual smoke (optional)

With a real rip and tools installed (Docker or local):

```bash
./script/run.sh list /path/to/VIDEO_TS_parent
./script/run.sh extract /path/to/VIDEO_TS_parent /tmp/out en 0
```
