import re

import vobsub.adapter.subprocess_run
import vobsub.config.subtitle_stream
import vobsub.subtitle_stream


LSDVD_COMMAND = "lsdvd"

_SUBTITLE_LINE_PATTERN = re.compile(
    r"^\s*Subtitle:\s+(\d+),\s+Language:\s+(\w+)\s+-\s+([^,]+),\s+"
    r"Content:\s+([^,]+),\s+Stream id:\s+(0x[0-9a-fA-F]+),")

_TITLE_LENGTH_PATTERN = re.compile(
    r"Length:\s+(\d+):(\d+):(\d+)\.(\d+)")


def ensure_lsdvd_available():
    """Raise FileNotFoundError when lsdvd is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(LSDVD_COMMAND)


def run_lsdvd_extended(disc_root, title_number):
    """Return stdout from lsdvd -t title_number -x disc_root."""

    ensure_lsdvd_available()

    command_arguments = [
        LSDVD_COMMAND,
        "-t",
        str(title_number),
        "-x",
        disc_root,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="lsdvd failed")

    return completed.stdout


def run_lsdvd_title(disc_root, title_number):
    """Return stdout from lsdvd -t title_number disc_root."""

    ensure_lsdvd_available()

    command_arguments = [
        LSDVD_COMMAND,
        "-t",
        str(title_number),
        disc_root,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="lsdvd failed")

    return completed.stdout


def parse_title_length_seconds(lsdvd_output):
    """Parse lsdvd title length into seconds."""

    for line in lsdvd_output.splitlines():
        match = _TITLE_LENGTH_PATTERN.search(line)
        if match is None:
            continue

        hours = int(match.group(1))
        minutes = int(match.group(2))
        seconds = int(match.group(3))
        centiseconds = int(match.group(4))

        return (
            hours * 3600
            + minutes * 60
            + seconds
            + centiseconds / 100.0)

    raise RuntimeError("lsdvd output did not include a title length")


def get_title_length_seconds(disc_root, title_number):
    """Return DVD title length in seconds from lsdvd."""

    lsdvd_output = run_lsdvd_title(disc_root, title_number)

    return parse_title_length_seconds(lsdvd_output)


def _parse_dvd_stream_id_hex(dvd_stream_id_hex):
    """Return integer DVD stream id from a 0xNN hex string."""

    return int(dvd_stream_id_hex, 16)


def _build_track_name(content_label, language_name):
    """Return a display name for one DVD subtitle stream."""

    content_label = content_label.strip()
    language_name = language_name.strip()

    if content_label == "" or content_label == "Undefined":
        return language_name

    return "{language_name} ({content_label})".format(
        language_name=language_name,
        content_label=content_label)


def build_subtitle_stream_records_from_lsdvd_output(lsdvd_output):
    """Parse lsdvd -x output into subtitle stream records."""

    subtitle_stream_records = []
    track_index = 0

    for line in lsdvd_output.splitlines():
        match = _SUBTITLE_LINE_PATTERN.match(line)
        if match is None:
            continue

        _lsdvd_subtitle_number_text = match.group(1)
        language = match.group(2)
        language_name = match.group(3)
        content_label = match.group(4)
        dvd_stream_id_hex = match.group(5)
        dvd_stream_id = _parse_dvd_stream_id_hex(dvd_stream_id_hex)

        subtitle_stream_record = vobsub.subtitle_stream.SubtitleStreamRecord(
            track_index=track_index,
            mkvmerge_track_id=0,
            language=language,
            codec="VobSub",
            codec_id=vobsub.config.subtitle_stream.CODEC_ID_S_VOBSUB,
            codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB,
            track_name=_build_track_name(content_label, language_name),
            forced_track=False,
            default_track=False,
            dvd_stream_id=dvd_stream_id)
        subtitle_stream_records.append(subtitle_stream_record)
        track_index = track_index + 1

    return subtitle_stream_records


def build_subtitle_stream_records_from_lsdvd(disc_root, title_number):
    """Run lsdvd for one title and return subtitle stream records."""

    lsdvd_output = run_lsdvd_extended(disc_root, title_number)

    return build_subtitle_stream_records_from_lsdvd_output(lsdvd_output)
