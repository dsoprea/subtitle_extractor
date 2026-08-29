import re


_ASS_OVERRIDE_TAG_PATTERN = re.compile(r"\{[^}]*\}")


def _format_srt_timestamp(total_seconds):
    """Format seconds as SubRip HH:MM:SS,mmm."""

    if total_seconds < 0:
        total_seconds = 0

    total_milliseconds = int(round(total_seconds * 1000.0))
    hours = total_milliseconds // 3600000
    remainder = total_milliseconds % 3600000
    minutes = remainder // 60000
    remainder = remainder % 60000
    seconds = remainder // 1000
    milliseconds = remainder % 1000

    return "{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}".format(
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        milliseconds=milliseconds)


def _strip_ass_override_tags(dialogue_text):
    """Remove ASS override blocks from dialogue text."""

    stripped_text = _ASS_OVERRIDE_TAG_PATTERN.sub("", dialogue_text)

    return stripped_text.strip()


def _parse_ass_timestamp_to_seconds(ass_timestamp):
    """Parse ASS H:MM:SS.cc timestamp to seconds."""

    timestamp_parts = ass_timestamp.split(":")
    if len(timestamp_parts) != 3:
        raise ValueError(
            "invalid ASS timestamp: {ass_timestamp}".format(
                ass_timestamp=ass_timestamp))

    hours = int(timestamp_parts[0])
    minutes = int(timestamp_parts[1])
    seconds_part = timestamp_parts[2]

    if "." in seconds_part:
        seconds_text, centiseconds_text = seconds_part.split(".", 1)
        seconds = int(seconds_text)
        centiseconds = int(centiseconds_text)
    else:
        seconds = int(seconds_part)
        centiseconds = 0

    return hours * 3600.0 + minutes * 60.0 + seconds + centiseconds / 100.0


def _convert_ass_timestamp_to_srt(ass_timestamp):
    """Convert one ASS timestamp to SubRip format."""

    total_seconds = _parse_ass_timestamp_to_seconds(ass_timestamp)

    return _format_srt_timestamp(total_seconds)


def convert_ass_file_to_srt(ass_filepath, output_srt_filepath):
    """Convert a simple ASS subtitle file to SubRip."""

    cue_records = []
    cue_index = 1

    with open(ass_filepath, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.startswith("Dialogue:"):
                continue

            parts = line.split(",", 9)
            if len(parts) < 10:
                raise ValueError(
                    "ASS Dialogue line has too few fields: {line}".format(
                        line=line.strip()))

            start_timestamp = _convert_ass_timestamp_to_srt(parts[1].strip())
            end_timestamp = _convert_ass_timestamp_to_srt(parts[2].strip())
            dialogue_text = _strip_ass_override_tags(parts[9].strip())
            dialogue_text = dialogue_text.replace("\\N", "\n")

            if dialogue_text == "":
                continue

            cue_records.append(
                {
                    "index": cue_index,
                    "start": start_timestamp,
                    "end": end_timestamp,
                    "text": dialogue_text,
                })
            cue_index = cue_index + 1

    write_srt_cues(output_srt_filepath, cue_records)


def write_srt_cues(output_srt_filepath, cue_records):
    """Write cue_records to a SubRip file."""

    output_lines = []

    for cue_record in cue_records:
        output_lines.append(str(cue_record["index"]))
        output_lines.append(
            "{start} --> {end}".format(
                start=cue_record["start"],
                end=cue_record["end"]))
        output_lines.append(cue_record["text"])
        output_lines.append("")

    with open(output_srt_filepath, "w", encoding="utf-8") as handle:
        if len(output_lines) == 0:
            handle.write("")
        else:
            handle.write("\n".join(output_lines))
            handle.write("\n")
