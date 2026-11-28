from unittest import mock

import better_profanity

import vobsub.subtitle_profanity


def _build_test_profanity_context():
    """Return a profanity checker and canonical words for unit tests."""

    profanity_checker = better_profanity.Profanity(words=["damn", "hell"])
    canonical_words = ["damn", "hell"]

    return profanity_checker, canonical_words


def test_find_profanity_words_in_text_returns_canonical_words_with_multiplicity():
    """find_profanity_words_in_text counts repeated profane tokens."""

    profanity_checker, canonical_words = _build_test_profanity_context()
    profanity_words = vobsub.subtitle_profanity.find_profanity_words_in_text(
        "What the damn hell, damn it.",
        profanity_checker,
        canonical_words)

    assert profanity_words == ["damn", "hell", "damn"]


def test_find_profanity_words_in_text_returns_empty_list_for_clean_text():
    """find_profanity_words_in_text returns no hits when text is clean."""

    profanity_checker, canonical_words = _build_test_profanity_context()
    profanity_words = vobsub.subtitle_profanity.find_profanity_words_in_text(
        "Hello there.",
        profanity_checker,
        canonical_words)

    assert profanity_words == []


@mock.patch("vobsub.subtitle_profanity._get_default_profanity_context")
def test_build_profanity_word_counts_from_cue_records_aggregates_counts(
        mock_get_default_profanity_context):
    """build_profanity_word_counts_from_cue_records sums counts across cues."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 3.0,
            "stop_second_absolute": 4.0,
            "text": "Damn again.",
        },
        {
            "cue_number": 3,
            "start_second_absolute": 5.0,
            "stop_second_absolute": 6.0,
            "text": "Clean line.",
        },
    ]

    word_counts_by_profanity_word = \
        vobsub.subtitle_profanity.build_profanity_word_counts_from_cue_records(
            cue_records)

    assert word_counts_by_profanity_word == {
        "damn": 2,
        "hell": 1,
    }


@mock.patch("vobsub.subtitle_profanity._get_default_profanity_context")
def test_build_profanity_cue_records_from_cue_records_omits_clean_cues(
        mock_get_default_profanity_context):
    """build_profanity_cue_records_from_cue_records keeps only profane cues."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 3.0,
            "stop_second_absolute": 4.0,
            "text": "Clean line.",
        },
    ]

    profanity_cue_records = \
        vobsub.subtitle_profanity.build_profanity_cue_records_from_cue_records(
            cue_records)

    assert profanity_cue_records == [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn", "hell"],
    }]


@mock.patch("vobsub.subtitle_profanity._get_default_profanity_context")
def test_build_profanity_word_counts_from_cue_records_returns_empty_dict_for_clean_input(
        mock_get_default_profanity_context):
    """build_profanity_word_counts_from_cue_records returns {} when no profanity."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "Hello there.",
        },
    ]

    word_counts_by_profanity_word = \
        vobsub.subtitle_profanity.build_profanity_word_counts_from_cue_records(
            cue_records)

    assert word_counts_by_profanity_word == {}


@mock.patch("vobsub.subtitle_profanity._get_default_profanity_context")
@mock.patch("vobsub.cli_progress.StderrProgressBar")
def test_scan_profanity_from_cue_records_advances_progress_bar_per_cue(
        mock_stderr_progress_bar_class,
        mock_get_default_profanity_context):
    """scan_profanity_from_cue_records advances tqdm once per cue when enabled."""

    mock_get_default_profanity_context.return_value = _build_test_profanity_context()
    progress_bar = mock.Mock()
    mock_stderr_progress_bar_class.return_value = progress_bar
    cue_records = [
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "text": "What the damn hell.",
        },
        {
            "cue_number": 2,
            "start_second_absolute": 3.0,
            "stop_second_absolute": 4.0,
            "text": "Clean line.",
        },
    ]

    word_counts_by_profanity_word, profanity_cue_records = \
        vobsub.subtitle_profanity.scan_profanity_from_cue_records(
            cue_records,
            show_progress=True)

    assert word_counts_by_profanity_word == {
        "damn": 1,
        "hell": 1,
    }
    assert profanity_cue_records == [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn", "hell"],
    }]
    mock_stderr_progress_bar_class.assert_called_once_with(2)
    assert progress_bar.advance.call_args_list == [
        mock.call("cue 1"),
        mock.call("cue 2"),
    ]
    progress_bar.finish.assert_called_once_with()


def test_format_offset_label_formats_hours_minutes_seconds_milliseconds():
    """format_offset_label returns HH:MM:SS.mmm for playback offsets."""

    offset_label = vobsub.subtitle_profanity.format_offset_label(780.667)

    assert offset_label == "00:13:00.667"


def test_format_profanity_cue_records_table_sorts_by_start_offset():
    """format_profanity_cue_records_table sorts rows by start_seconds."""

    table_text = vobsub.subtitle_profanity.format_profanity_cue_records_table([
        {
            "cue_number": 2,
            "start_seconds": 780.667,
            "stop_seconds": 782.0,
            "words": ["hell"],
        },
        {
            "cue_number": 1,
            "start_seconds": 1.5,
            "stop_seconds": 2.25,
            "words": ["damn", "hell"],
        },
    ])

    assert "Cue" in table_text
    assert "Time Offset" in table_text
    assert "Stop" in table_text
    assert "Words" in table_text
    assert "00:00:01.500" in table_text
    assert "00:00:02.250" in table_text
    assert "00:13:00.667" in table_text
    assert "damn, hell" in table_text
    assert table_text.index("00:00:01.500") < table_text.index("00:13:00.667")


def test_format_profanity_cue_records_jsonl_returns_empty_string_for_no_records():
    """format_profanity_cue_records_jsonl returns an empty string for no records."""

    jsonl_text = vobsub.subtitle_profanity.format_profanity_cue_records_jsonl([])

    assert jsonl_text == ""


def test_format_profanity_cue_records_jsonl_writes_one_json_object_per_line():
    """format_profanity_cue_records_jsonl writes JSON Lines with a trailing newline."""

    jsonl_text = vobsub.subtitle_profanity.format_profanity_cue_records_jsonl([
        {
            "cue_number": 1,
            "start_seconds": 1.0,
            "stop_seconds": 2.0,
            "words": ["damn"],
        },
    ])

    assert jsonl_text == (
        '{"cue_number": 1, "start_seconds": 1.0, "stop_seconds": 2.0, '
        '"words": ["damn"]}\n')
