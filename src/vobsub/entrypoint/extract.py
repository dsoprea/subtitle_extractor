import argparse
import shutil
import sys
import tempfile

import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.extract_subtitle
import vobsub.srt_timing


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor extract."""

    parser = argparse.ArgumentParser(
        prog="{prog_name} extract".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description="Extract one subtitle track to stdout as SubRip or JSON Lines")

    parser.add_argument(
        "disc_root",
        help="DVD/Blu-ray rip directory or disc image filepath")
    parser.add_argument(
        "title_number",
        type=int,
        help="DVD title number or Blu-ray playlist index (see list_titles)")
    parser.add_argument(
        "track_index",
        type=int,
        help="Subtitle-only track index from list_subtitles (0-based)")

    parser.add_argument(
        "--keep-intermediate",
        action="store_true",
        help="Retain temp MKV and mkvextract payloads")
    parser.add_argument(
        "--ifo-filepath",
        help="DVD IFO filepath for VobSub palette (default: auto-discover)")
    parser.add_argument(
        "--tesseract-lang",
        help="Tesseract language code for subtile-ocr (default: derived from track language)")
    parser.add_argument(
        "--output-path",
        help="Write per-VOB shifted SRT files under OUTPUT_PATH/per_vob")
    parser.add_argument(
        "--jsonl",
        action="store_true",
        help="Write extracted cues as JSON Lines to stdout instead of SubRip text")

    return parser


def main(argv=None):
    """Extract one subtitle track and write SubRip or JSON Lines to stdout."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    work_directory_path = tempfile.mkdtemp(
        prefix="vobsub_extract_",
        dir=tempfile.gettempdir())

    try:
        output_srt_filepath = vobsub.extract_subtitle.extract_subtitle_track(
            arguments.disc_root,
            arguments.title_number,
            work_directory_path,
            arguments.track_index,
            keep_intermediate=arguments.keep_intermediate,
            ifo_filepath=arguments.ifo_filepath,
            tesseract_language=arguments.tesseract_lang,
            output_path=arguments.output_path)

        if arguments.jsonl:
            cue_records = vobsub.srt_timing.load_srt_cue_records_from_filepath(
                output_srt_filepath)
            jsonl_text = vobsub.srt_timing.format_srt_cue_records_jsonl(cue_records)
            sys.stdout.write(jsonl_text)
        else:
            with open(output_srt_filepath, encoding="utf-8") as handle:
                sys.stdout.write(handle.read())

        sys.stdout.flush()

        if arguments.keep_intermediate:
            sys.stderr.write(
                "retained intermediate files under {work_directory_path}\n".format(
                    work_directory_path=work_directory_path))
    finally:
        if not arguments.keep_intermediate:
            shutil.rmtree(work_directory_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
