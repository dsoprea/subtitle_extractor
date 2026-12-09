# subtitle_extractor

Extract subtitle tracks from ripped DVD `VIDEO_TS` folders, Blu-ray `BDMV` folders, or disc images (`.iso` / `.udf`) to SubRip (`.srt`).

Pre-muxed `.mkv` files are **not** accepted as input.

## Docker (recommended)

`run.sh` builds the image on demand the first time it is needed, and rebuilds when `src/vobsub/`, `pyproject.toml`, the Dockerfile, or `script/build.sh` change (plain `docker build`, not buildx; ignores local `*.egg-info` and regenerated `requirements.docker.txt`):

```bash
cd subtitle_extractor
./script/run.sh list_titles /path/to/rip-or-disc.iso
./script/run.sh list_subtitles /path/to/rip-or-disc.iso 1
./script/run.sh extract /path/to/rip-or-disc.iso 1 0 subs.srt
```

To rebuild manually:

```bash
./script/build.sh
```

Extract flags (`--keep-intermediate`, `--ifo-filepath`, `--tesseract-lang`) pass through after `TRACK_NUMBER`.

PGS OCR uses the same Tesseract install as VobSub (`tesseract-ocr` / language packs in Docker). The image pins `Pillow<13` because `pgsocr` 0.1.5 breaks on Pillow 13+.

## Local install

```bash
cd subtitle_extractor
pip install -e ".[dev]"
```

Python **3.11+** (see `.python-version`).

For profanity detection, tags, themes, and Common Sense Media-style content notes from a scrubbed SubRip file, use the sibling **[movie_keywords](../movie_keywords)** project (`movie_keywords profanity` / `movie_keywords keywords` with optional `GEMINI_API_SECRET` for keywords).

### External tools (local only)

| Tool | Used for |
|------|----------|
| [MKVToolNix](https://mkvtoolnix.download/) (`mkvmerge`, `mkvextract`) | Disc identification, subtitle-only temp MKV, track demux |
| [subtile-ocr](https://github.com/tpikonen/subtile-ocr) + [Tesseract](https://github.com/tesseract-ocr/tesseract) | DVD VobSub bitmap subtitles |
| [pgsocr](https://github.com/mohamedelgaar/pgsocr) | Blu-ray PGS bitmap subtitles |

Install `pgsocr` separately when not using Docker. For DVD VobSub OCR, install Tesseract and the matching `tessdata` language pack. Use `--tesseract-lang` when the Tesseract code differs from the track language (for example `eng` vs `en`).

## Usage

List subtitle tracks (0-based `track_number` among subtitle streams only). Run `list_titles` first to choose `TITLE_NUMBER`:

```bash
subtitle_extractor list_titles /path/to/rip-or-disc.iso
subtitle_extractor list_subtitles /path/to/rip-or-disc.iso 1
```

Extract one track to stdout (redirect to a file if needed):

```bash
subtitle_extractor extract /path/to/rip-or-disc.iso 1 0 > subs.srt
```

`TITLE_NUMBER` and `TRACK_NUMBER` may be the literal `NULL` to pick from tables on stderr. Use `./script/run.sh extract` from an interactive terminal: when either positional is `NULL`, `run.sh` runs Docker with stdin attached (`-i`, not `-t`) so menus stay on stderr; SubRip is written inside the container to a bind-mounted `OUTPUT_SRT_FILEPATH` (host shell stdout redirect would hide interactive output).

Optional flags on `extract`:

- `--keep-intermediate` — retain temp work directory under the system temp path (path printed to stderr)
- `--ifo-filepath` — DVD IFO for VobSub palette (default: auto-discover under `VIDEO_TS/`)
- `--tesseract-lang` — Tesseract language code for `subtile-ocr`

## Input examples

DVD folder (contains `VIDEO_TS/`):

```bash
./script/run.sh list_titles /media/dvd/MyMovie
./script/run.sh list_subtitles /media/dvd/MyMovie 1
```

Blu-ray folder (contains `BDMV/`):

```bash
./script/run.sh list_subtitles /media/bluray/MyMovie 1
```

Disc image:

```bash
./script/run.sh list_subtitles /media/MyMovie.iso 1
```

Blu-ray ISO images are tried with `bluray:` when a plain ISO identify fails.

## Tests

```bash
pytest
```

## Manual smoke (optional)

With a real rip and tools installed (Docker or local):

```bash
./script/run.sh list_titles /path/to/VIDEO_TS_parent
./script/run.sh list_subtitles /path/to/VIDEO_TS_parent 1
./script/run.sh extract /path/to/VIDEO_TS_parent 1 0 subs.srt
```
