# Tricky bugs

Notes on non-obvious failures seen in the wild.

## pgsocr + Pillow 13 (`TypeError` in `ImagePalette._tobytes`)

**Symptom:** PGS extract reaches `OCR PGS to SRT`, then `pgsocr` crashes with `TypeError: only integer scalar arrays can be converted to a scalar index` inside `PIL.ImagePalette._tobytes` while processing the first subtitle bitmap (`img.putalpha` in `pgsocr/img_utils.py`). Stderr may show `0lines` on the tqdm bar before the traceback.

**Root cause:** `pgsocr` 0.1.5 builds palette images in a way that **Pillow 13** no longer accepts. `pip install pgsocr` in the Docker image pulled Pillow 13 as a transitive dependency.

**Fix in this repo:** Dockerfile installs `pgsocr` with `Pillow>=10.0.0,<13`. Pillow 11.x completes One_Chance PGS OCR successfully.

**Prevention:** After changing Docker Python deps, smoke-test PGS OCR on a Blu-ray rip, not only unit tests (PGS path is integration-heavy).

## DVD VOB subtitles missing until deep ffprobe (`VTS_01_1.VOB` starts at 19:56)

**Symptom:** Extracted SRT for a DVD title starts ~20 minutes in (e.g. first cue at `00:19:56` on *The Accountant* title 1). Large gaps appear later (e.g. no cues from ~39 min to ~91 min). `ffprobe` on `VTS_01_1.VOB` shows video and audio only — no `dvd_subtitle` streams.

**Actual disc:** English Normal (`0x20`) **is** on `VTS_01_1.VOB`. The VOB is ~19:56 long; subs are interleaved in the file. The ~19:56 offset matched `VTS_01_1` duration because we only processed `VTS_01_2` onward.

**Root cause:** On some DVDs, subtitle PES streams **first appear mid-VOB** (not at file start). Default `ffprobe` / `ffmpeg` probe window (`probesize` ~5 MB) scans only the beginning, so subtitle streams are invisible at probe time. Code that skips VOBs when `vob_filepath_has_dvd_subtitle_stream()` is false never extracts VOB1 (or VOB3–5 on the same title).

**How to verify:**

```bash
# Shallow probe — often wrong
ffprobe -v error -select_streams s -show_entries stream=id -of csv=p=0 VIDEO_TS/VTS_01_1.VOB

# Deep probe — finds late-appearing streams
ffprobe -v error -analyzeduration 100M -probesize 100M \
  -select_streams s -show_entries stream=id -of csv=p=0 VIDEO_TS/VTS_01_1.VOB
```

Decoding the whole file also reveals them (`ffmpeg -i VTS_01_1.VOB …` logs `New subtitle stream with index …` tens of seconds in).

**Fix in this repo:** `vobsub.adapter.ffprobe` and `vobsub.adapter.ffmpeg` use `-analyzeduration 100M -probesize 100M` when detecting and extracting DVD subtitle streams from per-title VOB files.

**Do not assume:** “No subs in ffprobe” means “no subs on disc.” Check deep probe or full demux before skipping a VOB segment.

## DVD VOB files with 1 MiB leading zero padding (`Invalid data found when processing input`)

**Symptom:** `extract` fails immediately on `compute_title_vob_playback_offsets` with `ffprobe failed` / `Invalid data found when processing input` on `VTS_01_1.VOB` (or other title VOBs). `file(1)` reports `data`; `xxd` shows the first megabyte is all `0x00`; the first MPEG pack header (`00 00 01 ba`) appears at byte offset **1048576**.

**Root cause:** Some DVD rips (sparse copies, certain tools) prepend a **1 MiB zero block** before the real MPEG-PS payload. `ffprobe` and `ffmpeg` open the file from byte 0, reject the padding as invalid, and exit before reaching the real stream — even with large `-probesize` / `-analyzeduration`.

**How to verify:**

```bash
xxd VIDEO_TS/VTS_01_1.VOB | head
python3 -c "d=open('VIDEO_TS/VTS_01_1.VOB','rb').read(2_000_000); print(d.find(bytes.fromhex('000001ba')))"

# Fails
ffprobe -hide_banner VIDEO_TS/VTS_01_1.VOB

# Works when the zero block is skipped (example offset 1048576)
tail -c +1048577 VIDEO_TS/VTS_01_1.VOB | ffprobe -hide_banner -f mpeg -i pipe:0
```

**Fix in this repo:** `vobsub.adapter.vob_input.find_mpeg_pack_start_byte_offset()` locates the first pack header; `resolve_ffmpeg_input_filepath()` writes a cached `dd` copy with the zero block removed when needed. `run_command_checked_with_vob_input()` runs `ffprobe`/`ffmpeg` on that trimmed file so demux matches a normal VOB.

## `lsdvd -t -Oj` empty stdout in Docker (JSONDecodeError on feature trim)

**Symptom:** `extract` fails in the container with `json.decoder.JSONDecodeError: Expecting value: line 1 column 1` in `get_dvd_feature_subtitle_end_seconds` → `run_lsdvd_title_extended_json`.

**Root cause:** Debian/bookworm `lsdvd` does not emit JSON on stdout for `lsdvd -t TITLE -x -Oj DISC` (stdout is empty even when exit code is 0). Host builds may behave differently; do not rely on per-title JSON.

**Fix in this repo:** Chapter lengths for main-feature trim come from `lsdvd -t TITLE -x` text output (`Chapter: …, Length: …` lines), same as other title metadata paths.

## Merged title SRT early vs HandBrake / continuous title encode

**Symptom:** `per_vob/VTS_01_N.srt` lines up with each standalone `.VOB`, but the merged stdout SRT (e.g. `the_accountant.srt`) is early against a continuous title re-encode (`*.mp4` / HandBrake from `VIDEO_TS` title 1). Opening dialogue often lands at `00:00:00` in the SRT while the matching picture is ~tens of seconds into the file (VOB1 commonly ~39 s).

**Cause:** OCR cues are 0-based at the first subtitle packet in each VOB extract. Standalone VOB playback needs subtitle `start_time` − format `start_time` (video sync). The title-merge path used to add only the cumulative **playback** offset between VOBs and **omitted** that per-VOB sync, so the merged file matched “subtitle-stream local” time, not the continuous video timeline HandBrake emits.

**Fix:** For each VOB segment, shift merge cues by `playback_offset_seconds + video_sync_offset_seconds` (same sync as `per_vob/*.srt`). Re-extract after this change; old merged SRTs stay early.

## Per-VOB SRT files use local VOB timestamps

**Symptom:** `per_vob/VTS_01_1.srt` cues are tens of seconds early against `VTS_01_1.VOB` in a standalone player (VOB1 often ~39 s).

**Cause:** VobSub OCR timestamps start at the first subtitle packet in the extracted stream (0-based). In many VOBs the DVD subtitle PES stream starts **after** the file's playback origin (`ffprobe` `start_time` on `0x20` minus **format** `start_time` — e.g. VOB1 ≈ 39 s). On continuation VOBs (e.g. `VTS_01_2.VOB`) **video** `start_time` can be hundreds of milliseconds after **format** `start_time`; using video start leaves per-VOB SRT cues early vs embedded subs and many players hide them from file start. Title-merge SRT uses separate title playback offsets; per-VOB files must add this sync offset per file.

**Fix:** `per_vob/*.srt` is OCR repaired with the same **1-hour** max-gap threshold as merged title SRT (collapses DVD PTS resets such as VTS_01_7’s ~25 h jump, which breaks seeking in many players), then shifted by `get_dvd_subtitle_stream_video_sync_offset_seconds()` — subtitle `start_time` minus **format** `start_time` — and trimmed to the same main-feature playback end as merged stdout SRT (lsdvd chapter stub/credits heuristic), capped by probed VOB video duration. Do **not** use the old 60 s per-VOB repair (collapsing real idx gaps makes cues jump ahead vs a DVD player; e.g. VTS_01_4 ~2:00). Merged stdout/title SRT uses title playback offsets **plus** the same per-VOB sync, with 1-hour max-gap repair.

## Totem / GStreamer: external `.srt` on `.vob` breaks after seek

**Symptom:** Playing `VTS_01_N.VOB` with a sidecar `VTS_01_N.srt` in Totem (or other GStreamer `playbin` players) shows OCR subs at first, but subtitles disappear after seeking. Embedded DVD subtitle streams in the same VOB keep working.

**Cause:** GStreamer’s external subtitle path (`suburi` + `subparse`) does not reliably resync text subtitles after a video seek on MPEG-VOB inputs. This is a player pipeline limitation, not an SRT timestamp typo.

**Fix:** Use a player that does not rely on GStreamer `playbin` for external subs — **mpv** or **Celluloid** (mpv front-end) on Linux. Example:

```bash
mpv VIDEO_TS/VTS_01_2.VOB --sub-file=output/per_vob/VTS_01_2.srt
```

**VLC** also works for many discs. Totem is fine for embedded DVD subs; for OCR sidecar `per_vob/*.srt`, prefer mpv.


