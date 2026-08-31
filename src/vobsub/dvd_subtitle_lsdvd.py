import json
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

_CHAPTER_LENGTH_PATTERN = re.compile(
    r"^\s*Chapter:\s+\d+,\s+Length:\s+(\d+):(\d+):(\d+)\.(\d+)")

_TRAILING_STUB_CHAPTER_MAX_SECONDS = 2.0


_TITLE_SUMMARY_LINE_PATTERN = re.compile(
    r"^Title:\s+(\d+),\s+Length:\s+(\d+):(\d+):(\d+)\.(\d+)\s+"
    r"Chapters:\s+(\d+).*Subpictures:\s+(\d+)")
_LONGEST_TRACK_PATTERN = re.compile(
    r"^Longest track:\s+(\d+)")
_VTS_VIDEO_LINE_PATTERN = re.compile(
    r"^\s*VTS:\s+\d+,\s+TTN:\s+\d+,\s+FPS:\s+[\d.]+,\s+"
    r"Format:\s+(\w+),\s+Aspect ratio:\s+[^,]+,\s+"
    r"Width:\s+(\d+),\s+Height:\s+(\d+),")


class DvdChapterRecord:
    """One DVD chapter entry from lsdvd title extended output."""

    def __init__(self, chapter_number, length_seconds, start_offset_seconds):
        self.chapter_number = chapter_number
        self.length_seconds = length_seconds
        self.start_offset_seconds = start_offset_seconds


class DvdTitleRecord:
    """One DVD title entry from lsdvd disc summary."""

    def __init__(
            self,
            title_number,
            length_seconds,
            chapter_count,
            subpicture_count,
            is_longest_track,
            video_width=None,
            video_height=None,
            video_format=None):
        self.title_number = title_number
        self.length_seconds = length_seconds
        self.chapter_count = chapter_count
        self.subpicture_count = subpicture_count
        self.is_longest_track = is_longest_track
        self.video_width = video_width
        self.video_height = video_height
        self.video_format = video_format


def ensure_lsdvd_available():
    """Raise FileNotFoundError when lsdvd is not on PATH."""

    vobsub.adapter.subprocess_run.ensure_command_available(LSDVD_COMMAND)


def run_lsdvd_disc(disc_root):
    """Return stdout from lsdvd disc_root."""

    ensure_lsdvd_available()

    command_arguments = [
        LSDVD_COMMAND,
        disc_root,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="lsdvd failed")

    return completed.stdout


def run_lsdvd_all_titles_extended(disc_root):
    """Return stdout from lsdvd -x disc_root (all titles, human-readable)."""

    ensure_lsdvd_available()

    command_arguments = [
        LSDVD_COMMAND,
        "-x",
        disc_root,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="lsdvd failed")

    return completed.stdout


def run_lsdvd_disc_extended_json(disc_root):
    """Return parsed JSON from lsdvd -x -Oj disc_root."""

    ensure_lsdvd_available()

    command_arguments = [
        LSDVD_COMMAND,
        "-x",
        "-Oj",
        disc_root,
    ]

    completed = vobsub.adapter.subprocess_run.run_command_checked(
        command_arguments,
        error_detail="lsdvd failed")

    return json.loads(completed.stdout)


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


def parse_longest_dvd_title_number(lsdvd_output):
    """Return longest DVD title number from lsdvd disc summary, or None."""

    for line in lsdvd_output.splitlines():
        match = _LONGEST_TRACK_PATTERN.match(line.strip())
        if match is None:
            continue

        return int(match.group(1))

    return None


def parse_dvd_title_records(lsdvd_output):
    """Parse lsdvd disc summary (and optional -x VTS lines) into DVD title records."""

    longest_dvd_title_number = parse_longest_dvd_title_number(lsdvd_output)
    dvd_title_records = []

    for line in lsdvd_output.splitlines():
        title_match = _TITLE_SUMMARY_LINE_PATTERN.match(line.strip())
        if title_match is not None:
            title_number = int(title_match.group(1))
            hours = int(title_match.group(2))
            minutes = int(title_match.group(3))
            seconds = int(title_match.group(4))
            milliseconds_text = title_match.group(5)
            chapter_count = int(title_match.group(6))
            subpicture_count = int(title_match.group(7))
            length_seconds = _parse_duration_fields_to_seconds(
                hours,
                minutes,
                seconds,
                milliseconds_text)
            is_longest_track = title_number == longest_dvd_title_number

            dvd_title_records.append(
                DvdTitleRecord(
                    title_number=title_number,
                    length_seconds=length_seconds,
                    chapter_count=chapter_count,
                    subpicture_count=subpicture_count,
                    is_longest_track=is_longest_track))
            continue

        video_match = _VTS_VIDEO_LINE_PATTERN.match(line)
        if video_match is None or len(dvd_title_records) == 0:
            continue

        current_dvd_title_record = dvd_title_records[-1]
        current_dvd_title_record.video_format = video_match.group(1)
        current_dvd_title_record.video_width = int(video_match.group(2))
        current_dvd_title_record.video_height = int(video_match.group(3))

    return dvd_title_records


def parse_dvd_title_records_from_lsdvd_json(lsdvd_json):
    """Parse lsdvd -x -Oj JSON into DVD title records."""

    longest_dvd_title_number = lsdvd_json["longest_track"]
    dvd_title_records = []

    for track_json in lsdvd_json["track"]:
        title_number = track_json["ix"]
        chapter_records = track_json.get("chapter", [])
        subpicture_records = track_json.get("subp", [])

        dvd_title_records.append(
            DvdTitleRecord(
                title_number=title_number,
                length_seconds=float(track_json["length"]),
                chapter_count=len(chapter_records),
                subpicture_count=len(subpicture_records),
                is_longest_track=title_number == longest_dvd_title_number,
                video_width=track_json["width"],
                video_height=track_json["height"],
                video_format=track_json["format"]))

    return dvd_title_records


def get_dvd_title_records(disc_root):
    """Return DVD title records from lsdvd -x disc output."""

    lsdvd_output = run_lsdvd_all_titles_extended(disc_root)

    return parse_dvd_title_records(lsdvd_output)


def parse_title_length_seconds(lsdvd_output):
    """Parse lsdvd title length into seconds."""

    for line in lsdvd_output.splitlines():
        match = _TITLE_LENGTH_PATTERN.search(line)
        if match is None:
            continue

        hours = int(match.group(1))
        minutes = int(match.group(2))
        seconds = int(match.group(3))
        milliseconds_text = match.group(4)

        return _parse_duration_fields_to_seconds(
            hours,
            minutes,
            seconds,
            milliseconds_text)

    raise RuntimeError("lsdvd output did not include a title length")


def get_title_length_seconds(disc_root, title_number):
    """Return DVD title length in seconds from lsdvd."""

    lsdvd_output = run_lsdvd_title(disc_root, title_number)

    return parse_title_length_seconds(lsdvd_output)


def _parse_duration_fields_to_seconds(
        hours_text,
        minutes_text,
        seconds_text,
        milliseconds_text):
    """Return one lsdvd HH:MM:SS.mmm duration as seconds."""

    return (
        int(hours_text) * 3600
        + int(minutes_text) * 60
        + int(seconds_text)
        + int(milliseconds_text) / 1000.0)


def parse_chapter_lengths_seconds_from_lsdvd_output(lsdvd_output):
    """Return chapter lengths in seconds from lsdvd -t -x text output."""

    chapter_lengths_seconds = []

    for line in lsdvd_output.splitlines():
        match = _CHAPTER_LENGTH_PATTERN.match(line)
        if match is None:
            continue

        chapter_lengths_seconds.append(
            _parse_duration_fields_to_seconds(
                match.group(1),
                match.group(2),
                match.group(3),
                match.group(4)))

    return chapter_lengths_seconds


def build_dvd_chapter_records_from_lsdvd_output(lsdvd_output):
    """Parse lsdvd -t -x output into DVD chapter records."""

    chapter_lengths_seconds = parse_chapter_lengths_seconds_from_lsdvd_output(
        lsdvd_output)
    dvd_chapter_records = []
    chapter_number = 1
    start_offset_seconds = 0.0

    for length_seconds in chapter_lengths_seconds:
        dvd_chapter_records.append(
            DvdChapterRecord(
                chapter_number=chapter_number,
                length_seconds=length_seconds,
                start_offset_seconds=start_offset_seconds))
        start_offset_seconds = start_offset_seconds + length_seconds
        chapter_number = chapter_number + 1

    return dvd_chapter_records


def get_dvd_chapter_records(disc_root, title_number):
    """Return DVD chapter records for one title from lsdvd."""

    lsdvd_output = run_lsdvd_extended(disc_root, title_number)

    return build_dvd_chapter_records_from_lsdvd_output(lsdvd_output)


def compute_dvd_feature_subtitle_end_seconds(
        chapter_lengths_seconds,
        title_length_seconds):
    """Return main-feature subtitle end time, trimming credits and post-title tails."""

    chapter_lengths = list(chapter_lengths_seconds)
    stripped_trailing_stub_chapter = False

    while (
            len(chapter_lengths) > 0
            and chapter_lengths[-1] <= _TRAILING_STUB_CHAPTER_MAX_SECONDS):
        chapter_lengths.pop()
        stripped_trailing_stub_chapter = True

    if stripped_trailing_stub_chapter and len(chapter_lengths) > 1:
        chapter_lengths.pop()

    if len(chapter_lengths) == 0:
        return title_length_seconds

    feature_subtitle_end_seconds = sum(chapter_lengths)

    if (
            feature_subtitle_end_seconds <= 0.0
            or feature_subtitle_end_seconds > title_length_seconds):
        return title_length_seconds

    return feature_subtitle_end_seconds


def get_dvd_feature_subtitle_end_seconds(disc_root, title_number):
    """Return lsdvd-based end time for main-feature subtitle cues on one DVD title."""

    lsdvd_output = run_lsdvd_extended(disc_root, title_number)
    title_length_seconds = parse_title_length_seconds(lsdvd_output)
    chapter_lengths_seconds = parse_chapter_lengths_seconds_from_lsdvd_output(
        lsdvd_output)

    return compute_dvd_feature_subtitle_end_seconds(
        chapter_lengths_seconds,
        title_length_seconds)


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
            dvd_stream_id=dvd_stream_id,
            dvd_content_label=content_label.strip())
        subtitle_stream_records.append(subtitle_stream_record)
        track_index = track_index + 1

    return subtitle_stream_records


def build_subtitle_stream_records_from_lsdvd(disc_root, title_number):
    """Run lsdvd for one title and return subtitle stream records."""

    lsdvd_output = run_lsdvd_extended(disc_root, title_number)

    return build_subtitle_stream_records_from_lsdvd_output(lsdvd_output)
