import argparse
import sys

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.disc_title_list
import vobsub.dvd_title_list_output


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor titles."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} titles".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="List DVD titles or Blu-ray playlists on a rip or ISO")

    parser.add_argument(
        "disc_root",
        help="DVD/Blu-ray rip directory or disc image filepath")

    return parser


def main(argv=None):
    """List DVD titles for disc_root."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    disc_title_records = vobsub.disc_title_list.load_disc_title_records(
        arguments.disc_root)
    vobsub.dvd_title_list_output.write_dvd_title_table_to_stdout(
        disc_title_records)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
