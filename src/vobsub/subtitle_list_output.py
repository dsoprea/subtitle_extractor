import sys

import tabulate

import vobsub.extract_subtitle
import vobsub.subtitle_stream


def _format_boolean_flag(value):
    """Return yes/no for a boolean table cell."""

    if value:
        return "yes"

    return "no"


def write_subtitle_stream_table_to_stdout(subtitle_stream_records):
    """Print subtitle stream records as a tabulate table."""

    table_rows = []

    for subtitle_stream_record in subtitle_stream_records:
        table_rows.append([
            subtitle_stream_record.track_index,
            subtitle_stream_record.language,
            subtitle_stream_record.codec_id,
            subtitle_stream_record.codec,
            subtitle_stream_record.track_name,
            _format_boolean_flag(subtitle_stream_record.forced_track),
            _format_boolean_flag(subtitle_stream_record.default_track),
        ])

    output_text = tabulate.tabulate(
        table_rows,
        headers=[
            "track_index",
            "language",
            "codec_id",
            "codec",
            "name",
            "forced",
            "default",
        ])

    sys.stdout.write(output_text)
    sys.stdout.write("\n\n")
