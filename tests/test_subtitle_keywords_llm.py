import json
import os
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


def test_resolve_tags_vocabulary_filepath_finds_asset_tags_txt():
    """resolve_tags_vocabulary_filepath returns the project asset/tags.txt."""

    tags_vocabulary_filepath = \
        vobsub.subtitle_keywords_llm.resolve_tags_vocabulary_filepath()

    assert \
        os.path.isfile(tags_vocabulary_filepath), \
        "resolved tags vocabulary filepath should exist"
    assert \
        os.path.basename(tags_vocabulary_filepath) == "tags.txt", \
        "resolved basename should be tags.txt"
    assert \
        os.path.basename(os.path.dirname(tags_vocabulary_filepath)) == "asset", \
        "resolved parent directory should be asset"


def test_parse_keywords_llm_response_text_accepts_raw_json():
    """parse_keywords_llm_response_text accepts a raw JSON object string."""

    response_record = {
        "tags": ["crime", "drama"],
        "themes": ["white collar crime"],
        "content_negative": [
            {
                "category": "Violence & Scariness",
                "description": "a lot of intense fighting and shooting.",
                "rating": "medium-high",
            },
            {
                "category": "Language",
                "description": "strong language.",
                "rating": "medium",
            },
        ],
        "content_positive": [
            {
                "category": "Positive Messages",
                "description": "loyalty to family.",
                "rating": "medium",
            },
        ],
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
            {
                "category": "Language",
                "description": "strong language.",
                "rating": "medium",
            },
        ],
        "content_positive": [
            {
                "category": "Positive Role Models",
                "description": "caring caregivers.",
                "rating": "medium-high",
            },
        ],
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
            {
                "category": "Language",
                "description": "strong language.",
                "rating": "medium",
            },
        ],
    })

    with pytest.raises(ValueError, match="missing required key"):
        vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text(
            response_text)


def test_parse_keywords_llm_response_text_raises_when_content_item_not_object():
    """parse_keywords_llm_response_text rejects string content_* items."""

    response_text = json.dumps({
        "tags": ["crime"],
        "themes": ["vigilante justice"],
        "content_negative": [
            "Violence: intense fighting.",
        ],
        "content_positive": [],
    })

    with pytest.raises(ValueError, match="must be an object"):
        vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text(
            response_text)


def test_parse_keywords_llm_response_text_raises_when_rating_below_minimum():
    """parse_keywords_llm_response_text rejects content ratings below medium."""

    response_text = json.dumps({
        "tags": ["crime"],
        "themes": ["vigilante justice"],
        "content_negative": [
            {
                "category": "Language",
                "description": "mild language.",
                "rating": "low",
            },
        ],
        "content_positive": [],
    })

    with pytest.raises(ValueError, match="below minimum"):
        vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text(
            response_text)


@mock.patch("vobsub.subtitle_keywords_llm.resolve_tags_vocabulary_filepath")
@mock.patch("vobsub.subtitle_keywords_llm._load_google_genai_module")
def test_extract_keywords_llm_from_document_text_uses_gemini_file_upload(
        mock_load_google_genai_module,
        mock_resolve_tags_vocabulary_filepath,
        monkeypatch,
        tmp_path):
    """extract_keywords_llm_from_document_text uploads dialogue and tags."""

    monkeypatch.setenv(
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME,
        "test-secret")

    tags_vocabulary_filepath = os.path.join(str(tmp_path), "tags.txt")
    with open(tags_vocabulary_filepath, "w", encoding="utf-8") as handle:
        handle.write("action\ncrime\n")

    mock_resolve_tags_vocabulary_filepath.return_value = tags_vocabulary_filepath

    response_record = {
        "tags": ["crime", "action"],
        "themes": ["corporate crime"],
        "content_negative": [
            {
                "category": "Violence & Scariness",
                "description": "gun violence.",
                "rating": "high",
            },
        ],
        "content_positive": [
            {
                "category": "Positive Messages",
                "description": "family loyalty.",
                "rating": "medium",
            },
        ],
    }

    mock_uploaded_dialogue_file = mock.Mock(name="dialogue")
    mock_uploaded_tags_vocabulary_file = mock.Mock(name="tags")
    mock_generate_content_response = mock.Mock()
    mock_generate_content_response.text = json.dumps(response_record)

    mock_files = mock.Mock()
    mock_files.upload.side_effect = [
        mock_uploaded_dialogue_file,
        mock_uploaded_tags_vocabulary_file,
    ]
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
    assert \
        mock_files.upload.call_count == 2, \
        "gemini extract should upload dialogue and tags vocabulary files"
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
        generate_content_kwargs["contents"][1] is mock_uploaded_dialogue_file, \
        "generate_content should attach the uploaded dialogue file"
    assert \
        generate_content_kwargs["contents"][2] is \
        mock_uploaded_tags_vocabulary_file, \
        "generate_content should attach the uploaded tags vocabulary file"
