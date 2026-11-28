import argparse
import sys

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.entrypoint.extract
import vobsub.entrypoint.keywords_llm
import vobsub.entrypoint.list_chapters
import vobsub.entrypoint.list_subtitles
import vobsub.entrypoint.list_titles
import vobsub.entrypoint.profanity
import vobsub.entrypoint.tags
import vobsub.entrypoint.themes
import vobsub.entrypoint.titles


def build_subcommand_mains_by_name():
    """Map vob_subtitle_extractor subcommand names to entrypoint main callables."""

    return {
        vobsub.config.entrypoint.vob_subtitle_extractor.TITLES_SUBCOMMAND: (
            vobsub.entrypoint.titles.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.LIST_TITLES_SUBCOMMAND: (
            vobsub.entrypoint.list_titles.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.LIST_CHAPTERS_SUBCOMMAND: (
            vobsub.entrypoint.list_chapters.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.LIST_SUBTITLES_SUBCOMMAND: (
            vobsub.entrypoint.list_subtitles.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.EXTRACT_SUBCOMMAND: (
            vobsub.entrypoint.extract.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.TAGS_SUBCOMMAND: (
            vobsub.entrypoint.tags.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.THEMES_SUBCOMMAND: (
            vobsub.entrypoint.themes.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.KEYWORDS_LLM_SUBCOMMAND: (
            vobsub.entrypoint.keywords_llm.main),
        vobsub.config.entrypoint.vob_subtitle_extractor.PROFANITY_SUBCOMMAND: (
            vobsub.entrypoint.profanity.main),
    }

def build_argument_parser():
    """Build the argparse parser for the vob_subtitle_extractor console script."""

    parser = argparse.ArgumentParser(
        prog=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME,
        description="Extract subtitle tracks from DVD/Blu-ray rips and ISO images")
    subparsers = parser.add_subparsers(
        dest="subcommand",
        required=True)

    for subcommand_name in vobsub.config.entrypoint.vob_subtitle_extractor.SUBCOMMAND_NAMES:
        subparsers.add_parser(
            subcommand_name,
            help=subcommand_name)

    return parser


def main(argv=None):
    """Dispatch to a named subcommand, forwarding remaining argv."""

    if argv is None:
        argv = sys.argv[1:]

    parser = build_argument_parser()

    if len(argv) == 0:
        parser.parse_args(argv)

    subcommand_name = argv[0]
    parser.parse_args([subcommand_name])
    remaining_argv = argv[1:]

    subcommand_mains_by_name = build_subcommand_mains_by_name()
    subcommand_main = subcommand_mains_by_name[subcommand_name]
    exit_code = subcommand_main(remaining_argv)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
