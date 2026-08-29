import json
import os
import shutil

import vobsub.adapter.subprocess_run


MKVMERGE_COMMAND = "mkvmerge"


def ensure_mkvmerge_available():
    """Raise FileNotFoundError when mkvmerge is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(MKVMERGE_COMMAND)


def run_identify_json(mkvmerge_source):
    """Return parsed JSON from mkvmerge --identify for mkvmerge_source."""

    ensure_mkvmerge_available()

    command_arguments = [
        MKVMERGE_COMMAND,
        "--identification-format",
        "json",
        "--identify",
        mkvmerge_source,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="mkvmerge identify failed")

    return json.loads(completed.stdout)


def run_mux_subtitle_only(
        mkvmerge_source,
        output_mkv_filepath,
        mkvmerge_track_id,
        mkvmerge_append_sources=None):
    """Mux a single subtitle track into output_mkv_filepath."""

    ensure_mkvmerge_available()

    command_arguments = [
        MKVMERGE_COMMAND,
        "-o",
        output_mkv_filepath,
        "--no-video",
        "--no-audio",
        "--subtitle-tracks",
        str(mkvmerge_track_id),
        mkvmerge_source,
    ]

    if mkvmerge_append_sources is not None:
        for append_source in mkvmerge_append_sources:
            command_arguments.append(
                "+{append_source}".format(append_source=append_source))

    vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="mkvmerge subtitle-only mux failed")

    if not os.path.isfile(output_mkv_filepath):
        raise RuntimeError(
            "mkvmerge did not create output file: {output_mkv_filepath}".format(
                output_mkv_filepath=output_mkv_filepath))


def run_mux_append_sources(
        first_input_filepath,
        output_mkv_filepath,
        append_input_filepaths):
    """Append MKV inputs into output_mkv_filepath without track filtering."""

    ensure_mkvmerge_available()

    command_arguments = [
        MKVMERGE_COMMAND,
        "-o",
        output_mkv_filepath,
        first_input_filepath,
    ]

    for append_input_filepath in append_input_filepaths:
        command_arguments.append(
            "+{append_input_filepath}".format(
                append_input_filepath=append_input_filepath))

    vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="mkvmerge append mux failed")

    if not os.path.isfile(output_mkv_filepath):
        raise RuntimeError(
            "mkvmerge did not create output file: {output_mkv_filepath}".format(
                output_mkv_filepath=output_mkv_filepath))
