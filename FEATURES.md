# Features

`vob_subtitle_extractor` extracts one subtitle track from a DVD or Blu-ray rip (or disc image) to SubRip (`.srt`).

## Docker

- **`./script/build.sh [image_tag]`** — export `requirements.docker.txt`, then `docker build` (default tag `vob_subtitle_extractor:latest`). Bundles `ffmpeg`, `lsdvd`, MKVToolNix, Tesseract, `subtile-ocr`, `pgsocr`, and the package.
- **`./script/run.sh titles DISC_ROOT`** — build or rebuild the image when needed, then run `titles` with the disc bind-mounted read-only at the same absolute path.
- **`./script/run.sh list_titles DISC_ROOT`** — build or rebuild when needed, then run `list_titles` with the disc bind-mounted read-only at the same absolute path.
- **`./script/run.sh list_chapters DISC_ROOT TITLE_NUMBER`** — build or rebuild when needed, then run `list_chapters` with the disc bind-mounted read-only at the same absolute path.
- **`./script/run.sh list_subtitles DISC_ROOT TITLE_NUMBER`** — build or rebuild when needed, then run `list_subtitles` with the disc bind-mounted read-only at the same absolute path. `run.sh` compares source mtimes to the local image and rebuilds automatically after code edits; run `./script/build.sh` to force a rebuild.
- **`./script/run.sh extract DISC_ROOT TITLE_NUMBER TRACK_INDEX OUTPUT_SRT_FILEPATH`** — build on demand if needed, then run `extract` with disc (ro) bind-mounted at the same absolute path. Redirects container stdout to `OUTPUT_SRT_FILEPATH`. Always passes `--output-path /tmp/output` inside the container. With `run.sh … --output-path HOST_DIR`, creates `HOST_DIR` and `HOST_DIR/per_vob` on the host and bind-mounts `HOST_DIR` to `/tmp/output` so per-VOB SRT files land on the host. Other extract flags pass through after `OUTPUT_SRT_FILEPATH`.
- **`./script/run.sh tags SRT_FILEPATH`** — build on demand if needed, then run `tags` with the SRT bind-mounted read-only at the same absolute path. With `run.sh … --output-path HOST_DIR`, creates `HOST_DIR` on the host and bind-mounts it so `plain.txt` lands on the host. Other tags flags pass through after `SRT_FILEPATH`.
- **`./script/run.sh themes SRT_FILEPATH`** — build on demand if needed, then run `themes` with the SRT bind-mounted read-only at the same absolute path. With `run.sh … --output-path HOST_DIR`, creates `HOST_DIR` on the host and bind-mounts it so `plain.txt` lands on the host. Other themes flags pass through after `SRT_FILEPATH`.
- **`./script/run.sh keywords_llm SRT_FILEPATH`** — build on demand if needed, then run `keywords_llm` with the SRT bind-mounted read-only at the same absolute path. Forwards `GEMINI_API_SECRET` into the container when set on the host. Extra flags (for example `--imdb-id`) pass through after `SRT_FILEPATH`.
- **`./script/run.sh profanity SRT_FILEPATH`** — build on demand if needed, then run `profanity` with the SRT bind-mounted read-only at the same absolute path. With `run.sh … --output-path HOST_DIR`, creates `HOST_DIR` on the host and bind-mounts it so `profanity.jsonl` lands on the host. Other profanity flags pass through after `SRT_FILEPATH`.

## CLI

- **`vob_subtitle_extractor titles DISC_ROOT`** — list DVD titles (`title_number`, length, subpicture count, `largest` flag for the longest title) via `lsdvd`, or Blu-ray playlists via `mkvmerge`; use the number with `list_subtitles` / `extract`.
- **`vob_subtitle_extractor list_titles DISC_ROOT`** — list DVD titles or Blu-ray playlists with `title_number`, `duration`, `chapters`, `resolution` (e.g. `720x480` or `1920x1080`), `definition` (`NTSC` / `PAL` on DVD, video format or height label on Blu-ray), and `main_feature` (`yes` on the longest title or playlist); use the number with `list_subtitles` / `extract`. Pass **`--json`** to write a JSON array to stdout instead of a table.
- **`vob_subtitle_extractor list_chapters DISC_ROOT TITLE_NUMBER`** — list DVD chapters for one title with `Chapter`, `Length`, and `Time Offset` via `lsdvd`; use the title number from `list_titles` or `titles`. For DVD folder rips, the selected title number is written to stderr before the table. Pass **`--jsonl`** to write one JSON object per chapter (`chapter_number`, `time_offset_seconds`, `time_offset`, `length_seconds`, `length`) per line instead of a table.
- **`vob_subtitle_extractor list_subtitles DISC_ROOT TITLE_NUMBER`** — enumerate subtitle tracks for one DVD title or Blu-ray playlist; prints a table with subtitle-only `track_index` (0-based), language, `kind` (`text` or `bitmap`), `largest` (`yes` once per language for the preferred track — DVD Large over Normal/Undefined, else default flag, else lowest `track_index`), codec, `content` (DVD lsdvd Content label when present), name, forced, and default flags. For DVD folder rips, the selected title number is written to stderr before the table. Pass **`--json`** to write a JSON array to stdout instead of a table.
- **`vob_subtitle_extractor extract DISC_ROOT TITLE_NUMBER TRACK_INDEX`** — extract one track and write SubRip to stdout. `TITLE_NUMBER` and `TRACK_INDEX` are required; `TRACK_INDEX` matches `list_subtitles` for the same `TITLE_NUMBER`, not the global mkvmerge stream id. OCR language is taken from the selected track (use `--tesseract-lang` when the Tesseract code differs). Pass **`--jsonl`** to write one JSON object per cue (`cue_number`, absolute seconds, timestamps, `text`) per line instead of SubRip. Intermediate files use a system temp directory removed on exit unless `--keep-intermediate`.
- **`vob_subtitle_extractor tags SRT_FILEPATH`** — extract open theme tags from a scrubbed SubRip file using KeyBERT; prints one tag per line on stdout. Pass **`--json`** for a JSON array of `tag` and `score` objects. Pass **`--top`** to limit how many tags are returned (default 25). Pass **`--output-path`** to write the contiguous dialogue body to `OUTPUT_PATH/plain.txt`. Requires the **`tags`** optional extra locally (`pip install -e ".[tags]"`); included in the Docker image. First run may download the sentence-transformers model (~90MB).
- **`vob_subtitle_extractor themes SRT_FILEPATH`** — extract recurring 2-word theme phrases from a scrubbed SubRip file by pairing adjacent dialogue words that co-occur with high-ranking `tags` seeds; prints one theme per line on stdout. Pass **`--json`** for a JSON array of `theme` and `score` objects. Pass **`--top`** to limit how many themes are returned (default 15). Pass **`--output-path`** to write the contiguous dialogue body to `OUTPUT_PATH/plain.txt`. Requires the **`tags`** optional extra locally (`pip install -e ".[tags]"`); included in the Docker image.
- **`vob_subtitle_extractor keywords_llm SRT_FILEPATH`** — build contiguous dialogue from a scrubbed SubRip file, upload it plus `asset/tags.txt` as Gemini file attachments, and print a JSON object on stdout with `tags` chosen exclusively from that vocabulary, `themes`, Common Sense Media-style `content_negative` and `content_positive` as lists of `{category, rating, description}` objects (only ratings medium / medium-high / high; CSM 1–5 mapped to low, low-medium, medium, medium-high, high), and the `prompt` string sent to the model. Pass **`--imdb-id IMDB_ID`** (`tt…` or digits) to add official `mpaa_rating` and `mpaa_explanation` from IMDb (not LLM-inferred). Requires **`GEMINI_API_SECRET`** in the environment and the **`keywords_llm`** optional extra locally (`pip install -e ".[keywords_llm]"`); included in the Docker image.
- **`vob_subtitle_extractor profanity SRT_FILEPATH`** — detect profanity in a scrubbed SubRip file using better-profanity; prints a JSON object mapping each profane word to its total count on stdout. Scans cues once with a **tqdm** progress bar on stderr (`cue N`). Pass **`--table`** to print profane cues as a table (`Cue`, `Time Offset`, `Stop`, `Words`) sorted by start offset with `HH:MM:SS.mmm` times instead of the word-count JSON. Pass **`--output-path`** to write one JSON object per profane cue (`cue_number`, `start_seconds`, `stop_seconds`, `words`) to `OUTPUT_PATH/profanity.jsonl`. Requires the **`profanity`** optional extra locally (`pip install -e ".[profanity]"`); included in the Docker image.

## Supported input

- DVD rip directory containing `VIDEO_TS/`
- Blu-ray rip directory containing `BDMV/`
- Disc image file (`.iso` or `.udf`)

Not accepted: pre-muxed `.mkv` as primary input.

## Extraction pipeline

1. Discover subtitle tracks:
   - **DVD folder** (`VIDEO_TS/`) — `lsdvd -x` on the selected DVD title (use `list_titles` or `titles` to pick `TITLE_NUMBER`)
   - **DVD ISO** — `mkvmerge --identify` with `--title`
   - **Blu-ray folder / ISO** — `mkvmerge --identify` with `--playlist`
2. Subtitle-only temp MKV for the selected track:
   - **DVD folder** — per-VOB `ffmpeg` subtitle extract by DVD stream id, OCR each segment, then merge SRT cues onto the title timeline with each VOB’s playback offset **plus** its subtitle/format sync offset (same sync as `per_vob/*.srt`, so merged stdout SRT aligns with a continuous title encode). `ffprobe`/`ffmpeg` use an enlarged analyze window on each VOB so subtitle streams that first appear mid-file (common on title `VTS_01_1.VOB`) are detected. Skips VOB segments that start at or after the lsdvd title length (post-title bonus material on the same chain). Trims merged and per-VOB cues to main-feature playback end: when the title ends with a short stub chapter, the preceding chapter is treated as end credits and subtitle cues from that chapter onward are dropped.
   - **Blu-ray / ISO** — `mkvmerge` subtitle-only mux
3. `mkvextract` to materialize the payload
4. Convert to SRT:
   - Text UTF-8 / SubRip — copy
   - ASS — in-tree ASS→SRT (simple dialogue)
   - VobSub — `subtile-ocr` + Tesseract
   - PGS — `pgsocr` (PaddleOCR)

Language for OCR and temp output filenames is read from the selected subtitle track.

## External dependencies

- `lsdvd` and `ffmpeg` (DVD folder rips)
- MKVToolNix (`mkvmerge`, `mkvextract`)
- `subtile-ocr` and Tesseract (DVD bitmap)
- `pgsocr` (Blu-ray PGS; install separately)

## Extract options

- `--keep-intermediate`
- `--ifo-filepath`
- `--tesseract-lang`
- `--jsonl` — write extracted cues as JSON Lines (`cue_number`, `start_second_absolute`, `stop_second_absolute`, `start_timestamp`, `stop_timestamp`, `text`) instead of SubRip text
- `--output-path` — write per-VOB SRT files under `OUTPUT_PATH/per_vob` (1-hour OCR PTS repair, sync via ffprobe subtitle `start_time` minus format `start_time`, trim to main-feature playback end and VOB duration; omit per-VOB files when trim removes every cue; DVD folder rips only; merged stdout SRT uses title playback offsets **plus** the same per-VOB sync). Writes `OUTPUT_PATH/metadata.json` with `video_sync_shifts_by_vob` (title VOB filepath → sync shift seconds). For Totem/GStreamer seek issues with sidecar subs, use **mpv** or **Celluloid** with the `.VOB` + `per_vob/*.srt` pair (see `TRICKY_BUGS.md`).
