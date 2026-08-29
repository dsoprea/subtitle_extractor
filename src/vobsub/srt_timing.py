import re

import vobsub.ass_to_srt


_SRT_TIMESTAMP_PATTERN = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2}),(\d{3}) --> (\d{2}):(\d{2}):(\d{2}),(\d{3})$")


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


def _format_srt_timing_line(start_seconds, end_seconds):
    """Return one SubRip timing line for start and end seconds."""

    return "{start_timestamp} --> {end_timestamp}".format(
        start_timestamp=vobsub.ass_to_srt._format_srt_timestamp(start_seconds),
        end_timestamp=vobsub.ass_to_srt._format_srt_timestamp(end_seconds))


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


def merge_srt_files(input_srt_filepaths, output_srt_filepath):
    """Concatenate SRT files in order with renumbered cue indices."""

    output_lines = []
    cue_index = 1

    for input_srt_filepath in input_srt_filepaths:
        cue_lines = []

        with open(input_srt_filepath, encoding="utf-8") as handle:
            input_lines = handle.read().splitlines()

        for line in input_lines:
            if line.strip() == "":
                if len(cue_lines) > 0:
                    output_lines.append(str(cue_index))
                    output_lines.extend(cue_lines)
                    output_lines.append("")
                    cue_index = cue_index + 1
                    cue_lines = []
                continue

            if len(cue_lines) == 0 and line.isdigit():
                continue

            cue_lines.append(line)

        if len(cue_lines) > 0:
            output_lines.append(str(cue_index))
            output_lines.extend(cue_lines)
            output_lines.append("")
            cue_index = cue_index + 1

    with open(output_srt_filepath, "w", encoding="utf-8") as handle:
        if len(output_lines) > 0:
            handle.write("\n".join(output_lines))
            handle.write("\n")
