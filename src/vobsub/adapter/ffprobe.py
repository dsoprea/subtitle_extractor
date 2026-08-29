import json

import vobsub.adapter.subprocess_run


FFPROBE_COMMAND = "ffprobe"


def ensure_ffprobe_available():
    """Raise FileNotFoundError when ffprobe is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(FFPROBE_COMMAND)


def run_show_streams_json(input_filepath):
    """Return parsed ffprobe -show_streams JSON for input_filepath."""

    ensure_ffprobe_available()

    command_arguments = [
        FFPROBE_COMMAND,
        "-hide_banner",
        "-show_streams",
        "-print_format",
        "json",
        input_filepath,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="ffprobe failed")

    return json.loads(completed.stdout)


def _dvd_stream_id_matches(stream_id_text, dvd_stream_id):
    """Return True when ffprobe stream id matches dvd_stream_id."""

    return int(stream_id_text, 16) == dvd_stream_id


def find_subtitle_stream_index_for_dvd_stream_id(input_filepath, dvd_stream_id):
    """Return ffprobe stream index for dvd_stream_id, or None when absent."""

    show_streams_json = run_show_streams_json(input_filepath)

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

    show_streams_json = run_show_streams_json(input_filepath)
    subtitle_stream_count = 0

    for stream in show_streams_json["streams"]:
        if stream["codec_type"] == "subtitle":
            subtitle_stream_count = subtitle_stream_count + 1

    return subtitle_stream_count
