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
    parser.add_argument(
        "--table",
        action="store_true",
        help="Print profane cues as a table sorted by time offset")

    return parser


def main(argv=None):
    """Detect profanity in one scrubbed SubRip file."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    # Load cues, then scan once with a stderr tqdm bar for word totals and hits.
    cue_records = vobsub.srt_timing.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)
    word_counts_by_profanity_word, profanity_cue_records = \
        vobsub.subtitle_profanity.scan_profanity_from_cue_records(
            cue_records,
            show_progress=True)

    # Optional JSONL side output for downstream tooling.
    if arguments.output_path is not None:
        os.makedirs(arguments.output_path, exist_ok=True)
        profanity_jsonl_filepath = os.path.join(
            arguments.output_path,
            vobsub.config.subtitle_profanity.PROFANITY_JSONL_FILENAME)
        jsonl_text = vobsub.subtitle_profanity.format_profanity_cue_records_jsonl(
            profanity_cue_records)

        with open(profanity_jsonl_filepath, "w", encoding="utf-8") as handle:
            handle.write(jsonl_text)

    # Table mode lists each profane cue by offset; default is word-count JSON.
    if arguments.table:
        table_text = vobsub.subtitle_profanity.format_profanity_cue_records_table(
            profanity_cue_records)
        sys.stdout.write(table_text)
        sys.stdout.write("\n\n")
        sys.stdout.flush()

        return 0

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
