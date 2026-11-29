import argparse
import shutil
import sys
import tempfile

import vobsub.config.disc_input
import vobsub.config.entrypoint.extract
import vobsub.config.entrypoint.vob_subtitle_extractor
import vobsub.disc_input
import vobsub.disc_interactive_select
import vobsub.extract_subtitle
import vobsub.srt_timing


EXTRACT_DOCKER_HOST_OUTPUT_EPILOG = """
Docker and host output
----------------------
SubRip (default) or JSON Lines (--jsonl) is written to stdout, not to a file
argument. Inside a container, redirect stdout to a path on a bind-mounted
directory so the subtitles file appears on the host, for example:

  docker run --rm \\
    -v /path/to/disc:/path/to/disc:ro \\
    -v /path/to/out:/out \\
    IMAGE \\
    extract /path/to/disc 1 0 > /out/movie.srt

From the host, script/run.sh extract DISC_ROOT TITLE_NUMBER TRACK_NUMBER
OUTPUT_SRT_FILEPATH does this redirect for you and bind-mounts disc_root at
the same absolute path. When TITLE_NUMBER or TRACK_NUMBER is NULL, run.sh uses
docker run -i (not -t) and writes SubRip inside the container to a bind-mounted
OUTPUT_SRT_FILEPATH so menus on stderr and prompts on stdin stay visible.

Per-VOB SRT files (--output-path) are written under OUTPUT_PATH/per_vob inside
the container. That directory must also be on a bind mount, for example
-v /path/to/out:/out and --output-path /out. script/run.sh maps a host directory
to /tmp/output when you pass --output-path HOST_DIR (per-VOB files land in
HOST_DIR/per_vob).
"""


def build_argument_parser():
    """Build argparse for vob_subtitle_extractor extract."""

    interactive_sentinel = (
        vobsub.config.entrypoint.extract.INTERACTIVE_NUMBER_SENTINEL)

    parser = argparse.ArgumentParser(
        prog="{prog_name} extract".format(
            prog_name=vobsub.config.entrypoint.vob_subtitle_extractor.PROG_NAME),
        description=(
            "Extract one subtitle track; write SubRip or JSON Lines to stdout"),
        epilog=EXTRACT_DOCKER_HOST_OUTPUT_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter)

    parser.add_argument(
        "disc_root",
        help="DVD/Blu-ray rip directory or disc image filepath")
    parser.add_argument(
        "title_number",
        help=(
            "DVD title number or Blu-ray playlist index (see list_titles); "
            "pass {sentinel} to choose interactively").format(
            sentinel=interactive_sentinel))
    parser.add_argument(
        "track_number",
        help=(
            "Subtitle-only track number from list_subtitles (0-based); pass "
            "{sentinel} to list tracks and choose interactively").format(
            sentinel=interactive_sentinel))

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
        metavar="OUTPUT_PATH",
        help=(
            "Write per-VOB shifted SRT files under OUTPUT_PATH/per_vob; in "
            "Docker, OUTPUT_PATH must be on a bind-mounted directory"))
    parser.add_argument(
        "--jsonl",
        action="store_true",
        help="Write extracted cues as JSON Lines to stdout instead of SubRip text")

    return parser


def _parse_positive_integer_argument(argument_text, argument_name):
    """Parse a non-NULL positional as a positive integer."""

    try:
        parsed_integer = int(argument_text)
    except ValueError as error:
        raise ValueError(
            "{argument_name} must be an integer or {sentinel}".format(
                argument_name=argument_name,
                sentinel=vobsub.config.entrypoint.extract.INTERACTIVE_NUMBER_SENTINEL)) from error

    if parsed_integer < 1:
        raise ValueError(
            "{argument_name} must be >= 1, not {parsed_integer}".format(
                argument_name=argument_name,
                parsed_integer=parsed_integer))

    return parsed_integer


def _resolve_title_number(disc_root, title_number_argument):
    """Resolve title_number from a numeric string or NULL sentinel."""

    if vobsub.disc_interactive_select.is_interactive_number_sentinel(
            title_number_argument):
        return vobsub.disc_interactive_select.prompt_for_dvd_title_number(
            disc_root)

    return _parse_positive_integer_argument(
        title_number_argument,
        "title_number")


def _parse_non_negative_integer_argument(argument_text, argument_name):
    """Parse a non-NULL positional as a non-negative integer."""

    if vobsub.disc_interactive_select.is_interactive_number_sentinel(
            argument_text):
        raise ValueError(
            "{argument_name} NULL must be resolved before parsing".format(
                argument_name=argument_name))

    try:
        parsed_integer = int(argument_text)
    except ValueError as error:
        raise ValueError(
            "{argument_name} must be an integer or {sentinel}".format(
                argument_name=argument_name,
                sentinel=vobsub.config.entrypoint.extract.INTERACTIVE_NUMBER_SENTINEL)) from error

    if parsed_integer < 0:
        raise ValueError(
            "{argument_name} must be >= 0, not {parsed_integer}".format(
                argument_name=argument_name,
                parsed_integer=parsed_integer))

    return parsed_integer


def _resolve_track_number(disc_root, title_number, track_number_argument):
    """Resolve track_number from a non-negative integer string or NULL sentinel."""

    if vobsub.disc_interactive_select.is_interactive_number_sentinel(
            track_number_argument):
        return vobsub.disc_interactive_select.prompt_for_subtitle_track_number(
            disc_root,
            title_number)

    return _parse_non_negative_integer_argument(
        track_number_argument,
        "track_number")


def _write_selected_dvd_title_to_stderr(disc_kind, title_number):
    """Write the selected DVD title number to stderr."""

    if disc_kind != vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
        return

    sys.stderr.write(
        "DVD title {title_number}\n".format(
            title_number=title_number))


def _write_selected_track_number_to_stderr(track_number):
    """Write the selected subtitle track number to stderr."""

    sys.stderr.write(
        "subtitle track {track_number}\n".format(
            track_number=track_number))


def main(argv=None):
    """Extract one subtitle track and write SubRip or JSON Lines to stdout."""

    parser = build_argument_parser()
    if argv is None:
        arguments = parser.parse_args()
    else:
        arguments = parser.parse_args(argv)

    title_number = _resolve_title_number(
        arguments.disc_root,
        arguments.title_number)
    track_number = _resolve_track_number(
        arguments.disc_root,
        title_number,
        arguments.track_number)

    disc_kind = vobsub.disc_input.detect_disc_kind(arguments.disc_root)
    vobsub.disc_input.resolve_dvd_title_number(
        arguments.disc_root,
        title_number,
        disc_kind)

    _write_selected_dvd_title_to_stderr(disc_kind, title_number)
    _write_selected_track_number_to_stderr(track_number)

    work_directory_path = tempfile.mkdtemp(
        prefix="vobsub_extract_",
        dir=tempfile.gettempdir())

    try:
        output_srt_filepath = vobsub.extract_subtitle.extract_subtitle_track(
            arguments.disc_root,
            title_number,
            work_directory_path,
            track_number,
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