import json
from unittest import mock

import pytest

import vobsub.config.subtitle_keywords_llm
import vobsub.subtitle_keywords_llm


def test_resolve_llm_provider_name_returns_gemini_when_secret_set(monkeypatch):
    """resolve_llm_provider_name selects gemini when GEMINI_API_SECRET is set."""

    monkeypatch.setenv(
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME,
        "test-secret")

    provider_name = vobsub.subtitle_keywords_llm.resolve_llm_provider_name()

    assert \
        provider_name == vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI, \
        "GEMINI_API_SECRET should select the gemini provider"


def test_resolve_llm_provider_name_raises_when_secret_missing(monkeypatch):
    """resolve_llm_provider_name fails when no provider env is configured."""

    monkeypatch.delenv(
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME,
        raising=False)

    with pytest.raises(ValueError, match="no LLM provider configured"):
        vobsub.subtitle_keywords_llm.resolve_llm_provider_name()


def test_resolve_llm_provider_name_raises_when_secret_empty(monkeypatch):
    """resolve_llm_provider_name fails when GEMINI_API_SECRET is empty."""

    monkeypatch.setenv(
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME,
        "")

    with pytest.raises(ValueError, match="no LLM provider configured"):
        vobsub.subtitle_keywords_llm.resolve_llm_provider_name()


def test_parse_keywords_llm_response_text_accepts_raw_json():
    """parse_keywords_llm_response_text accepts a raw JSON object string."""

    response_record = {
        "tags": ["crime", "drama"],
        "themes": ["white collar crime"],
        "content_negative": [
            "Violence: a lot of intense fighting and shooting.",
            "Language: strong language.",
        ],
        "content_positive": [
            "Positive messages: loyalty to family.",
        ],
        "mpaa_rating": "R",
        "mpaa_explanation": "Rated R for violence and language.",
    }
    response_text = json.dumps(response_record)

    parsed_record = vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text(
        response_text)

    assert \
        parsed_record == response_record, \
        "raw JSON response should round-trip to the contract dictionary"


def test_parse_keywords_llm_response_text_strips_markdown_fence():
    """parse_keywords_llm_response_text strips optional markdown JSON fences."""

    response_record = {
        "tags": ["drama", "family"],
        "themes": ["found family"],
        "content_negative": [
            "Language: mild language.",
        ],
        "content_positive": [
            "Positive role models: caring caregivers.",
        ],
        "mpaa_rating": "PG-13",
        "mpaa_explanation": "Rated PG-13 for thematic material.",
    }
    response_text = "```json\n{body}\n```".format(
        body=json.dumps(response_record))

    parsed_record = vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text(
        response_text)

    assert \
        parsed_record == response_record, \
        "fenced JSON response should parse to the contract dictionary"


def test_parse_keywords_llm_response_text_raises_when_key_missing():
    """parse_keywords_llm_response_text fails when a required key is absent."""

    response_text = json.dumps({
        "tags": ["fraud"],
        "themes": ["crime"],
        "content_negative": [
            "Language: strong language.",
        ],
    })

    with pytest.raises(ValueError, match="missing required key"):
        vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text(
            response_text)


@mock.patch("vobsub.subtitle_keywords_llm._load_google_genai_module")
def test_extract_keywords_llm_from_document_text_uses_gemini_file_upload(
        mock_load_google_genai_module,
        monkeypatch):
    """extract_keywords_llm_from_document_text uploads dialogue and parses JSON."""

    monkeypatch.setenv(
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME,
        "test-secret")

    response_record = {
        "tags": ["crime", "action"],
        "themes": ["corporate crime"],
        "content_negative": [
            "Violence: gun violence.",
        ],
        "content_positive": [
            "Positive messages: family loyalty.",
        ],
        "mpaa_rating": "R",
        "mpaa_explanation": "Rated R for strong violence and language.",
    }

    mock_uploaded_file = mock.Mock()
    mock_generate_content_response = mock.Mock()
    mock_generate_content_response.text = json.dumps(response_record)

    mock_files = mock.Mock()
    mock_files.upload.return_value = mock_uploaded_file
    mock_models = mock.Mock()
    mock_models.generate_content.return_value = mock_generate_content_response
    mock_client = mock.Mock()
    mock_client.files = mock_files
    mock_client.models = mock_models

    mock_google_genai_module = mock.Mock()
    mock_google_genai_module.Client.return_value = mock_client
    mock_load_google_genai_module.return_value = mock_google_genai_module

    parsed_record = \
        vobsub.subtitle_keywords_llm.extract_keywords_llm_from_document_text(
            "Hello.\nWorld.")

    assert \
        parsed_record == response_record, \
        "gemini extract should return the validated JSON dictionary"
    mock_google_genai_module.Client.assert_called_once_with(
        api_key="test-secret")
    mock_files.upload.assert_called_once()
    mock_models.generate_content.assert_called_once()
    generate_content_kwargs = mock_models.generate_content.call_args.kwargs
    assert \
        generate_content_kwargs["model"] == \
        vobsub.config.subtitle_keywords_llm.GEMINI_MODEL_NAME, \
        "generate_content should use the configured Gemini model"
    assert \
        generate_content_kwargs["contents"][0] == \
        vobsub.config.subtitle_keywords_llm.KEYWORDS_LLM_PROMPT, \
        "generate_content should include the keywords_llm prompt"
    assert \
        generate_content_kwargs["contents"][1] is mock_uploaded_file, \
        "generate_content should attach the uploaded dialogue file"
