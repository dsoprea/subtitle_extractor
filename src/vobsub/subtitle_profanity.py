import functools
import json
import re

import tabulate

import vobsub.cli_progress
import vobsub.config.subtitle_profanity


_WORD_TOKEN_PATTERN = re.compile(r"[\w']+")


def _load_profanity_checker():
    """Return a Profanity checker with the default wordlist loaded."""

    try:
        import better_profanity
    except ImportError as error:
        raise ImportError(
            "better-profanity is required for profanity; "
            "install with pip install -e \".[profanity]\"") from error

    profanity_checker = better_profanity.Profanity()
    profanity_checker.load_censor_words()

    return profanity_checker


def _load_canonical_profanity_words(profanity_checker):
    """Return canonical profanity words from the checker default wordlist file."""

    import better_profanity.utils

    canonical_words = list(
        better_profanity.utils.read_wordlist(
            profanity_checker._default_wordlist_filename))

    return canonical_words


def _tokenize_text(text):
    """Return word tokens from subtitle text."""

    return _WORD_TOKEN_PATTERN.findall(text)


def _resolve_canonical_profanity_word(token_text, profanity_checker):
    """Map one token to its canonical profanity word when the checker recognizes it."""

    normalized_token = token_text.lower()

    for varying_string in profanity_checker.CENSOR_WORDSET:
        if varying_string == normalized_token:
            return str(varying_string)

    return None


def find_profanity_words_in_text(text, profanity_checker, canonical_words):
    """Return canonical profanity words found in text, including repeated hits."""

    _ = canonical_words
    profanity_words_found = []

    for token_text in _tokenize_text(text):
        if not profanity_checker.contains_profanity(token_text):
            continue

        canonical_word = _resolve_canonical_profanity_word(
            token_text,
            profanity_checker)

        if canonical_word is not None:
            profanity_words_found.append(canonical_word)

    return profanity_words_found


@functools.cache
def _get_default_profanity_context():
    """Return the default profanity checker and canonical word list."""

    profanity_checker = _load_profanity_checker()
    canonical_words = _load_canonical_profanity_words(profanity_checker)

    return profanity_checker, canonical_words


def scan_profanity_from_cue_records(cue_records, show_progress=False):
    """Scan cues once; return word counts and per-cue profanity records."""

    profanity_checker, canonical_words = _get_default_profanity_context()
    word_counts_by_profanity_word = {}
    profanity_cue_records = []
    progress_bar = None

    # Progress is optional so unit tests can scan without a stderr bar.
    if show_progress and len(cue_records) > 0:
        progress_bar = vobsub.cli_progress.StderrProgressBar(len(cue_records))

    try:
        for cue_record in cue_records:
            profanity_words_in_cue = find_profanity_words_in_text(
                cue_record["text"],
                profanity_checker,
                canonical_words)

            for profanity_word in profanity_words_in_cue:
                try:
                    word_counts_by_profanity_word[profanity_word] = \
                        word_counts_by_profanity_word[profanity_word] + 1
                except KeyError:
                    word_counts_by_profanity_word[profanity_word] = 1

            if len(profanity_words_in_cue) > 0:
                unique_profanity_words = sorted(set(profanity_words_in_cue))
                profanity_cue_records.append({
                    "cue_number": cue_record["cue_number"],
                    "start_seconds": cue_record["start_second_absolute"],
                    "stop_seconds": cue_record["stop_second_absolute"],
                    "words": unique_profanity_words,
                })

            if progress_bar is not None:
                progress_bar.advance(
                    "cue {cue_number}".format(
                        cue_number=cue_record["cue_number"]))

    finally:

        if progress_bar is not None:
            progress_bar.finish()

    return word_counts_by_profanity_word, profanity_cue_records


def build_profanity_word_counts_from_cue_records(cue_records, show_progress=False):
    """Return a dict mapping each profane word to its total count across all cues."""

    word_counts_by_profanity_word, _profanity_cue_records = \
        scan_profanity_from_cue_records(
            cue_records,
            show_progress=show_progress)

    return word_counts_by_profanity_word


def build_profanity_cue_records_from_cue_records(cue_records, show_progress=False):
    """Return per-cue profanity records for cues that contain profanity."""

    _word_counts_by_profanity_word, profanity_cue_records = \
        scan_profanity_from_cue_records(
            cue_records,
            show_progress=show_progress)

    return profanity_cue_records


def format_offset_label(offset_seconds):
    """Return HH:MM:SS.mmm label for one playback offset in seconds."""

    total_milliseconds = int(round(offset_seconds * 1000))
    hours = total_milliseconds // 3600000
    remaining_milliseconds = total_milliseconds - hours * 3600000
    minutes = remaining_milliseconds // 60000
    remaining_milliseconds = remaining_milliseconds - minutes * 60000
    seconds = remaining_milliseconds // 1000
    milliseconds = remaining_milliseconds - seconds * 1000

    return "{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}".format(
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        milliseconds=milliseconds)


def format_profanity_cue_records_table(profanity_cue_records):
    """Return a tabulate table of profanity cues sorted by start offset."""

    # Sort by playback start so earlier cues appear first.
    sorted_profanity_cue_records = sorted(
        profanity_cue_records,
        key=lambda profanity_cue_record: profanity_cue_record["start_seconds"])

    table_rows = []

    for profanity_cue_record in sorted_profanity_cue_records:
        table_rows.append([
            profanity_cue_record["cue_number"],
            format_offset_label(profanity_cue_record["start_seconds"]),
            format_offset_label(profanity_cue_record["stop_seconds"]),
            ", ".join(profanity_cue_record["words"]),
        ])

    return tabulate.tabulate(
        table_rows,
        headers=[
            "Cue",
            "Time Offset",
            "Stop",
            "Words",
        ])


def format_profanity_cue_records_jsonl(profanity_cue_records):
    """Return JSON Lines text for profanity cue records."""

    output_lines = []

    for profanity_cue_record in profanity_cue_records:
        output_lines.append(json.dumps(profanity_cue_record, ensure_ascii=False))

    if len(output_lines) == 0:
        return ""

    return "\n".join(output_lines) + "\n"
