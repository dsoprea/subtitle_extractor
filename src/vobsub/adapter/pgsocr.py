import os

import vobsub.adapter.subprocess_run


PGSOCR_COMMAND = "pgsocr"


def ensure_pgsocr_available():
    """Raise FileNotFoundError when pgsocr is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(PGSOCR_COMMAND)


def _ensure_pgsocr_sup_input_filepath(sup_filepath):
    """Return a .sup path for pgsocr; hard-link extensionless mkvextract output when needed."""

    if sup_filepath.endswith(".sup"):
        return sup_filepath, False

    sup_filepath_with_extension = "{sup_filepath}.sup".format(sup_filepath=sup_filepath)

    if os.path.isfile(sup_filepath_with_extension):
        return sup_filepath_with_extension, False

    if os.path.isfile(sup_filepath):
        os.link(sup_filepath, sup_filepath_with_extension)
        return sup_filepath_with_extension, True

    return sup_filepath_with_extension, False


def run_pgsocr(
        sup_filepath,
        output_directory_path,
        ocr_language):
    """OCR a PGS sup file to SRT under output_directory_path."""

    ensure_pgsocr_available()

    pgsocr_sup_filepath, created_sup_hardlink = _ensure_pgsocr_sup_input_filepath(
        sup_filepath)

    command_arguments = [
        PGSOCR_COMMAND,
        "-i",
        pgsocr_sup_filepath,
        "-o",
        output_directory_path,
        "-m",
        "tesseract",
        "-l",
        ocr_language,
        "-f",
        "srt",
    ]

    try:
        vobsub.adapter.subprocess_run.run_command_checked(
            command_arguments,
            error_detail="pgsocr failed")
    finally:
        if created_sup_hardlink and os.path.isfile(pgsocr_sup_filepath):
            os.remove(pgsocr_sup_filepath)