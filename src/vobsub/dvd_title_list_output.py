import json
import sys

import tabulate


def _format_length_label(length_seconds):
    """Return HH:MM:SS length label for one DVD title."""

    total_centiseconds = int(round(length_seconds * 100))
    hours = total_centiseconds // 360000
    remaining_centiseconds = total_centiseconds - hours * 360000
    minutes = remaining_centiseconds // 6000
    remaining_centiseconds = remaining_centiseconds - minutes * 6000
    seconds = remaining_centiseconds // 100
    centiseconds = remaining_centiseconds - seconds * 100

    return "{hours:02d}:{minutes:02d}:{seconds:02d}.{centiseconds:03d}".format(
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        centiseconds=centiseconds)


def _format_boolean_flag(value):
    """Return yes/no for a boolean table cell."""

    if value:
        return "yes"

    return "no"


def _format_resolution_label(dvd_title_record):
    """Return WxH resolution label for one DVD title."""

    video_width = dvd_title_record.video_width
    video_height = dvd_title_record.video_height

    if video_width is None or video_height is None:
        return ""

    return "{width}x{height}".format(
        width=video_width,
        height=video_height)


def _format_definition_label(dvd_title_record):
    """Return broadcast-format definition label (NTSC/PAL) for one DVD title."""

    return dvd_title_record.video_format


def write_dvd_list_titles_table_to_stdout(dvd_title_records):
    """Print DVD title records with duration, chapters, definition, and main feature."""

    table_rows = []

    for dvd_title_record in dvd_title_records:
        table_rows.append([
            dvd_title_record.title_number,
            _format_length_label(dvd_title_record.length_seconds),
            dvd_title_record.chapter_count,
            _format_resolution_label(dvd_title_record),
            _format_definition_label(dvd_title_record),
            _format_boolean_flag(dvd_title_record.is_longest_track),
        ])

    output_text = tabulate.tabulate(
        table_rows,
        headers=[
            "title_number",
            "duration",
            "chapters",
            "resolution",
            "definition",
            "main_feature",
        ],
        tablefmt="simple")

    sys.stdout.write(output_text)
    sys.stdout.write("\n\n")
    sys.stdout.write(
        "Main feature: The title with the longest duration\n")
    sys.stdout.write("\n")


def write_dvd_list_titles_table_to_stderr(dvd_title_records):
    """Print DVD title records for operator selection prompts on stderr."""

    table_rows = []

    for dvd_title_record in dvd_title_records:
        table_rows.append([
            dvd_title_record.title_number,
            _format_length_label(dvd_title_record.length_seconds),
            dvd_title_record.chapter_count,
            _format_resolution_label(dvd_title_record),
            _format_definition_label(dvd_title_record),
            _format_boolean_flag(dvd_title_record.is_longest_track),
        ])

    output_text = tabulate.tabulate(
        table_rows,
        headers=[
            "title_number",
            "duration",
            "chapters",
            "resolution",
            "definition",
            "main_feature",
        ],
        tablefmt="simple")

    sys.stderr.write(output_text)
    sys.stderr.write("\n\n")
    sys.stderr.write(
        "Main feature: The title with the longest duration\n")
    sys.stderr.write("\n")


def _build_dvd_list_titles_json_record(dvd_title_record):
    """Return one list_titles row as a JSON-serializable dict."""

    return {
        "title_number": dvd_title_record.title_number,
        "duration": _format_length_label(dvd_title_record.length_seconds),
        "chapters": dvd_title_record.chapter_count,
        "resolution": _format_resolution_label(dvd_title_record),
        "definition": _format_definition_label(dvd_title_record),
        "main_feature": dvd_title_record.is_longest_track,
    }


def write_dvd_list_titles_json_to_stdout(dvd_title_records):
    """Print DVD title records as a JSON array."""

    json_records = []

    for dvd_title_record in dvd_title_records:
        json_records.append(_build_dvd_list_titles_json_record(dvd_title_record))

    output_text = json.dumps(json_records, indent=2, ensure_ascii=False)
    sys.stdout.write(output_text)
    sys.stdout.write("\n")
