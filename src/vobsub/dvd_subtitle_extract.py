import json
import os

import vobsub.adapter.ffmpeg
import vobsub.adapter.ffprobe
import vobsub.adapter.mkvextract
import vobsub.adapter.subtile_ocr
import vobsub.cli_progress
import vobsub.disc_input
import vobsub.dvd_subtitle_lsdvd
import vobsub.srt_timing


def _list_title_vob_filepaths(disc_input):
    """Return ordered title VOB filepaths from disc_input."""

    title_vob_filepaths = [disc_input.mkvmerge_source]
    title_vob_filepaths.extend(disc_input.mkvmerge_append_sources)

    return title_vob_filepaths


def _build_segment_mkv_filepath(output_directory_path, segment_index):
    """Return temp segment MKV path for one VOB subtitle extract."""

    return os.path.join(
        output_directory_path,
        ".vobsub_dvd_segment_{segment_index}.mkv".format(
            segment_index=segment_index))


def _build_segment_extract_prefix(output_directory_path, segment_index):
    """Return mkvextract output prefix for one VOB segment."""

    return os.path.join(
        output_directory_path,
        "vobsub_extract_{segment_index}".format(segment_index=segment_index))


def _build_segment_srt_filepath(output_directory_path, segment_index):
    """Return temp SRT path for one VOB segment."""

    return os.path.join(
        output_directory_path,
        ".vobsub_segment_{segment_index}.srt".format(
            segment_index=segment_index))


def _build_shifted_segment_srt_filepath(output_directory_path, segment_index):
    """Return offset-adjusted temp SRT path for one VOB segment."""

    return os.path.join(
        output_directory_path,
        ".vobsub_segment_shifted_{segment_index}.srt".format(
            segment_index=segment_index))


def _build_per_vob_repaired_segment_srt_filepath(output_directory_path, segment_index):
    """Return temp SRT path for per-VOB OCR PTS repair before sync shift."""

    return os.path.join(
        output_directory_path,
        ".vobsub_per_vob_repaired_{segment_index}.srt".format(
            segment_index=segment_index))


def _remove_file_if_present(filepath):
    """Remove filepath when it exists."""

    if os.path.isfile(filepath):
        os.remove(filepath)


def _write_output_metadata_json(output_directory_path, metadata):
    """Write derived extract parameters to OUTPUT_PATH/metadata.json."""

    metadata_filepath = os.path.join(output_directory_path, "metadata.json")

    with open(metadata_filepath, "w", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _collect_segment_intermediate_filepaths(
        output_directory_path,
        segment_index):
    """Return intermediate paths for one segment extraction."""

    extract_prefix = _build_segment_extract_prefix(
        output_directory_path,
        segment_index)

    return [
        _build_segment_mkv_filepath(output_directory_path, segment_index),
        "{extract_prefix}.idx".format(extract_prefix=extract_prefix),
        "{extract_prefix}.sub".format(extract_prefix=extract_prefix),
        _build_segment_srt_filepath(output_directory_path, segment_index),
        _build_shifted_segment_srt_filepath(output_directory_path, segment_index),
    ]


def extract_dvd_subtitle_to_srt(
        disc_input,
        dvd_stream_id,
        output_srt_filepath,
        *,
        tesseract_language,
        keep_intermediate=False,
        show_progress=True,
        per_vob_output_directory_path=None):
    """OCR one DVD subtitle stream from title VOBs into output_srt_filepath."""

    output_directory_path = os.path.dirname(output_srt_filepath)
    if per_vob_output_directory_path is not None:
        os.makedirs(per_vob_output_directory_path, exist_ok=True)
    title_vob_filepaths = _list_title_vob_filepaths(disc_input)
    title_length_seconds = vobsub.dvd_subtitle_lsdvd.get_title_length_seconds(
        disc_input.disc_root,
        disc_input.title_number)
    feature_subtitle_end_seconds = (
        vobsub.dvd_subtitle_lsdvd.get_dvd_feature_subtitle_end_seconds(
            disc_input.disc_root,
            disc_input.title_number))
    playback_offsets = vobsub.adapter.ffprobe.compute_title_vob_playback_offsets(
        title_vob_filepaths,
        title_length_seconds)
    segment_entries = []

    for title_vob_filepath, playback_offset_seconds in playback_offsets:
        if playback_offset_seconds >= title_length_seconds:
            continue

        if vobsub.adapter.ffprobe.vob_filepath_has_dvd_subtitle_stream(
                title_vob_filepath,
                dvd_stream_id):
            segment_entries.append(
                (title_vob_filepath, playback_offset_seconds))

    if len(segment_entries) == 0:
        raise RuntimeError(
            "no title VOB files contain DVD subtitle stream id "
            "0x{stream_id:02x}".format(
                stream_id=dvd_stream_id))

    progress_bar = None

    if show_progress:
        progress_step_count = 2

        progress_bar = vobsub.cli_progress.StderrProgressBar(
            len(segment_entries) * progress_step_count + 1)

    shifted_segment_srt_filepaths = []
    intermediate_filepaths = []
    video_sync_shifts_by_vob = {}

    try:
        for segment_index, (title_vob_filepath, playback_offset_seconds) in enumerate(
                segment_entries):
            segment_mkv_filepath = _build_segment_mkv_filepath(
                output_directory_path,
                segment_index)
            extract_prefix = _build_segment_extract_prefix(
                output_directory_path,
                segment_index)
            segment_srt_filepath = _build_segment_srt_filepath(
                output_directory_path,
                segment_index)
            shifted_segment_srt_filepath = _build_shifted_segment_srt_filepath(
                output_directory_path,
                segment_index)
            intermediate_filepaths.extend(
                _collect_segment_intermediate_filepaths(
                    output_directory_path,
                    segment_index))

            vob_basename = os.path.basename(title_vob_filepath)
            if progress_bar is not None:
                progress_bar.advance(
                    "extract {vob_basename}".format(vob_basename=vob_basename))

            vobsub.adapter.ffmpeg.run_extract_dvd_subtitle_stream(
                title_vob_filepath,
                dvd_stream_id,
                segment_mkv_filepath)
            vobsub.adapter.mkvextract.run_extract_track(
                segment_mkv_filepath,
                0,
                extract_prefix)

            if progress_bar is not None:
                progress_bar.advance(
                    "OCR {vob_basename}".format(vob_basename=vob_basename))

            vobsub.adapter.subtile_ocr.run_subtile_ocr(
                "{extract_prefix}.idx".format(extract_prefix=extract_prefix),
                segment_srt_filepath,
                tesseract_language)

            vob_subtitle_video_sync_offset_seconds = (
                vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds(
                    title_vob_filepath,
                    dvd_stream_id))
            video_sync_shifts_by_vob[title_vob_filepath] = float(
                vob_subtitle_video_sync_offset_seconds)

            if per_vob_output_directory_path is not None:
                per_vob_repaired_segment_srt_filepath = (
                    _build_per_vob_repaired_segment_srt_filepath(
                        output_directory_path,
                        segment_index))
                intermediate_filepaths.append(
                    per_vob_repaired_segment_srt_filepath)
                vobsub.srt_timing.repair_srt_timestamp_discontinuities(
                    segment_srt_filepath,
                    per_vob_repaired_segment_srt_filepath,
                    vobsub.srt_timing._MAX_SRT_CONTINUOUS_GAP_SECONDS)
                vob_stem = os.path.splitext(os.path.basename(title_vob_filepath))[0]
                per_vob_srt_filepath = os.path.join(
                    per_vob_output_directory_path,
                    "{vob_stem}.srt".format(vob_stem=vob_stem))
                vobsub.srt_timing.shift_srt_file_timestamps(
                    per_vob_repaired_segment_srt_filepath,
                    vob_subtitle_video_sync_offset_seconds,
                    per_vob_srt_filepath)
                per_vob_playback_end_seconds = (
                    feature_subtitle_end_seconds
                    - playback_offset_seconds
                    + vob_subtitle_video_sync_offset_seconds)
                vob_video_duration_seconds = (
                    vobsub.adapter.ffprobe.get_vob_video_duration_seconds(
                        title_vob_filepath))
                if vob_video_duration_seconds is not None:
                    if per_vob_playback_end_seconds > vob_video_duration_seconds:
                        per_vob_playback_end_seconds = vob_video_duration_seconds
                if per_vob_playback_end_seconds < 0.0:
                    per_vob_playback_end_seconds = 0.0
                vobsub.srt_timing.trim_srt_file_to_playback_end(
                    per_vob_srt_filepath,
                    per_vob_playback_end_seconds,
                    per_vob_srt_filepath)
                if (
                        os.path.isfile(per_vob_srt_filepath)
                        and os.path.getsize(per_vob_srt_filepath) == 0):
                    os.remove(per_vob_srt_filepath)

            # Title-merge timeline = cumulative VOB playback start plus the same
            # per-VOB subtitle/format sync used for standalone per_vob/*.srt so
            # cues align with a continuous title encode (HandBrake / ffmpeg).
            vobsub.srt_timing.repair_srt_timestamp_discontinuities(
                segment_srt_filepath,
                segment_srt_filepath)
            title_segment_shift_seconds = (
                playback_offset_seconds
                + vob_subtitle_video_sync_offset_seconds)
            vobsub.srt_timing.shift_srt_file_timestamps(
                segment_srt_filepath,
                title_segment_shift_seconds,
                shifted_segment_srt_filepath)
            shifted_segment_srt_filepaths.append(shifted_segment_srt_filepath)

        if per_vob_output_directory_path is not None:
            _write_output_metadata_json(
                os.path.dirname(per_vob_output_directory_path),
                {
                    "video_sync_shifts_by_vob": video_sync_shifts_by_vob,
                })

        if progress_bar is not None:
            progress_bar.advance("merge SRT")

        merged_srt_filepath = os.path.join(
            output_directory_path,
            ".vobsub_merged.srt")
        intermediate_filepaths.append(merged_srt_filepath)

        vobsub.srt_timing.merge_srt_files(
            shifted_segment_srt_filepaths,
            merged_srt_filepath)
        vobsub.srt_timing.trim_srt_file_to_playback_end(
            merged_srt_filepath,
            feature_subtitle_end_seconds,
            output_srt_filepath)
    finally:
        if progress_bar is not None:
            progress_bar.finish()

        if not keep_intermediate:
            for intermediate_filepath in intermediate_filepaths:
                _remove_file_if_present(intermediate_filepath)
