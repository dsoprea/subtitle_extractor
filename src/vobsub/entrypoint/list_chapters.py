import argparse
import sys

import vobsub.config.disc_input
import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.disc_input
import vobsub.dvd_chapter_list_output
import vobsub.dvd_subtitle_lsdvd


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor list_chapters."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} list_chapters".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="List DVD chapters with length for one title")

    parser.add_argument(
        "disc_root",
        help="DVD rip directory or disc image filepath")
    parser.add_argument(
        "title_number",
        type=int,
        help="DVD title number (see list_titles)")
    parser.add_argument(
        "--jsonl",
        action="store_true",
        help="Write JSON Lines to stdout instead of a table")

    return parser


def _write_selected_dvd_title_to_stderr(disc_kind, title_number):
    """Write the selected DVD title number to stderr."""

    if disc_kind != vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
        return

    sys.stderr.write(
        "DVD title {title_number}\n".format(
            title_number=title_number))


def main(argv=None):
    """List DVD chapters for disc_root and title_number."""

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
            "list_chapters requires a DVD folder or ISO, not {disc_kind}".format(
                disc_kind=disc_kind))

    vobsub.disc_input.resolve_dvd_title_number(
        arguments.disc_root,
        arguments.title_number,
        disc_kind)

    _write_selected_dvd_title_to_stderr(disc_kind, arguments.title_number)

    dvd_chapter_records = vobsub.dvd_subtitle_lsdvd.get_dvd_chapter_records(
        arguments.disc_root,
        arguments.title_number)

    if arguments.jsonl:
        vobsub.dvd_chapter_list_output.write_dvd_chapter_jsonl_to_stdout(
            dvd_chapter_records)
    else:
        vobsub.dvd_chapter_list_output.write_dvd_chapter_table_to_stdout(
            dvd_chapter_records)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
