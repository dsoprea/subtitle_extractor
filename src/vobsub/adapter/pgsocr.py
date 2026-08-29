import os
import shutil

import vobsub.adapter.subprocess_run


PGSOCR_COMMAND = "pgsocr"


def ensure_pgsocr_available():
    """Raise FileNotFoundError when pgsocr is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(PGSOCR_COMMAND)


def run_pgsocr(
        sup_filepath,
        output_directory_path,
        ocr_language):
    """OCR a PGS sup file to SRT under output_directory_path."""

    ensure_pgsocr_available()

    command_arguments = [
        PGSOCR_COMMAND,
        "-i",
        sup_filepath,
        "-o",
        output_directory_path,
        "-m",
        "paddleocr",
        "-l",
        ocr_language,
        "-f",
        "SRT",
    ]

    vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="pgsocr failed")
