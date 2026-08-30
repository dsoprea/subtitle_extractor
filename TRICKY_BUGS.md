# Tricky bugs

Notes on non-obvious failures seen in the wild.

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

## `lsdvd -t -Oj` empty stdout in Docker (JSONDecodeError on feature trim)

**Symptom:** `extract` fails in the container with `json.decoder.JSONDecodeError: Expecting value: line 1 column 1` in `get_dvd_feature_subtitle_end_seconds` → `run_lsdvd_title_extended_json`.

**Root cause:** Debian/bookworm `lsdvd` does not emit JSON on stdout for `lsdvd -t TITLE -x -Oj DISC` (stdout is empty even when exit code is 0). Host builds may behave differently; do not rely on per-title JSON.

**Fix in this repo:** Chapter lengths for main-feature trim come from `lsdvd -t TITLE -x` text output (`Chapter: …, Length: …` lines), same as other title metadata paths.

## Per-VOB SRT files use local VOB timestamps

**Symptom:** `per_vob/VTS_01_1.srt` cues are tens of seconds early against `VTS_01_1.VOB` in a standalone player (VOB1 often ~39 s).

**Cause:** VobSub OCR timestamps start at the first subtitle packet in the extracted stream (0-based). In many VOBs the DVD subtitle PES stream starts **after** the file's playback origin (`ffprobe` `start_time` on `0x20` minus **format** `start_time` — e.g. VOB1 ≈ 39 s). On continuation VOBs (e.g. `VTS_01_2.VOB`) **video** `start_time` can be hundreds of milliseconds after **format** `start_time`; using video start leaves per-VOB SRT cues early vs embedded subs and many players hide them from file start. Title-merge SRT uses separate title playback offsets; per-VOB files must add this sync offset per file.

**Fix:** `per_vob/*.srt` is OCR repaired with the same **1-hour** max-gap threshold as merged title SRT (collapses DVD PTS resets such as VTS_01_7’s ~25 h jump, which breaks seeking in many players), then shifted by `get_dvd_subtitle_stream_video_sync_offset_seconds()` — subtitle `start_time` minus **format** `start_time` — and trimmed to probed VOB video duration. Do **not** use the old 60 s per-VOB repair (collapsing real idx gaps makes cues jump ahead vs a DVD player; e.g. VTS_01_4 ~2:00). Merged stdout/title SRT still uses title playback offsets plus 1-hour max-gap repair.

## Totem / GStreamer: external `.srt` on `.vob` breaks after seek

**Symptom:** Playing `VTS_01_N.VOB` with a sidecar `VTS_01_N.srt` in Totem (or other GStreamer `playbin` players) shows OCR subs at first, but subtitles disappear after seeking. Embedded DVD subtitle streams in the same VOB keep working.

**Cause:** GStreamer’s external subtitle path (`suburi` + `subparse`) does not reliably resync text subtitles after a video seek on MPEG-VOB inputs. This is a player pipeline limitation, not an SRT timestamp typo.

**Fix:** Use a player that does not rely on GStreamer `playbin` for external subs — **mpv** or **Celluloid** (mpv front-end) on Linux. Example:

```bash
mpv VIDEO_TS/VTS_01_2.VOB --sub-file=output/per_vob/VTS_01_2.srt
```

**VLC** also works for many discs. Totem is fine for embedded DVD subs; for OCR sidecar `per_vob/*.srt`, prefer mpv.


