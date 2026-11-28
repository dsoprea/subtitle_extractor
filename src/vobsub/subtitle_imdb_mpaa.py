"""Load official MPAA rating letter and reason text from IMDb."""

import re

import vobsub.config.subtitle_imdb_mpaa
import vobsub.config.subtitle_keywords_llm


_IMDB_TITLE_ID_DIGITS_PATTERN = re.compile(r"^\d+$")
_MPAA_RATING_LETTER_PATTERN = re.compile(
    r"\b({letters})\b".format(
        letters="|".join(
            re.escape(letter)
            for letter in vobsub.config.subtitle_imdb_mpaa.MPAA_RATING_LETTER_CHOICES)))


def _load_imdbinfo_module():
    """Return the imdbinfo module or raise ImportError with install hint."""

    try:
        import imdbinfo
    except ImportError as error:
        raise ImportError(
            "imdbinfo is required for --imdb-id MPAA lookup; "
            "install with pip install -e \".[keywords_llm]\"") from error

    return imdbinfo


def normalize_imdb_title_id(imdb_id):
    """Return a canonical tt… IMDb title ID from operator input."""

    trimmed_imdb_id = imdb_id.strip()

    if trimmed_imdb_id == "":
        raise ValueError("imdb id must be non-empty")

    lowered_imdb_id = trimmed_imdb_id.lower()

    if lowered_imdb_id.startswith(
            vobsub.config.subtitle_imdb_mpaa.IMDB_TITLE_ID_PREFIX):

        title_digits = lowered_imdb_id[
            len(vobsub.config.subtitle_imdb_mpaa.IMDB_TITLE_ID_PREFIX):]
    else:
        title_digits = lowered_imdb_id

    if _IMDB_TITLE_ID_DIGITS_PATTERN.match(title_digits) is None:
        raise ValueError(
            "imdb id must be digits or tt… digits, got {imdb_id!r}".format(
                imdb_id=imdb_id))

    normalized_imdb_title_id = \
        vobsub.config.subtitle_imdb_mpaa.IMDB_TITLE_ID_PREFIX + title_digits

    return normalized_imdb_title_id


def parse_mpaa_rating_letter_from_text(mpaa_text):
    """Return the first MPAA/TV rating letter found in certificate text."""

    rating_letter_match = _MPAA_RATING_LETTER_PATTERN.search(mpaa_text)

    if rating_letter_match is None:
        return None

    return rating_letter_match.group(1)


def _build_mpaa_explanation_from_rating_letter(rating_letter):
    """Return a minimal Rated… explanation when IMDb only exposes the letter."""

    return "{prefix}{rating_letter}".format(
        prefix=vobsub.config.subtitle_imdb_mpaa.MPAA_RATED_PREFIX,
        rating_letter=rating_letter)


def _resolve_mpaa_fields_from_imdb_movie(imdb_movie, imdb_title_id):
    """Return mpaa_rating and mpaa_explanation from an imdbinfo movie object."""

    # Prefer the full CARA-style reason string when IMDb exposes it.
    mpaa_explanation = imdb_movie.mpaa

    if mpaa_explanation is not None and mpaa_explanation != "":
        rating_letter = parse_mpaa_rating_letter_from_text(mpaa_explanation)

        if rating_letter is None:
            raise ValueError(
                "imdb title {imdb_title_id} mpaa text has no rating letter: "
                "{mpaa_explanation!r}".format(
                    imdb_title_id=imdb_title_id,
                    mpaa_explanation=mpaa_explanation))

        return {
            vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_MPAA_RATING: (
                rating_letter),
            vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_MPAA_EXPLANATION: (
                mpaa_explanation),
        }

    # Fall back to the United States certificate entry when mpaa is absent.
    try:
        united_states_certificate = imdb_movie.certificates["US"]
    except (AttributeError, KeyError, TypeError):
        united_states_certificate = None

    if united_states_certificate is None:
        raise ValueError(
            "imdb title {imdb_title_id} has no MPAA mpaa field or US "
            "certificate".format(imdb_title_id=imdb_title_id))

    united_states_certificate_text = united_states_certificate[1]
    rating_letter = parse_mpaa_rating_letter_from_text(
        united_states_certificate_text)

    if rating_letter is None:
        raise ValueError(
            "imdb title {imdb_title_id} US certificate has no rating letter: "
            "{united_states_certificate_text!r}".format(
                imdb_title_id=imdb_title_id,
                united_states_certificate_text=united_states_certificate_text))

    mpaa_explanation = _build_mpaa_explanation_from_rating_letter(rating_letter)

    return {
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_MPAA_RATING: (
            rating_letter),
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_MPAA_EXPLANATION: (
            mpaa_explanation),
    }


def load_official_mpaa_record_from_imdb_id(imdb_id):
    """Fetch official mpaa_rating and mpaa_explanation for one IMDb title ID."""

    imdbinfo_module = _load_imdbinfo_module()
    imdb_title_id = normalize_imdb_title_id(imdb_id)

    # imdbinfo talks to IMDb GraphQL; WAF or missing titles raise package errors.
    imdb_movie = imdbinfo_module.get_movie(imdb_title_id)
    mpaa_record = _resolve_mpaa_fields_from_imdb_movie(
        imdb_movie,
        imdb_title_id)

    return mpaa_record
