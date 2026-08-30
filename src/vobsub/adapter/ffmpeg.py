import os

import vobsub.adapter.ffprobe
import vobsub.adapter.subprocess_run
import vobsub.adapter.vob_input


FFMPEG_COMMAND = "ffmpeg"


def ensure_ffmpeg_available():
    """Raise FileNotFoundError when ffmpeg is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(FFMPEG_COMMAND)


def run_extract_dvd_subtitle_stream(
        vob_filepath,
        dvd_stream_id,
        output_mkv_filepath):
    """Extract one DVD subtitle stream from vob_filepath to output_mkv_filepath."""

    ensure_ffmpeg_available()

    subtitle_stream_index = (
        vobsub.adapter.ffprobe.find_subtitle_stream_index_for_dvd_stream_id(
            vob_filepath,
            dvd_stream_id))

    if subtitle_stream_index is None:
        raise RuntimeError(
            "VOB file does not contain DVD subtitle stream id "
            "0x{stream_id:02x}: {vob_filepath}".format(
                stream_id=dvd_stream_id,
                vob_filepath=vob_filepath))

    stream_map = "0:{subtitle_stream_index}".format(
        subtitle_stream_index=subtitle_stream_index)

    command_arguments_before_input = [
        FFMPEG_COMMAND,
        "-hide_banner",
        "-y",
        "-analyzeduration",
        vobsub.adapter.ffprobe.VOB_DEEP_PROBE_ANALYZE_DURATION,
        "-probesize",
        vobsub.adapter.ffprobe.VOB_DEEP_PROBE_SIZE,
    ]
    command_arguments_after_input = [
        "-map",
        stream_map,
        "-c",
        "copy",
        output_mkv_filepath,
    ]

    vobsub.adapter.vob_input.run_command_checked_with_vob_input(
        command_arguments_before_input,
        vob_filepath,
        command_arguments_after_input,
        error_detail="ffmpeg DVD subtitle extract failed")

    if not os.path.isfile(output_mkv_filepath):
        raise RuntimeError(
            "ffmpeg did not create output file: {output_mkv_filepath}".format(
                output_mkv_filepath=output_mkv_filepath))
