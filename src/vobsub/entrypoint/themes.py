import argparse
import json
import os
import sys

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.config.subtitle_tags
import vobsub.config.subtitle_themes
import vobsub.srt_timing
import vobsub.subtitle_tags
import vobsub.subtitle_themes


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor themes."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} themes".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="Extract recurring 2-word theme phrases from a scrubbed SubRip file")

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    parser.add_argument(
        "--top",
        type=int,
        default=vobsub.config.subtitle_themes.DEFAULT_TOP_N,
        help="Maximum theme phrases to return (default: {default_top_n})".format(
            default_top_n=vobsub.config.subtitle_themes.DEFAULT_TOP_N))
    parser.add_argument(
        "--json",
        action="store_true",
        help="Write JSON array of theme and score objects to stdout")
    parser.add_argument(
        "--output-path",
        help="Write contiguous dialogue body to OUTPUT_PATH/plain.txt")

    return parser


def main(argv=None):
    """Extract theme keyphrases from one scrubbed SubRip file."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    cue_records = vobsub.srt_timing.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)
    document_text = vobsub.subtitle_tags.build_document_text_from_cue_records(
        cue_records)

    if arguments.output_path is not None:
        os.makedirs(arguments.output_path, exist_ok=True)
        plain_txt_filepath = os.path.join(
            arguments.output_path,
            vobsub.config.subtitle_tags.PLAIN_TXT_FILENAME)

        with open(plain_txt_filepath, "w", encoding="utf-8") as handle:
            handle.write(document_text)

    theme_score_pairs = vobsub.subtitle_themes.extract_themes_from_cue_records(
        cue_records,
        top_n=arguments.top)

    if arguments.json:
        theme_records = []

        for theme_text, theme_score in theme_score_pairs:
            theme_records.append({
                "theme": theme_text,
                "score": theme_score,
            })

        json_text = json.dumps(theme_records, ensure_ascii=False, indent=2)
        sys.stdout.write(json_text)
        sys.stdout.write("\n\n")
    else:
        for theme_text, _theme_score in theme_score_pairs:
            sys.stdout.write("{theme_text}\n".format(theme_text=theme_text))

        sys.stdout.write("\n")

    sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
