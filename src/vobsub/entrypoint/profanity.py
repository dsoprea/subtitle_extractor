import argparse
import json
import os
import sys

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.config.subtitle_profanity
import vobsub.srt_timing
import vobsub.subtitle_profanity


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor profanity."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} profanity".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="Detect profanity in a scrubbed SubRip file")

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")
    parser.add_argument(
        "--output-path",
        help="Write profanity cue records to OUTPUT_PATH/profanity.jsonl")

    return parser


def main(argv=None):
    """Detect profanity in one scrubbed SubRip file."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    cue_records = vobsub.srt_timing.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)
    word_counts_by_profanity_word = \
        vobsub.subtitle_profanity.build_profanity_word_counts_from_cue_records(
            cue_records)
    profanity_cue_records = \
        vobsub.subtitle_profanity.build_profanity_cue_records_from_cue_records(
            cue_records)

    if arguments.output_path is not None:
        os.makedirs(arguments.output_path, exist_ok=True)
        profanity_jsonl_filepath = os.path.join(
            arguments.output_path,
            vobsub.config.subtitle_profanity.PROFANITY_JSONL_FILENAME)
        jsonl_text = vobsub.subtitle_profanity.format_profanity_cue_records_jsonl(
            profanity_cue_records)

        with open(profanity_jsonl_filepath, "w", encoding="utf-8") as handle:
            handle.write(jsonl_text)

    json_text = json.dumps(
        word_counts_by_profanity_word,
        ensure_ascii=False,
        indent=2,
        sort_keys=True)
    sys.stdout.write(json_text)
    sys.stdout.write("\n\n")
    sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
