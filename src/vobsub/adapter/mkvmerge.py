import json
import os
import shutil
import subprocess

import vobsub.adapter.subprocess_run


MKVMERGE_COMMAND = "mkvmerge"


def ensure_mkvmerge_available():
    """Raise FileNotFoundError when mkvmerge is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(MKVMERGE_COMMAND)


def _run_mkvmerge_checked(command_arguments, *, error_detail, output_mkv_filepath=None):
    """Run mkvmerge; accept exit code 1 when warnings produced a non-empty output."""

    completed = subprocess.run(
        command_arguments,
        capture_output=True,
        text=True)

    if completed.returncode == 0:
        return completed

    if (
            completed.returncode == 1
            and output_mkv_filepath is not None
            and os.path.isfile(output_mkv_filepath)
            and os.path.getsize(output_mkv_filepath) > 0):
        return completed

    stderr_text = completed.stderr.strip()
    stdout_text = completed.stdout.strip()

    if stderr_text == "" and stdout_text != "":
        stderr_text = stdout_text

    if stderr_text == "":
        stderr_text = "(no stderr)"

    raise vobsub.adapter.subprocess_run.SubprocessCommandError(
        "{error_detail}\ncommand: {command}\nexit code: {exit_code}"
        "\nstderr:\n{stderr}".format(
            error_detail=error_detail,
            command=" ".join(command_arguments),
            exit_code=completed.returncode,
            stderr=stderr_text))


def _build_mkvmerge_command_prefix(mkvmerge_title_selection_arguments):
    """Return mkvmerge argv prefix before the input source."""

    command_arguments = [MKVMERGE_COMMAND]

    command_arguments.extend(mkvmerge_title_selection_arguments)

    return command_arguments


def run_identify_json(mkvmerge_source, mkvmerge_title_selection_arguments=None):
    """Return parsed JSON from mkvmerge --identify for mkvmerge_source."""

    ensure_mkvmerge_available()

    command_arguments = _build_mkvmerge_command_prefix(
        mkvmerge_title_selection_arguments or [])
    command_arguments.extend([
        "--identification-format",
        "json",
        "--identify",
        mkvmerge_source,
    ])

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="mkvmerge identify failed")

    return json.loads(completed.stdout)


def run_mux_subtitle_only(
        mkvmerge_source,
        output_mkv_filepath,
        mkvmerge_track_id,
        mkvmerge_append_sources=None,
        mkvmerge_title_selection_arguments=None):
    """Mux a single subtitle track into output_mkv_filepath."""

    ensure_mkvmerge_available()

    command_arguments = [
        MKVMERGE_COMMAND,
        "-o",
        output_mkv_filepath,
    ]
    command_arguments.extend(mkvmerge_title_selection_arguments or [])
    command_arguments.extend([
        "--no-video",
        "--no-audio",
        "--subtitle-tracks",
        str(mkvmerge_track_id),
        mkvmerge_source,
    ])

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

    if os.path.isfile(output_mkv_filepath):
        os.remove(output_mkv_filepath)

    _run_mkvmerge_checked(
        command_arguments,
        error_detail="mkvmerge append mux failed",
        output_mkv_filepath=output_mkv_filepath)

    if not os.path.isfile(output_mkv_filepath):
        raise RuntimeError(
            "mkvmerge did not create output file: {output_mkv_filepath}".format(
                output_mkv_filepath=output_mkv_filepath))
