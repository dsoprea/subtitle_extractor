import os

import vobsub.adapter.subprocess_run


FFMPEG_COMMAND = "ffmpeg"


def ensure_ffmpeg_available():
    """Raise FileNotFoundError when ffmpeg is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(FFMPEG_COMMAND)


def run_extract_dvd_subtitle_stream(
        vob_filepath,
        subtitle_stream_index,
        output_mkv_filepath):
    """Extract one DVD subtitle stream from vob_filepath to output_mkv_filepath."""

    ensure_ffmpeg_available()

    subtitle_map = "0:s:{subtitle_stream_index}".format(
        subtitle_stream_index=subtitle_stream_index)

    command_arguments = [
        FFMPEG_COMMAND,
        "-hide_banner",
        "-y",
        "-i",
        vob_filepath,
        "-map",
        subtitle_map,
        "-c",
        "copy",
        output_mkv_filepath,
    ]

    vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="ffmpeg DVD subtitle extract failed")

    if not os.path.isfile(output_mkv_filepath):
        raise RuntimeError(
            "ffmpeg did not create output file: {output_mkv_filepath}".format(
                output_mkv_filepath=output_mkv_filepath))
