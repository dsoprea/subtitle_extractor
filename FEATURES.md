# Features

`vob_subtitle_extractor` extracts one subtitle track from a DVD or Blu-ray rip (or disc image) to SubRip (`.srt`).

## Docker

- **`./script/build.sh [image_tag]`** — export `requirements.docker.txt`, then `docker build` (default tag `vob_subtitle_extractor:latest`). Bundles `ffmpeg`, `lsdvd`, MKVToolNix, Tesseract, `subtile-ocr`, `pgsocr`, and the package.
- **`./script/run.sh titles DISC_ROOT`** — build the image on demand if needed, then run `titles` with the disc bind-mounted read-only at the same absolute path.
- **`./script/run.sh list DISC_ROOT [--title-number N]`** — build the image on demand if needed, then run `list` with the disc bind-mounted read-only at the same absolute path. Rebuild with `./script/build.sh` after code changes.
- **`./script/run.sh extract DISC_ROOT OUTPUT_DIRECTORY_PATH LANGUAGE TRACK_INDEX`** — build on demand if needed, then run `extract` with disc (ro) and output directory (rw) bind-mounted at the same absolute paths. Extract flags pass through after `TRACK_INDEX`.

## CLI

- **`vob_subtitle_extractor titles DISC_ROOT`** — list DVD titles (`title_number`, length, subpicture count, `largest` flag for the longest title) via `lsdvd`; use the number with `list` / `extract`.
- **`vob_subtitle_extractor list DISC_ROOT [--title-number N]`** — enumerate subtitle tracks for one DVD title or Blu-ray playlist; prints a table with subtitle-only `track_index` (0-based), language, `kind` (`text` or `bitmap`), `largest` (`yes` once per language for the preferred track — DVD Large over Normal/Undefined, else default flag, else lowest `track_index`), codec, name, forced, and default flags. For DVD folder rips, the selected title number is written to stderr before the table.
- **`vob_subtitle_extractor extract DISC_ROOT OUTPUT_DIRECTORY_PATH LANGUAGE TRACK_INDEX [--title-number N]`** — extract one track to `{OUTPUT_DIRECTORY_PATH}/{LANGUAGE}_{TRACK_INDEX}.srt`. `LANGUAGE` and `TRACK_INDEX` are required; `TRACK_INDEX` matches `list` for the same `--title-number`, not the global mkvmerge stream id.

## Supported input

- DVD rip directory containing `VIDEO_TS/`
- Blu-ray rip directory containing `BDMV/`
- Disc image file (`.iso` or `.udf`)

Not accepted: pre-muxed `.mkv` as primary input.

## Extraction pipeline

1. Discover subtitle tracks:
   - **DVD folder** (`VIDEO_TS/`) — `lsdvd -x` on the selected DVD title (default: lowest `VTS_*_1.VOB` title number; use `titles` to pick another)
   - **DVD ISO** — `mkvmerge --identify` with optional `--title`
   - **Blu-ray folder / ISO** — `mkvmerge --identify` with optional `--playlist`
2. Subtitle-only temp MKV for the selected track:
   - **DVD folder** — per-VOB `ffmpeg` subtitle extract by DVD stream id, OCR each segment, then merge SRT cues with title playback offsets (avoids corrupt VobSub MKV merges across VOB boundaries)
   - **Blu-ray / ISO** — `mkvmerge` subtitle-only mux
3. `mkvextract` to materialize the payload
4. Convert to SRT:
   - Text UTF-8 / SubRip — copy
   - ASS — in-tree ASS→SRT (simple dialogue)
   - VobSub — `subtile-ocr` + Tesseract
   - PGS — `pgsocr` (PaddleOCR)

Language on `extract` must match the selected track (case-insensitive); mismatch fails with a clear error.

## External dependencies

- `lsdvd` and `ffmpeg` (DVD folder rips)
- MKVToolNix (`mkvmerge`, `mkvextract`)
- `subtile-ocr` and Tesseract (DVD bitmap)
- `pgsocr` (Blu-ray PGS; install separately)

## Extract options

- `--keep-intermediate`
- `--ifo-filepath`
- `--tesseract-lang`
- `--title-number`
