# vob_subtitle_extractor

Extract subtitle tracks from ripped DVD `VIDEO_TS` folders, Blu-ray `BDMV` folders, or disc images (`.iso` / `.udf`) to SubRip (`.srt`).

Pre-muxed `.mkv` files are **not** accepted as input.

## Docker (recommended)

`run.sh` builds the image on demand the first time it is needed, and rebuilds when `src/vobsub/`, `pyproject.toml`, the Dockerfile, or `script/build.sh` change (plain `docker build`, not buildx; ignores local `*.egg-info` and regenerated `requirements.docker.txt`):

```bash
cd vob_subtitle_extractor
./script/run.sh titles /path/to/rip-or-disc.iso
./script/run.sh list_titles /path/to/rip-or-disc.iso
./script/run.sh list_subtitles /path/to/rip-or-disc.iso 1
./script/run.sh extract /path/to/rip-or-disc.iso 1 0 subs.srt
./script/run.sh tags /path/to/scrubbed.srt
./script/run.sh themes /path/to/scrubbed.srt
./script/run.sh keywords_llm /path/to/scrubbed.srt
```

To rebuild manually:

```bash
./script/build.sh
```

Extract flags (`--keep-intermediate`, `--ifo-filepath`, `--tesseract-lang`) pass through after `TRACK_INDEX`.

On first PGS OCR, PaddleOCR may download language models inside the container.

## Local install

```bash
cd vob_subtitle_extractor
pip install -e ".[dev]"
```

For theme tag and theme phrase extraction (`tags` and `themes` subcommands):

```bash
pip install -e ".[tags]"
```

For LLM keyword extraction (`keywords_llm` subcommand):

```bash
pip install -e ".[keywords_llm]"
export GEMINI_API_SECRET=your-gemini-api-key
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

List subtitle tracks (0-based `track_index` among subtitle streams only). Run `list_titles` or `titles` first to choose `TITLE_NUMBER`:

```bash
vob_subtitle_extractor list_titles /path/to/rip-or-disc.iso
vob_subtitle_extractor list_subtitles /path/to/rip-or-disc.iso 1
```

Extract one track to stdout (redirect to a file if needed):

```bash
vob_subtitle_extractor extract /path/to/rip-or-disc.iso 1 0 > subs.srt
```

Optional flags on `extract`:

- `--keep-intermediate` — retain temp work directory under the system temp path (path printed to stderr)
- `--ifo-filepath` — DVD IFO for VobSub palette (default: auto-discover under `VIDEO_TS/`)
- `--tesseract-lang` — Tesseract language code for `subtile-ocr`

Extract open theme tags from a scrubbed SubRip file:

```bash
vob_subtitle_extractor tags /path/to/scrubbed.srt
vob_subtitle_extractor tags /path/to/scrubbed.srt --json --top 20
vob_subtitle_extractor tags /path/to/scrubbed.srt --output-path /path/to/out
```

Optional flags on `tags`:

- `--top` — maximum tags to return (default 25)
- `--json` — JSON array of `tag` and `score` objects on stdout
- `--output-path` — write contiguous dialogue text to `OUTPUT_PATH/plain.txt`

Extract recurring 2-word theme phrases from a scrubbed SubRip file (built from `tags` seeds plus adjacent dialogue words):

```bash
vob_subtitle_extractor themes /path/to/scrubbed.srt
vob_subtitle_extractor themes /path/to/scrubbed.srt --json --top 15
vob_subtitle_extractor themes /path/to/scrubbed.srt --output-path /path/to/out
```

Optional flags on `themes`:

- `--top` — maximum theme phrases to return (default 15)
- `--json` — JSON array of `theme` and `score` objects on stdout
- `--output-path` — write contiguous dialogue text to `OUTPUT_PATH/plain.txt`

Both `tags` and `themes` require the **`tags`** optional extra locally (`pip install -e ".[tags]"`); included in the Docker image.

Extract tags, themes, and Common Sense Media-style content notes via Gemini from a scrubbed SubRip file (optional official MPAA via IMDb):

```bash
export GEMINI_API_SECRET=your-gemini-api-key
vob_subtitle_extractor keywords_llm /path/to/scrubbed.srt
vob_subtitle_extractor keywords_llm /path/to/scrubbed.srt --imdb-id tt2140479
```

Stdout is a JSON object with `tags` chosen exclusively from the attached `asset/tags.txt` vocabulary, `themes`, Common Sense Media-style `content_negative` and `content_positive` as lists of `{category, rating, description}` objects (only ratings medium / medium-high / high; CSM 1–5 mapped to low, low-medium, medium, medium-high, high), and the `prompt` string sent to Gemini. Pass **`--imdb-id IMDB_ID`** to add official `mpaa_rating` and `mpaa_explanation` from IMDb. Requires the **`keywords_llm`** optional extra locally (`pip install -e ".[keywords_llm]"`) and **`GEMINI_API_SECRET`**; included in the Docker image (`./script/run.sh keywords_llm` forwards the secret when set, and extra flags such as `--imdb-id`).

## Input examples

DVD folder (contains `VIDEO_TS/`):

```bash
./script/run.sh titles /media/dvd/MyMovie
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
./script/run.sh titles /path/to/VIDEO_TS_parent
./script/run.sh list_subtitles /path/to/VIDEO_TS_parent 1
./script/run.sh extract /path/to/VIDEO_TS_parent 1 0 subs.srt
```
