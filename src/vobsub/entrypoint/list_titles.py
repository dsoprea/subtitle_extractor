import argparse

import vobsub.config.disc_input
import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.disc_input
import vobsub.dvd_subtitle_lsdvd
import vobsub.dvd_title_list_output


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor list_titles."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} list_titles".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="List DVD titles with duration, chapters, resolution, and definition")

    parser.add_argument(
        "disc_root",
        help="DVD rip directory or disc image filepath")

    return parser


def main(argv=None):
    """List DVD titles for disc_root."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    disc_kind = vobsub.disc_input.detect_disc_kind(arguments.disc_root)

    if disc_kind not in (
            vobsub.config.disc_input.DISC_KIND_DVD_FOLDER,
            vobsub.config.disc_input.DISC_KIND_DVD_ISO):
        raise ValueError(
            "list_titles requires a DVD folder or ISO, not {disc_kind}".format(
                disc_kind=disc_kind))

    dvd_title_records = vobsub.dvd_subtitle_lsdvd.get_dvd_title_records(
        arguments.disc_root)
    vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout(
        dvd_title_records)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
