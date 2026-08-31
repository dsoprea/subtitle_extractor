import json
import sys

import tabulate


def _format_length_label(length_seconds):
    """Return HH:MM:SS.mmm length label for one DVD chapter."""

    total_milliseconds = int(round(length_seconds * 1000))
    hours = total_milliseconds // 3600000
    remaining_milliseconds = total_milliseconds - hours * 3600000
    minutes = remaining_milliseconds // 60000
    remaining_milliseconds = remaining_milliseconds - minutes * 60000
    seconds = remaining_milliseconds // 1000
    milliseconds = remaining_milliseconds - seconds * 1000

    return "{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}".format(
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        milliseconds=milliseconds)


def write_dvd_chapter_table_to_stdout(dvd_chapter_records):
    """Print DVD chapter records as a tabulate table."""

    table_rows = []

    for dvd_chapter_record in dvd_chapter_records:
        table_rows.append([
            dvd_chapter_record.chapter_number,
            _format_length_label(dvd_chapter_record.length_seconds),
            _format_length_label(dvd_chapter_record.start_offset_seconds),
        ])

    output_text = tabulate.tabulate(
        table_rows,
        headers=[
            "Chapter",
            "Length",
            "Time Offset",
        ])

    sys.stdout.write(output_text)
    sys.stdout.write("\n\n")


def _build_dvd_chapter_jsonl_record(dvd_chapter_record):
    """Return one list_chapters row as a JSON-serializable dict."""

    return {
        "chapter_number": dvd_chapter_record.chapter_number,
        "time_offset_seconds": dvd_chapter_record.start_offset_seconds,
        "time_offset": _format_length_label(dvd_chapter_record.start_offset_seconds),
        "length_seconds": dvd_chapter_record.length_seconds,
        "length": _format_length_label(dvd_chapter_record.length_seconds),
    }


def write_dvd_chapter_jsonl_to_stdout(dvd_chapter_records):
    """Print DVD chapter records as JSON Lines."""

    output_lines = []

    for dvd_chapter_record in dvd_chapter_records:
        output_lines.append(
            json.dumps(
                _build_dvd_chapter_jsonl_record(dvd_chapter_record),
                ensure_ascii=False))

    if len(output_lines) == 0:
        return

    sys.stdout.write("\n".join(output_lines))
    sys.stdout.write("\n")
