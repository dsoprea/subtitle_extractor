# Features

`vob_subtitle_extractor` extracts one subtitle track from a DVD or Blu-ray rip (or disc image) to SubRip (`.srt`).

## Docker

- **`./script/build.sh [image_tag]`** — export `requirements.docker.txt`, then `docker build` (default tag `vob_subtitle_extractor:latest`). Bundles `ffmpeg`, `lsdvd`, MKVToolNix, Tesseract, `subtile-ocr`, `pgsocr`, and the package.
- **`./script/run.sh list DISC_ROOT`** — build the image on demand if needed, then run `list` with the disc bind-mounted read-only at the same absolute path.
- **`./script/run.sh extract DISC_ROOT OUTPUT_DIRECTORY_PATH LANGUAGE TRACK_INDEX`** — build on demand if needed, then run `extract` with disc (ro) and output directory (rw) bind-mounted at the same absolute paths. Extract flags pass through after `TRACK_INDEX`.

## CLI

- **`vob_subtitle_extractor list DISC_ROOT`** — enumerate subtitle tracks on a rip or ISO; prints a table with subtitle-only `track_index` (0-based), language, codec, name, forced, and default flags.
- **`vob_subtitle_extractor extract DISC_ROOT OUTPUT_DIRECTORY_PATH LANGUAGE TRACK_INDEX`** — extract one track to `{OUTPUT_DIRECTORY_PATH}/{LANGUAGE}_{TRACK_INDEX}.srt`. `LANGUAGE` and `TRACK_INDEX` are required; `TRACK_INDEX` matches `list`, not the global mkvmerge stream id.

## Supported input

- DVD rip directory containing `VIDEO_TS/`
- Blu-ray rip directory containing `BDMV/`
- Disc image file (`.iso` or `.udf`)

Not accepted: pre-muxed `.mkv` as primary input.

## Extraction pipeline

1. Discover subtitle tracks:
   - **DVD folder** (`VIDEO_TS/`) — `lsdvd -x` on the main title (subpicture streams are not visible on the first title VOB via mkvmerge alone)
   - **Blu-ray folder / ISO** — `mkvmerge --identify`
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
