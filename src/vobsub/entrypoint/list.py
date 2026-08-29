import argparse
import sys

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.extract_subtitle
import vobsub.subtitle_list_output


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor list."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} list".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="List subtitle tracks on a DVD/Blu-ray rip or ISO")

    parser.add_argument(
        "disc_root",
        help="DVD/Blu-ray rip directory or disc image filepath")

    return parser


def main(argv=None):
    """List subtitle tracks for disc_root."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    subtitle_stream_records, _disc_input = vobsub.extract_subtitle.load_subtitle_stream_records(
        arguments.disc_root)

    vobsub.subtitle_list_output.write_subtitle_stream_table_to_stdout(
        subtitle_stream_records)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
