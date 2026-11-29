import json
import sys

import tabulate

import vobsub.config.subtitle_stream
import vobsub.subtitle_stream


def _format_boolean_flag(value):
    """Return yes/no for a boolean table cell."""

    if value:
        return "yes"

    return "no"


def _format_dvd_content_label(dvd_content_label):
    """Return lsdvd Content label for table/JSON output."""

    if dvd_content_label is None:
        return ""

    return dvd_content_label


def _format_subtitle_payload_kind(codec_kind):
    """Return text or bitmap for one subtitle codec kind."""

    if codec_kind in (
            vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8,
            vobsub.config.subtitle_stream.CODEC_KIND_TEXT_ASS):
        return "text"

    if codec_kind in (
            vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB,
            vobsub.config.subtitle_stream.CODEC_KIND_PGS):
        return "bitmap"

    return "unknown"


def _build_dvd_content_size_rank(dvd_content_label):
    """Return sortable size rank for one DVD subtitle content label."""

    if dvd_content_label == vobsub.config.subtitle_stream.DVD_CONTENT_LABEL_LARGE:
        return 2

    if dvd_content_label == vobsub.config.subtitle_stream.DVD_CONTENT_LABEL_NORMAL:
        return 1

    return 0


def _build_largest_track_index_set(subtitle_stream_records):
    """Return track indexes marked largest within each language group."""

    subtitle_stream_records_by_language = {}

    for subtitle_stream_record in subtitle_stream_records:
        language = subtitle_stream_record.language
        if language not in subtitle_stream_records_by_language:
            subtitle_stream_records_by_language[language] = []

        subtitle_stream_records_by_language[language].append(subtitle_stream_record)

    largest_track_index_set = set()

    for language_records in subtitle_stream_records_by_language.values():
        winning_subtitle_stream_record = max(
            language_records,
            key=lambda subtitle_stream_record: (
                _build_dvd_content_size_rank(subtitle_stream_record.dvd_content_label),
                subtitle_stream_record.default_track,
                -subtitle_stream_record.track_index))
        largest_track_index_set.add(winning_subtitle_stream_record.track_index)

    return largest_track_index_set


def _build_subtitle_stream_table_rows(
        subtitle_stream_records,
        largest_track_index_set):
    """Return tabulate rows for subtitle stream records."""

    table_rows = []

    for subtitle_stream_record in subtitle_stream_records:
        table_rows.append([
            subtitle_stream_record.track_index,
            subtitle_stream_record.language,
            _format_subtitle_payload_kind(subtitle_stream_record.codec_kind),
            _format_boolean_flag(
                subtitle_stream_record.track_index in largest_track_index_set),
            subtitle_stream_record.codec_id,
            subtitle_stream_record.codec,
            _format_dvd_content_label(subtitle_stream_record.dvd_content_label),
            subtitle_stream_record.track_name,
            _format_boolean_flag(subtitle_stream_record.forced_track),
            _format_boolean_flag(subtitle_stream_record.default_track),
        ])

    return table_rows


def _format_subtitle_stream_table(subtitle_stream_records):
    """Return tabulate text for subtitle stream records."""

    largest_track_index_set = _build_largest_track_index_set(subtitle_stream_records)
    table_rows = _build_subtitle_stream_table_rows(
        subtitle_stream_records,
        largest_track_index_set)

    return tabulate.tabulate(
        table_rows,
        headers=[
            "track_number",
            "language",
            "kind",
            "largest",
            "codec_id",
            "codec",
            "content",
            "name",
            "forced",
            "default",
        ],
        tablefmt="simple")


def write_subtitle_stream_table_to_stdout(subtitle_stream_records):
    """Print subtitle stream records as a tabulate table."""

    output_text = _format_subtitle_stream_table(subtitle_stream_records)

    sys.stdout.write(output_text)
    sys.stdout.write("\n\n")


def write_subtitle_stream_table_to_stderr(subtitle_stream_records):
    """Print subtitle stream records for operator selection prompts on stderr."""

    output_text = _format_subtitle_stream_table(subtitle_stream_records)

    sys.stderr.write(output_text)
    sys.stderr.write("\n\n")


def _build_subtitle_stream_json_record(
        subtitle_stream_record,
        largest_track_index_set):
    """Return one list_subtitles row as a JSON-serializable dict."""

    return {
        "track_number": subtitle_stream_record.track_index,
        "language": subtitle_stream_record.language,
        "kind": _format_subtitle_payload_kind(subtitle_stream_record.codec_kind),
        "largest": subtitle_stream_record.track_index in largest_track_index_set,
        "codec_id": subtitle_stream_record.codec_id,
        "codec": subtitle_stream_record.codec,
        "content": _format_dvd_content_label(subtitle_stream_record.dvd_content_label),
        "name": subtitle_stream_record.track_name,
        "forced": subtitle_stream_record.forced_track,
        "default": subtitle_stream_record.default_track,
    }


def write_subtitle_stream_json_to_stdout(subtitle_stream_records):
    """Print subtitle stream records as a JSON array."""

    largest_track_index_set = _build_largest_track_index_set(subtitle_stream_records)
    json_records = []

    for subtitle_stream_record in subtitle_stream_records:
        json_records.append(
            _build_subtitle_stream_json_record(
                subtitle_stream_record,
                largest_track_index_set))

    output_text = json.dumps(json_records, indent=2, ensure_ascii=False)
    sys.stdout.write(output_text)
    sys.stdout.write("\n")
