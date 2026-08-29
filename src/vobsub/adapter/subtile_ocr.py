import os
import shutil

import vobsub.adapter.subprocess_run


SUBTILE_OCR_COMMAND = "subtile-ocr"


def ensure_subtile_ocr_available():
    """Raise FileNotFoundError when subtile-ocr is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(SUBTILE_OCR_COMMAND)


def run_subtile_ocr(
        idx_filepath,
        output_srt_filepath,
        tesseract_language,
        *,
        ifo_filepath=None):
    """OCR a VobSub idx/sub pair to output_srt_filepath."""

    ensure_subtile_ocr_available()

    command_arguments = [
        SUBTILE_OCR_COMMAND,
        "-l",
        tesseract_language,
        "-o",
        output_srt_filepath,
    ]

    if ifo_filepath is not None:
        command_arguments.extend([
            "--ifo",
            ifo_filepath,
        ])

    command_arguments.append(idx_filepath)

    vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="subtile-ocr failed")

    if not os.path.isfile(output_srt_filepath):
        raise RuntimeError(
            "subtile-ocr did not create output file: {output_srt_filepath}".format(
                output_srt_filepath=output_srt_filepath))
