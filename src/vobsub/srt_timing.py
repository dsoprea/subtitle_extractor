import json
import re

import vobsub.ass_to_srt


_SRT_TIMESTAMP_PATTERN = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})$")

_MAX_SRT_CONTINUOUS_GAP_SECONDS = 3600.0


def _parse_srt_timestamp_to_seconds(timestamp_text):
    """Parse one SubRip timestamp to seconds."""

    timestamp_parts = timestamp_text.split(":")
    if len(timestamp_parts) != 3:
        raise ValueError(
            "invalid SRT timestamp: {timestamp_text}".format(
                timestamp_text=timestamp_text))

    hours = int(timestamp_parts[0])
    minutes = int(timestamp_parts[1])
    seconds_text = timestamp_parts[2]
    seconds_parts = seconds_text.split(",")
    seconds = int(seconds_parts[0])
    milliseconds = int(seconds_parts[1])

    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0


def _parse_srt_timing_line_to_seconds(timing_line):
    """Parse one SubRip timing line to start and end seconds."""

    match = _SRT_TIMESTAMP_PATTERN.match(timing_line)
    if match is None:
        raise ValueError(
            "invalid SRT timing line: {timing_line}".format(
                timing_line=timing_line))

    start_timestamp_text = "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=int(match.group(1)),
        minutes=int(match.group(2)),
        seconds=int(match.group(3)),
        milliseconds=int(match.group(4)))
    end_timestamp_text = "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=int(match.group(5)),
        minutes=int(match.group(6)),
        seconds=int(match.group(7)),
        milliseconds=int(match.group(8)))

    start_seconds = _parse_srt_timestamp_to_seconds(start_timestamp_text)
    end_seconds = _parse_srt_timestamp_to_seconds(end_timestamp_text)

    return start_seconds, end_seconds


def _build_srt_cue_timing_fields(timing_line):
    """Return timing field dict for one SubRip timing line."""

    match = _SRT_TIMESTAMP_PATTERN.match(timing_line)
    if match is None:
        raise ValueError(
            "invalid SRT timing line: {timing_line}".format(
                timing_line=timing_line))

    start_timestamp = "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=int(match.group(1)),
        minutes=int(match.group(2)),
        seconds=int(match.group(3)),
        milliseconds=int(match.group(4)))
    stop_timestamp = "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=int(match.group(5)),
        minutes=int(match.group(6)),
        seconds=int(match.group(7)),
        milliseconds=int(match.group(8)))
    start_second = _parse_srt_timestamp_to_seconds(start_timestamp)
    stop_second = _parse_srt_timestamp_to_seconds(stop_timestamp)

    return {
        "start_second_absolute": start_second,
        "stop_second_absolute": stop_second,
        "start_timestamp": start_timestamp,
        "stop_timestamp": stop_timestamp,
    }


def _format_srt_timing_line(start_seconds, end_seconds):
    """Return one SubRip timing line for start and end seconds."""

    return "{start_timestamp} --> {end_timestamp}".format(
        start_timestamp=vobsub.ass_to_srt._format_srt_timestamp(start_seconds),
        end_timestamp=vobsub.ass_to_srt._format_srt_timestamp(end_seconds))


def _line_is_srt_cue_number(line):
    """Return True when line is a SubRip cue index."""

    return line.strip().isdigit()


def _line_is_srt_timing_line(line):
    """Return True when line is a SubRip timing line."""

    return _SRT_TIMESTAMP_PATTERN.match(line) is not None


def _lines_start_new_srt_cue(input_lines, line_index):
    """Return True when input_lines[line_index] begins a new SubRip cue."""

    if line_index + 1 >= len(input_lines):
        return False

    return (
        _line_is_srt_cue_number(input_lines[line_index])
        and _line_is_srt_timing_line(input_lines[line_index + 1]))


def _parse_srt_cue_records(input_lines):
    """Parse SubRip lines into cue records with timing and text lines."""

    cue_records = []
    line_index = 0
    line_count = len(input_lines)

    while line_index < line_count:
        while line_index < line_count and input_lines[line_index].strip() == "":
            line_index = line_index + 1

        if line_index >= line_count:
            break

        if not _lines_start_new_srt_cue(input_lines, line_index):
            line_index = line_index + 1
            continue

        cue_lines = [
            input_lines[line_index],
            input_lines[line_index + 1],
        ]
        line_index = line_index + 2

        while line_index < line_count:
            if input_lines[line_index].strip() == "":
                peek_index = line_index + 1

                while (
                        peek_index < line_count
                        and input_lines[peek_index].strip() == ""):
                    peek_index = peek_index + 1

                if peek_index >= line_count:
                    break

                if _lines_start_new_srt_cue(input_lines, peek_index):
                    break

                cue_lines.append(input_lines[line_index])
                line_index = line_index + 1
                continue

            if _lines_start_new_srt_cue(input_lines, line_index):
                break

            cue_lines.append(input_lines[line_index])
            line_index = line_index + 1

        cue_records.append(cue_lines)

    return cue_records


def load_srt_cue_records_from_filepath(srt_filepath):
    """Return cue dicts with cue number, timing fields, and text from one SRT file."""

    with open(srt_filepath, encoding="utf-8") as handle:
        input_lines = handle.read().splitlines()

    raw_cue_records = _parse_srt_cue_records(input_lines)
    cue_records = []

    for cue_lines in raw_cue_records:
        cue_number = int(cue_lines[0])
        timing_line = cue_lines[1]
        text_lines = cue_lines[2:]
        cue_record = {"cue_number": cue_number}
        cue_record.update(_build_srt_cue_timing_fields(timing_line))
        cue_record["text"] = "\n".join(text_lines)
        cue_records.append(cue_record)

    return cue_records


def format_srt_cue_records_jsonl(cue_records):
    """Return JSON Lines text for cue records."""

    output_lines = []

    for cue_record in cue_records:
        output_lines.append(json.dumps(cue_record, ensure_ascii=False))

    if len(output_lines) == 0:
        return ""

    return "\n".join(output_lines) + "\n"


def _build_srt_output_lines(cue_records):
    """Serialize cue records to SubRip lines with trailing blank line."""

    output_lines = []

    for cue_index, cue_lines in enumerate(cue_records, start=1):
        output_lines.append(str(cue_index))
        output_lines.append(cue_lines[1])
        output_lines.extend(cue_lines[2:])
        output_lines.append("")

    return output_lines


def repair_srt_timestamp_discontinuities(
        input_srt_filepath,
        output_srt_filepath,
        max_continuous_gap_seconds=_MAX_SRT_CONTINUOUS_GAP_SECONDS):
    """Collapse large forward PTS gaps within one VobSub OCR segment."""

    with open(input_srt_filepath, encoding="utf-8") as handle:
        input_lines = handle.read().splitlines()

    cue_records = _parse_srt_cue_records(input_lines)
    time_shift_seconds = 0.0
    previous_raw_end_seconds = None
    repaired_cue_records = []

    for cue_lines in cue_records:
        timing_line = cue_lines[1]
        start_seconds, end_seconds = _parse_srt_timing_line_to_seconds(timing_line)

        if previous_raw_end_seconds is not None:
            gap_seconds = start_seconds - previous_raw_end_seconds
            if gap_seconds > max_continuous_gap_seconds:
                time_shift_seconds = time_shift_seconds + gap_seconds

        repaired_start_seconds = start_seconds - time_shift_seconds
        repaired_end_seconds = end_seconds - time_shift_seconds
        repaired_timing_line = _format_srt_timing_line(
            repaired_start_seconds,
            repaired_end_seconds)
        repaired_cue_lines = [cue_lines[0], repaired_timing_line]
        repaired_cue_lines.extend(cue_lines[2:])
        repaired_cue_records.append(repaired_cue_lines)
        previous_raw_end_seconds = end_seconds

    output_lines = _build_srt_output_lines(repaired_cue_records)

    with open(output_srt_filepath, "w", encoding="utf-8") as handle:
        if len(output_lines) > 0:
            handle.write("\n".join(output_lines))
            handle.write("\n")


def shift_srt_file_timestamps(input_srt_filepath, offset_seconds, output_srt_filepath):
    """Write input SRT cues shifted forward by offset_seconds."""

    output_lines = []
    cue_lines = []

    with open(input_srt_filepath, encoding="utf-8") as handle:
        input_lines = handle.read().splitlines()

    for line in input_lines:
        if line.strip() == "":
            if len(cue_lines) > 0:
                output_lines.extend(cue_lines)
                output_lines.append("")
                cue_lines = []
            continue

        if len(cue_lines) == 1 and " --> " in line:
            start_seconds, end_seconds = _parse_srt_timing_line_to_seconds(line)
            cue_lines.append(
                _format_srt_timing_line(
                    start_seconds + offset_seconds,
                    end_seconds + offset_seconds))
            continue

        cue_lines.append(line)

    if len(cue_lines) > 0:
        output_lines.extend(cue_lines)
        output_lines.append("")

    with open(output_srt_filepath, "w", encoding="utf-8") as handle:
        if len(output_lines) > 0:
            handle.write("\n".join(output_lines))
            handle.write("\n")


def _load_cue_body_records(input_srt_filepath):
    """Return cue body records (start_seconds, end_seconds, body lines) from one SRT."""

    with open(input_srt_filepath, encoding="utf-8") as handle:
        input_lines = handle.read().splitlines()

    cue_records = _parse_srt_cue_records(input_lines)
    cue_body_records = []

    for cue_lines in cue_records:
        timing_line = cue_lines[1]
        start_seconds, end_seconds = _parse_srt_timing_line_to_seconds(timing_line)
        body_lines = [timing_line]
        body_lines.extend(cue_lines[2:])
        cue_body_records.append(
            (start_seconds, end_seconds, body_lines))

    return cue_body_records


def merge_srt_files(input_srt_filepaths, output_srt_filepath):
    """Merge SRT files with cues sorted by start time and renumbered indices."""

    merged_cue_body_records = []

    for input_srt_filepath in input_srt_filepaths:
        merged_cue_body_records.extend(_load_cue_body_records(input_srt_filepath))

    merged_cue_body_records.sort(
        key=lambda cue_body_record: cue_body_record[0])

    output_lines = []

    for cue_index, cue_body_record in enumerate(merged_cue_body_records, start=1):
        cue_lines = cue_body_record[2]
        output_lines.append(str(cue_index))
        output_lines.extend(cue_lines)
        output_lines.append("")

    with open(output_srt_filepath, "w", encoding="utf-8") as handle:
        if len(output_lines) > 0:
            handle.write("\n".join(output_lines))
            handle.write("\n")


def trim_srt_file_to_playback_end(
        input_srt_filepath,
        playback_end_seconds,
        output_srt_filepath):
    """Drop cues at or after playback_end_seconds and clip overlapping end times."""

    cue_body_records = _load_cue_body_records(input_srt_filepath)
    trimmed_cue_body_records = []

    for start_seconds, end_seconds, cue_lines in cue_body_records:
        if start_seconds >= playback_end_seconds:
            continue

        trimmed_end_seconds = min(end_seconds, playback_end_seconds)
        trimmed_timing_line = _format_srt_timing_line(
            start_seconds,
            trimmed_end_seconds)
        trimmed_cue_lines = [trimmed_timing_line]
        trimmed_cue_lines.extend(cue_lines[1:])
        trimmed_cue_body_records.append(
            (start_seconds, trimmed_end_seconds, trimmed_cue_lines))

    output_lines = []

    for cue_index, cue_body_record in enumerate(trimmed_cue_body_records, start=1):
        cue_lines = cue_body_record[2]
        output_lines.append(str(cue_index))
        output_lines.extend(cue_lines)
        output_lines.append("")

    with open(output_srt_filepath, "w", encoding="utf-8") as handle:
        if len(output_lines) > 0:
            handle.write("\n".join(output_lines))
            handle.write("\n")
