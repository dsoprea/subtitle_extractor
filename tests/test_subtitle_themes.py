from unittest import mock

import vobsub.subtitle_themes


def test_is_valid_theme_phrase_rejects_speaker_label_tokens():
    """_is_valid_theme_phrase rejects phrases containing speaker label tokens."""

    cue_records = [
        {"text": "DON: Leave the money."},
    ]

    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "don money",
        {"don"},
        cue_records) is False
    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "financial fraud",
        set(),
        cue_records) is True


def test_is_valid_theme_phrase_rejects_title_case_names():
    """_is_valid_theme_phrase rejects phrases that appear as title-cased names."""

    cue_records = [
        {"text": "Christian Wolff left town."},
    ]

    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "christian wolff",
        set(),
        cue_records) is False
    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "task force",
        set(),
        cue_records) is True


def test_is_valid_theme_phrase_rejects_unigrams_and_dialogue_fragments():
    """_is_valid_theme_phrase requires 2-word alpha phrases and blocks filler."""

    cue_records = []

    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "money",
        set(),
        cue_records) is False
    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "one two three four",
        set(),
        cue_records) is False
    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "money laundering",
        set(),
        cue_records) is True
    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "makes sense",
        set(),
        cue_records) is False
    assert vobsub.subtitle_themes._is_valid_theme_phrase(
        "the company",
        set(),
        cue_records) is False


def test_drop_subsumed_phrases_removes_shorter_overlapping_phrases():
    """_drop_subsumed_phrases keeps the higher-scoring longer phrase."""

    phrase_score_pairs = [
        ("comprised long hours", 0.5),
        ("comprised long", 0.4),
        ("financial fraud", 0.9),
    ]

    deduped_phrase_score_pairs = vobsub.subtitle_themes._drop_subsumed_phrases(
        phrase_score_pairs)
    deduped_phrase_texts = [
        phrase_text for phrase_text, phrase_score in deduped_phrase_score_pairs]

    assert "financial fraud" in deduped_phrase_texts
    assert "comprised long hours" in deduped_phrase_texts
    assert "comprised long" not in deduped_phrase_texts


def test_build_tag_adjacent_phrase_score_pairs_scores_recurring_phrases():
    """_build_tag_adjacent_phrase_score_pairs ranks recurring tag-adjacent bigrams."""

    tagging_cue_texts = [
        "financial fraud investigation",
        "more financial fraud",
        "money laundering case",
        "another financial fraud",
        "money laundering again",
    ]
    tag_score_by_text = {
        "financial": 0.5,
        "fraud": 0.4,
        "money": 0.3,
        "laundering": 0.3,
    }

    phrase_score_pairs = \
        vobsub.subtitle_themes._build_tag_adjacent_phrase_score_pairs(
            tagging_cue_texts,
            tag_score_by_text,
            set(),
            [])

    phrase_texts = [phrase_text for phrase_text, phrase_score in phrase_score_pairs]

    assert phrase_texts[0] == "financial fraud"
    assert "money laundering" in phrase_texts


@mock.patch("vobsub.subtitle_themes._build_tag_score_by_text")
def test_extract_themes_from_cue_records_returns_ranked_phrases(
        mock_build_tag_score_by_text):
    """extract_themes_from_cue_records returns ranked tag-adjacent theme phrases."""

    mock_build_tag_score_by_text.return_value = {
        "financial": 0.5,
        "fraud": 0.4,
        "money": 0.3,
        "laundering": 0.3,
    }

    cue_records = [
        {"text": "financial fraud investigation"},
        {"text": "more financial fraud"},
        {"text": "money laundering case"},
        {"text": "another financial fraud"},
        {"text": "money laundering again"},
    ]

    theme_score_pairs = vobsub.subtitle_themes.extract_themes_from_cue_records(
        cue_records,
        top_n=2)

    theme_texts = [theme_text for theme_text, _theme_score in theme_score_pairs]

    assert theme_texts == ["financial fraud", "money laundering"]


def test_extract_themes_from_cue_records_returns_empty_for_no_cues():
    """extract_themes_from_cue_records returns an empty list for empty input."""

    theme_score_pairs = vobsub.subtitle_themes.extract_themes_from_cue_records(
        [],
        top_n=5)

    assert theme_score_pairs == []
