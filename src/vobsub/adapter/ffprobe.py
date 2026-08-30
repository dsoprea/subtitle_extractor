import json

import vobsub.adapter.subprocess_run
import vobsub.adapter.vob_input


FFPROBE_COMMAND = "ffprobe"

MAX_SANE_VOB_VIDEO_DURATION_SECONDS = 7200.0
VOB_DEEP_PROBE_ANALYZE_DURATION = "100M"
VOB_DEEP_PROBE_SIZE = "100M"


def ensure_ffprobe_available():
    """Raise FileNotFoundError when ffprobe is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(FFPROBE_COMMAND)


def run_show_streams_json(input_filepath, *, deep_vob_probe=False):
    """Return parsed ffprobe -show_streams JSON for input_filepath."""

    ensure_ffprobe_available()

    command_arguments = [
        FFPROBE_COMMAND,
        "-hide_banner",
    ]

    if deep_vob_probe:
        command_arguments.extend([
            "-analyzeduration",
            VOB_DEEP_PROBE_ANALYZE_DURATION,
            "-probesize",
            VOB_DEEP_PROBE_SIZE,
        ])

    command_arguments.extend([
        "-show_format",
        "-show_streams",
        "-print_format",
        "json",
    ])

    completed = vobsub.adapter.vob_input.run_command_checked_with_vob_input(
        command_arguments,
        input_filepath,
        [],
        error_detail="ffprobe failed")

    return json.loads(completed.stdout)


def _get_video_stream(show_streams_json):
    """Return the first video stream object from show_streams_json."""

    for stream in show_streams_json["streams"]:
        if stream["codec_type"] == "video":
            return stream

    raise RuntimeError("ffprobe found no video stream")


def _read_duration_seconds_from_show_streams_json(show_streams_json):
    """Return video or container duration from ffprobe JSON, or None when absent."""

    for stream in show_streams_json["streams"]:
        if stream["codec_type"] != "video":
            continue

        try:
            duration_seconds = float(stream["duration"])
        except KeyError:
            break

        if duration_seconds <= MAX_SANE_VOB_VIDEO_DURATION_SECONDS:
            return duration_seconds

        return None

    try:
        duration_seconds = float(show_streams_json["format"]["duration"])
    except KeyError:
        return None

    if duration_seconds <= MAX_SANE_VOB_VIDEO_DURATION_SECONDS:
        return duration_seconds

    return None


def _probe_vob_video_duration_seconds(input_filepath):
    """Return probed video duration, or None when ffprobe reports an outlier."""

    show_streams_json = run_show_streams_json(input_filepath)

    return _read_duration_seconds_from_show_streams_json(show_streams_json)


def get_vob_video_duration_seconds(input_filepath):
    """Return standalone VOB video duration in seconds, or None when unknown."""

    return _probe_vob_video_duration_seconds(input_filepath)


def _resolve_title_vob_durations(title_vob_filepaths, title_length_seconds):
    """Return resolved playback durations for each title VOB."""

    probed_durations = []
    missing_indices = []

    for title_vob_index, title_vob_filepath in enumerate(title_vob_filepaths):
        probed_duration_seconds = _probe_vob_video_duration_seconds(title_vob_filepath)
        if probed_duration_seconds is None:
            probed_durations.append(None)
            missing_indices.append(title_vob_index)
        else:
            probed_durations.append(probed_duration_seconds)

    if len(missing_indices) == 0:
        return probed_durations

    sane_duration_total_seconds = sum(
        duration_seconds
        for duration_seconds in probed_durations
        if duration_seconds is not None)
    residual_duration_seconds = title_length_seconds - sane_duration_total_seconds
    if residual_duration_seconds < 0.0:
        residual_duration_seconds = 0.0

    missing_payload_byte_lengths = []
    for missing_index in missing_indices:
        missing_payload_byte_lengths.append(
            vobsub.adapter.vob_input.get_vob_payload_byte_length(
                title_vob_filepaths[missing_index]))

    total_missing_payload_byte_length = sum(missing_payload_byte_lengths)

    for missing_index, payload_byte_length in zip(
            missing_indices,
            missing_payload_byte_lengths):
        if total_missing_payload_byte_length > 0.0:
            duration_share_seconds = (
                residual_duration_seconds
                * payload_byte_length
                / total_missing_payload_byte_length)
        else:
            duration_share_seconds = (
                residual_duration_seconds
                / len(missing_indices))

        probed_durations[missing_index] = max(duration_share_seconds, 0.0)

    return probed_durations


def compute_title_vob_playback_offsets(title_vob_filepaths, title_length_seconds):
    """Return playback start offsets in seconds for each title VOB filepath."""

    title_vob_durations = _resolve_title_vob_durations(
        title_vob_filepaths,
        title_length_seconds)
    playback_offsets = []
    cumulative_duration_seconds = 0.0

    for title_vob_filepath, title_vob_duration_seconds in zip(
            title_vob_filepaths,
            title_vob_durations):
        playback_offsets.append((title_vob_filepath, cumulative_duration_seconds))
        cumulative_duration_seconds = (
            cumulative_duration_seconds + title_vob_duration_seconds)

    return playback_offsets


def _dvd_stream_id_matches(stream_id_text, dvd_stream_id):
    """Return True when ffprobe stream id matches dvd_stream_id."""

    return int(stream_id_text, 16) == dvd_stream_id


def _get_stream_start_time_seconds(stream):
    """Return ffprobe start_time for one stream object."""

    return float(stream["start_time"])


def get_dvd_subtitle_stream_video_sync_offset_seconds(input_filepath, dvd_stream_id):
    """Return seconds to add to OCR SRT cues for standalone VOB playback sync."""

    show_streams_json = run_show_streams_json(
        input_filepath,
        deep_vob_probe=True)
    format_start_time_seconds = float(show_streams_json["format"]["start_time"])
    subtitle_start_time_seconds = None

    for stream in show_streams_json["streams"]:
        if stream["codec_type"] != "subtitle":
            continue

        stream_id_text = stream["id"]
        if not _dvd_stream_id_matches(stream_id_text, dvd_stream_id):
            continue

        subtitle_start_time_seconds = _get_stream_start_time_seconds(stream)
        break

    if subtitle_start_time_seconds is None:
        return 0.0

    return subtitle_start_time_seconds - format_start_time_seconds


def find_subtitle_stream_index_for_dvd_stream_id(input_filepath, dvd_stream_id):
    """Return ffprobe stream index for dvd_stream_id, or None when absent."""

    show_streams_json = run_show_streams_json(
        input_filepath,
        deep_vob_probe=True)

    for stream in show_streams_json["streams"]:
        if stream["codec_type"] != "subtitle":
            continue

        stream_id_text = stream["id"]
        if _dvd_stream_id_matches(stream_id_text, dvd_stream_id):
            return stream["index"]

    return None


def vob_filepath_has_dvd_subtitle_stream(input_filepath, dvd_stream_id):
    """Return True when input_filepath contains the DVD subtitle stream id."""

    return find_subtitle_stream_index_for_dvd_stream_id(
        input_filepath,
        dvd_stream_id) is not None


def count_subtitle_streams(input_filepath):
    """Return the number of subtitle streams in input_filepath."""

    show_streams_json = run_show_streams_json(
        input_filepath,
        deep_vob_probe=True)
    subtitle_stream_count = 0

    for stream in show_streams_json["streams"]:
        if stream["codec_type"] == "subtitle":
            subtitle_stream_count = subtitle_stream_count + 1

    return subtitle_stream_count
