import os
import shutil

import vobsub.adapter.subprocess_run


MKVEXTRACT_COMMAND = "mkvextract"


def ensure_mkvextract_available():
    """Raise FileNotFoundError when mkvextract is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(MKVEXTRACT_COMMAND)


def run_extract_track(input_mkv_filepath, mkvmerge_track_id, output_prefix):
    """Extract one track from input_mkv_filepath to output_prefix payload."""

    ensure_mkvextract_available()

    track_selector = "{track_id}:{output_prefix}".format(
        track_id=mkvmerge_track_id,
        output_prefix=output_prefix)

    command_arguments = [
        MKVEXTRACT_COMMAND,
        "tracks",
        input_mkv_filepath,
        track_selector,
    ]

    vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="mkvextract tracks failed")
