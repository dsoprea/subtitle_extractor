import builtins
from unittest import mock

import pytest

import vobsub.subtitle_tags


def test_normalize_cue_text_for_tagging_strips_speaker_and_sound_cues():
    """normalize_cue_text_for_tagging removes speaker labels and sound descriptions."""

    normalized_text = vobsub.subtitle_tags.normalize_cue_text_for_tagging(
        "DON: Wait! (HORN BLARING)")

    assert normalized_text == "Wait!"


def test_build_document_text_from_cue_records_joins_cue_text():
    """build_document_text_from_cue_records joins cue text with single newlines."""

    cue_records = [
        {"text": "First line."},
        {"text": "Second line."},
    ]

    document_text = vobsub.subtitle_tags.build_document_text_from_cue_records(
        cue_records)

    assert document_text == "First line.\nSecond line."


def test_build_tagging_cue_texts_from_cue_records_skips_empty_normalized_cues():
    """build_tagging_cue_texts_from_cue_records drops cues with no dialogue left."""

    cue_records = [
        {"text": "DON: (GRUNTS)"},
        {"text": "Leave the money."},
    ]

    tagging_cue_texts = vobsub.subtitle_tags.build_tagging_cue_texts_from_cue_records(
        cue_records)

    assert tagging_cue_texts == ["Leave the money."]


def test_build_document_chunks_from_cue_records_splits_by_cue_count():
    """build_document_chunks_from_cue_records groups normalized cues into fixed-size chunks."""

    cue_records = [
        {"text": "one"},
        {"text": "two"},
        {"text": "three"},
        {"text": "four"},
    ]

    document_chunks = vobsub.subtitle_tags.build_document_chunks_from_cue_records(
        cue_records,
        2)

    assert document_chunks == ["one\ntwo", "three\nfour"]


def test_collect_proper_noun_tokens_from_cue_records_includes_speaker_labels():
    """collect_proper_noun_tokens_from_cue_records gathers speaker labels and capitalized tokens."""

    cue_records = [
        {"text": "DON: Chris left."},
        {"text": "Meet Braxton tomorrow."},
    ]

    proper_noun_tokens = vobsub.subtitle_tags.collect_proper_noun_tokens_from_cue_records(
        cue_records)

    assert "don" in proper_noun_tokens
    assert "chris" in proper_noun_tokens
    assert "braxton" in proper_noun_tokens


def test_build_candidate_terms_from_tagging_cue_texts_requires_recurring_terms():
    """build_candidate_terms_from_tagging_cue_texts keeps terms that appear in multiple cues."""

    tagging_cue_texts = [
        "money laundering case",
        "the autism diagnosis",
        "more money laundering",
        "taxes and fraud",
        "autism support group",
        "money and taxes",
        "autism and money",
    ]

    candidate_terms = vobsub.subtitle_tags.build_candidate_terms_from_tagging_cue_texts(
        tagging_cue_texts)

    assert "money" in candidate_terms
    assert "autism" in candidate_terms


def test_merge_keyphrase_score_pairs_by_chunk_frequency_prefers_recurring_tags():
    """merge_keyphrase_score_pairs_by_chunk_frequency ranks tags that appear in multiple chunks."""

    tag_score_pairs_by_chunk = [
        [("crime", 0.4), ("mobster", 0.9)],
        [("crime", 0.8), ("family", 0.3)],
        [("crime", 0.7)],
    ]

    merged_tag_score_pairs = \
        vobsub.subtitle_tags.merge_keyphrase_score_pairs_by_chunk_frequency(
            tag_score_pairs_by_chunk,
            10,
            2)

    merged_tag_texts = [tag_text for tag_text, tag_score in merged_tag_score_pairs]

    assert merged_tag_texts[0] == "crime"
    assert "mobster" not in merged_tag_texts


@mock.patch("vobsub.subtitle_tags.load_keybert_model")
@mock.patch(
    "vobsub.subtitle_tags.build_candidate_terms_from_tagging_cue_texts",
    return_value=["crime", "family", "money"])
def test_extract_theme_tags_from_cue_records_merges_chunk_results(
        mock_build_candidate_terms_from_tagging_cue_texts,
        mock_load_keybert_model):
    """extract_theme_tags_from_cue_records merges per-chunk KeyBERT output."""

    mock_keyword_model = mock.Mock()
    mock_keyword_model.extract_keywords.side_effect = [
        [("crime", 0.4)],
        [("crime", 0.8), ("family", 0.3)],
    ]
    mock_load_keybert_model.return_value = mock_keyword_model

    cue_records = [
        {"text": "one"},
        {"text": "two"},
        {"text": "three"},
        {"text": "four"},
    ]

    tag_score_pairs = vobsub.subtitle_tags.extract_theme_tags_from_cue_records(
        cue_records,
        top_n=2,
        cues_per_chunk=2)

    assert tag_score_pairs[0][0] == "crime"
    assert mock_keyword_model.extract_keywords.call_count == 2
    extract_keywords_kwargs = mock_keyword_model.extract_keywords.call_args.kwargs
    assert extract_keywords_kwargs["keyphrase_ngram_range"] == (1, 1)
    assert extract_keywords_kwargs["candidates"] == ["crime", "family", "money"]


def test_extract_theme_tags_from_cue_records_returns_empty_for_no_cues():
    """extract_theme_tags_from_cue_records returns an empty list for empty input."""

    tag_score_pairs = vobsub.subtitle_tags.extract_theme_tags_from_cue_records(
        [],
        top_n=5)

    assert tag_score_pairs == []


def test_load_keybert_model_raises_clear_import_error_when_missing():
    """load_keybert_model raises a clear error when keybert is not installed."""

    real_import = builtins.__import__

    def import_except_keybert(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "keybert":
            raise ImportError("No module named 'keybert'")

        return real_import(name, globals, locals, fromlist, level)

    with mock.patch("builtins.__import__", side_effect=import_except_keybert):
        with pytest.raises(ImportError, match='pip install -e ".\\[tags\\]"'):
            vobsub.subtitle_tags.load_keybert_model()
