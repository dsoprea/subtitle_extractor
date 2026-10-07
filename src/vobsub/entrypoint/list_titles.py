import argparse

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.disc_title_list
import vobsub.dvd_title_list_output


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor list_titles."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} list_titles".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="List DVD titles or Blu-ray playlists with duration, chapters, "
        "resolution, and definition")

    parser.add_argument(
        "disc_root",
        help="DVD/Blu-ray rip directory or disc image filepath")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Write JSON to stdout instead of a table")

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

    if arguments.json:
        vobsub.dvd_title_list_output.write_dvd_list_titles_json_to_stdout(
            disc_title_records)
    else:
        vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout(
            disc_title_records)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
