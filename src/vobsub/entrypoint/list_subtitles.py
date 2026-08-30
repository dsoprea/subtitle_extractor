import argparse
import sys

import vobsub.config.disc_input
import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.extract_subtitle
import vobsub.subtitle_list_output


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor list_subtitles."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} list_subtitles".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="List subtitle tracks on a DVD/Blu-ray rip or ISO")

    parser.add_argument(
        "disc_root",
        help="DVD/Blu-ray rip directory or disc image filepath")
    parser.add_argument(
        "title_number",
        type=int,
        help="DVD title number or Blu-ray playlist index (see list_titles)")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Write JSON to stdout instead of a table")

    return parser


def _write_selected_dvd_title_to_stderr(disc_input):
    """Write the selected DVD title number to stderr."""

    if disc_input.disc_kind != vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
        return

    sys.stderr.write(
        "DVD title {title_number}\n".format(
            title_number=disc_input.title_number))


def main(argv=None):
    """List subtitle tracks for disc_root."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    subtitle_stream_records, disc_input = vobsub.extract_subtitle.load_subtitle_stream_records(
        arguments.disc_root,
        arguments.title_number)

    _write_selected_dvd_title_to_stderr(disc_input)

    if arguments.json:
        vobsub.subtitle_list_output.write_subtitle_stream_json_to_stdout(
            subtitle_stream_records)
    else:
        vobsub.subtitle_list_output.write_subtitle_stream_table_to_stdout(
            subtitle_stream_records)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
