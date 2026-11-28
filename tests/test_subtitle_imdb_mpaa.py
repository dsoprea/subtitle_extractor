from unittest import mock

import pytest

import vobsub.subtitle_imdb_mpaa


def test_normalize_imdb_title_id_accepts_tt_prefix():
    """normalize_imdb_title_id keeps a canonical tt… title ID."""

    normalized_imdb_title_id = vobsub.subtitle_imdb_mpaa.normalize_imdb_title_id(
        "tt2140479")

    assert \
        normalized_imdb_title_id == "tt2140479", \
        "tt-prefixed IDs should normalize to lowercase tt…"


def test_normalize_imdb_title_id_accepts_digits_only():
    """normalize_imdb_title_id adds the tt prefix to bare digit IDs."""

    normalized_imdb_title_id = vobsub.subtitle_imdb_mpaa.normalize_imdb_title_id(
        "2140479")

    assert \
        normalized_imdb_title_id == "tt2140479", \
        "digit-only IDs should gain a tt prefix"


def test_normalize_imdb_title_id_raises_for_invalid_value():
    """normalize_imdb_title_id rejects non-digit IMDb IDs."""

    with pytest.raises(ValueError, match="digits or tt"):
        vobsub.subtitle_imdb_mpaa.normalize_imdb_title_id("not-an-id")


def test_parse_mpaa_rating_letter_from_text_reads_rated_reason():
    """parse_mpaa_rating_letter_from_text reads the letter from a Rated… string."""

    rating_letter = vobsub.subtitle_imdb_mpaa.parse_mpaa_rating_letter_from_text(
        "Rated R for strong violence and language throughout")

    assert \
        rating_letter == "R", \
        "Rated R reasons should yield R"


def test_parse_mpaa_rating_letter_from_text_prefers_theatrical_over_tv():
    """parse_mpaa_rating_letter_from_text ignores TV ratings in US cert text."""

    rating_letter = vobsub.subtitle_imdb_mpaa.parse_mpaa_rating_letter_from_text(
        "TV-14 DLV :: R certificate #50028")

    assert \
        rating_letter == "R", \
        "US dual TV/theatrical certificates should yield theatrical R"


@mock.patch("vobsub.subtitle_imdb_mpaa._load_imdbinfo_module")
def test_load_official_mpaa_record_from_imdb_id_uses_mpaa_field(
        mock_load_imdbinfo_module):
    """load_official_mpaa_record_from_imdb_id maps imdbinfo.mpaa to contract keys."""

    mock_imdb_movie = mock.Mock()
    mock_imdb_movie.mpaa = \
        "Rated R for strong violence and language throughout"
    mock_imdb_movie.certificates = {}

    mock_imdbinfo_module = mock.Mock()
    mock_imdbinfo_module.get_movie.return_value = mock_imdb_movie
    mock_load_imdbinfo_module.return_value = mock_imdbinfo_module

    mpaa_record = \
        vobsub.subtitle_imdb_mpaa.load_official_mpaa_record_from_imdb_id(
            "2140479")

    assert \
        mpaa_record == {
            "mpaa_explanation": (
                "Rated R for strong violence and language throughout"),
            "mpaa_rating": "R",
        }, \
        "imdbinfo mpaa should become mpaa_rating and mpaa_explanation"
    mock_imdbinfo_module.get_movie.assert_called_once_with("tt2140479")


@mock.patch("vobsub.subtitle_imdb_mpaa._load_imdbinfo_module")
def test_load_official_mpaa_record_from_imdb_id_falls_back_to_us_certificate(
        mock_load_imdbinfo_module):
    """load_official_mpaa_record_from_imdb_id uses US certificates when mpaa is empty."""

    mock_imdb_movie = mock.Mock()
    mock_imdb_movie.mpaa = None
    mock_imdb_movie.certificates = {
        "US": ("United States", "TV-14 DLV :: R certificate #50028"),
    }

    mock_imdbinfo_module = mock.Mock()
    mock_imdbinfo_module.get_movie.return_value = mock_imdb_movie
    mock_load_imdbinfo_module.return_value = mock_imdbinfo_module

    mpaa_record = \
        vobsub.subtitle_imdb_mpaa.load_official_mpaa_record_from_imdb_id(
            "tt2140479")

    assert \
        mpaa_record == {
            "mpaa_explanation": "Rated R",
            "mpaa_rating": "R",
        }, \
        "US certificate fallback should synthesize a Rated… explanation"
