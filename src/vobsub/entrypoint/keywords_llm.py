import argparse
import json
import sys

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.srt_timing
import vobsub.subtitle_keywords_llm
import vobsub.subtitle_tags


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor keywords_llm."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} keywords_llm".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description=(
            "Extract tags, themes, dislike reasons, and children-"
            "appropriateness notes from a scrubbed SubRip file via an LLM"))

    parser.add_argument(
        "srt_filepath",
        help="Scrubbed SubRip filepath")

    return parser


def main(argv=None):
    """Extract LLM keyword metadata from one scrubbed SubRip file."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    # Load cues, build contiguous dialogue, then ask the configured LLM.
    cue_records = vobsub.srt_timing.load_srt_cue_records_from_filepath(
        arguments.srt_filepath)
    document_text = vobsub.subtitle_tags.build_document_text_from_cue_records(
        cue_records)
    response_record = \
        vobsub.subtitle_keywords_llm.extract_keywords_llm_from_document_text(
            document_text)

    json_text = json.dumps(
        response_record,
        ensure_ascii=False,
        indent=2,
        sort_keys=True)
    sys.stdout.write(json_text)
    sys.stdout.write("\n\n")
    sys.stdout.flush()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
