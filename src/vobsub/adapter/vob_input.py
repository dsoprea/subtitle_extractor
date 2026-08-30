import functools
import os
import tempfile

import vobsub.adapter.subprocess_run


MPEG_PACK_START_CODE = b"\x00\x00\x01\xba"
MAX_LEADING_PADDING_SCAN_BYTES = 16 * 1024 * 1024
VOB_INPUT_READ_CHUNK_BYTES = 1024 * 1024
TRIMMED_VOB_CACHE_DIRECTORY_NAME = "vobsub_trimmed_vob"


@functools.lru_cache(maxsize=128)
def find_mpeg_pack_start_byte_offset(input_filepath):
    """Return byte offset of the first MPEG pack header in input_filepath."""

    with open(input_filepath, "rb") as handle:
        file_offset = 0
        previous_tail = b""

        while file_offset < MAX_LEADING_PADDING_SCAN_BYTES:
            chunk = handle.read(VOB_INPUT_READ_CHUNK_BYTES)
            if chunk == b"":
                break

            search_buffer = previous_tail + chunk
            pack_index = search_buffer.find(MPEG_PACK_START_CODE)
            if pack_index >= 0:
                return file_offset - len(previous_tail) + pack_index

            previous_tail = search_buffer[-3:]
            file_offset = file_offset + len(chunk)

    return 0


def get_vob_payload_byte_length(input_filepath):
    """Return VOB file size minus any leading zero padding before the MPEG pack."""

    mpeg_pack_start_byte_offset = find_mpeg_pack_start_byte_offset(input_filepath)
    file_size_bytes = os.path.getsize(input_filepath)

    return file_size_bytes - mpeg_pack_start_byte_offset


def _build_trimmed_vob_cache_filepath(input_filepath):
    """Return cache filepath for a dd-trimmed copy of input_filepath."""

    source_stat = os.stat(input_filepath)
    trim_cache_directory_path = os.path.join(
        tempfile.gettempdir(),
        TRIMMED_VOB_CACHE_DIRECTORY_NAME)
    os.makedirs(trim_cache_directory_path, exist_ok=True)
    cache_key = "{inode}_{size}_{mtime_ns}".format(
        inode=source_stat.st_ino,
        size=source_stat.st_size,
        mtime_ns=source_stat.st_mtime_ns)

    return os.path.join(
        trim_cache_directory_path,
        "{cache_key}.vob".format(cache_key=cache_key))


def _materialize_trimmed_vob_input_filepath(input_filepath, mpeg_pack_start_byte_offset):
    """Write a cache copy of input_filepath with leading zero padding removed."""

    trimmed_vob_filepath = _build_trimmed_vob_cache_filepath(input_filepath)

    if os.path.isfile(trimmed_vob_filepath):
        return trimmed_vob_filepath

    dd_command_arguments = [
        "dd",
        "if={input_filepath}".format(input_filepath=input_filepath),
        "bs={block_size}".format(block_size=mpeg_pack_start_byte_offset),
        "skip=1",
        "of={trimmed_vob_filepath}".format(trimmed_vob_filepath=trimmed_vob_filepath),
        "status=none",
    ]

    vobsub.adapter.subprocess_run.run_command_checked(
        dd_command_arguments,
        error_detail="dd failed while trimming VOB leading padding")

    if not os.path.isfile(trimmed_vob_filepath):
        raise RuntimeError(
            "dd did not create trimmed VOB file: {trimmed_vob_filepath}".format(
                trimmed_vob_filepath=trimmed_vob_filepath))

    return trimmed_vob_filepath


def resolve_ffmpeg_input_filepath(input_filepath):
    """Return a filepath ffmpeg/ffprobe can open for input_filepath."""

    mpeg_pack_start_byte_offset = find_mpeg_pack_start_byte_offset(input_filepath)

    if mpeg_pack_start_byte_offset == 0:
        return input_filepath

    return _materialize_trimmed_vob_input_filepath(
        input_filepath,
        mpeg_pack_start_byte_offset)


def _raise_subprocess_command_error(
        *,
        error_detail,
        command_arguments,
        exit_code,
        stderr_text):
    """Raise SubprocessCommandError with command output."""

    if stderr_text == "":
        stderr_text = "(no stderr)"

    raise vobsub.adapter.subprocess_run.SubprocessCommandError(
        "{error_detail}\ncommand: {command}\nexit code: {exit_code}"
        "\nstderr:\n{stderr}".format(
            error_detail=error_detail,
            command=" ".join(command_arguments),
            exit_code=exit_code,
            stderr=stderr_text))


def run_command_checked_with_vob_input(
        command_arguments_before_input,
        input_filepath,
        command_arguments_after_input,
        *,
        error_detail):
    """Run ffmpeg/ffprobe on a VOB file, skipping leading zero padding when needed."""

    ffmpeg_input_filepath = resolve_ffmpeg_input_filepath(input_filepath)
    command_arguments = list(command_arguments_before_input)
    command_arguments.extend(["-i", ffmpeg_input_filepath])
    command_arguments.extend(command_arguments_after_input)

    return vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail=error_detail)
