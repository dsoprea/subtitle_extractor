import json
import os
import re
import shutil
import tempfile

import vobsub.config.subtitle_keywords_llm

_MARKDOWN_JSON_FENCE_PATTERN = re.compile(
    r"^```(?:json)?\s*(.*?)\s*```$",
    re.DOTALL | re.IGNORECASE)


def _load_google_genai_module():
    """Return the google.genai module or raise ImportError with install hint."""

    try:
        import google.genai
    except ImportError as error:
        raise ImportError(
            "google-genai is required for keywords_llm; "
            "install with pip install -e \".[keywords_llm]\"") from error

    return google.genai


def resolve_llm_provider_name():
    """Return the configured LLM provider name from environment variables."""

    # Prefer Gemini when GEMINI_API_SECRET is present and non-empty.
    try:
        gemini_api_secret = os.environ[
            vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME]
    except KeyError:
        gemini_api_secret = None

    if gemini_api_secret is not None and gemini_api_secret != "":
        return vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI

    raise ValueError(
        "no LLM provider configured; set {env_name}".format(
            env_name=vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME))


def parse_keywords_llm_response_text(response_text):
    """Parse and validate the keywords_llm JSON dictionary from model text."""

    stripped_response_text = response_text.strip()
    fence_match = _MARKDOWN_JSON_FENCE_PATTERN.match(stripped_response_text)

    if fence_match is not None:
        stripped_response_text = fence_match.group(1).strip()

    response_record = json.loads(stripped_response_text)

    if not isinstance(response_record, dict):
        raise ValueError(
            "keywords_llm response must be a JSON object")

    # Require every contract key with the expected container type.
    for response_key in vobsub.config.subtitle_keywords_llm.REQUIRED_RESPONSE_KEYS:
        try:
            response_record[response_key]
        except KeyError:
            raise ValueError(
                "keywords_llm response missing required key {response_key!r}".format(
                    response_key=response_key))

    tags_value = response_record[
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_TAGS]
    themes_value = response_record[
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_THEMES]
    potential_dislike_reasons_value = response_record[
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_POTENTIAL_DISLIKE_REASONS]
    children_appropriateness_reasons_value = response_record[
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_CHILDREN_APPROPRIATENESS_REASONS]

    if not isinstance(tags_value, list):
        raise ValueError("keywords_llm response key 'tags' must be a list")

    if not isinstance(themes_value, list):
        raise ValueError("keywords_llm response key 'themes' must be a list")

    if not isinstance(potential_dislike_reasons_value, str):
        raise ValueError(
            "keywords_llm response key 'potential_dislike_reasons' must be a string")

    if not isinstance(children_appropriateness_reasons_value, list):
        raise ValueError(
            "keywords_llm response key 'children_appropriateness_reasons' "
            "must be a list")

    return {
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_TAGS: tags_value,
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_THEMES: themes_value,
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_POTENTIAL_DISLIKE_REASONS: (
            potential_dislike_reasons_value),
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_CHILDREN_APPROPRIATENESS_REASONS: (
            children_appropriateness_reasons_value),
    }


def _extract_keywords_llm_with_gemini(document_text):
    """Upload dialogue text to Gemini and return the validated JSON dictionary."""

    google_genai_module = _load_google_genai_module()
    gemini_api_secret = os.environ[
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME]
    client = google_genai_module.Client(api_key=gemini_api_secret)

    # Persist contiguous dialogue to a temp file for the Files API attachment.
    temporary_directory_path = tempfile.mkdtemp(prefix="vobsub_keywords_llm_")
    document_txt_filepath = os.path.join(
        temporary_directory_path,
        "dialogue.txt")

    try:
        with open(document_txt_filepath, "w", encoding="utf-8") as handle:
            handle.write(document_text)

        uploaded_file = client.files.upload(file=document_txt_filepath)
        generate_content_response = client.models.generate_content(
            model=vobsub.config.subtitle_keywords_llm.GEMINI_MODEL_NAME,
            contents=[
                vobsub.config.subtitle_keywords_llm.KEYWORDS_LLM_PROMPT,
                uploaded_file,
            ])
        response_text = generate_content_response.text
        response_record = parse_keywords_llm_response_text(response_text)

        return response_record
    finally:
        shutil.rmtree(temporary_directory_path, ignore_errors=True)


def extract_keywords_llm_from_document_text(document_text):
    """Return tags/themes/dislike/children JSON for contiguous subtitle text."""

    provider_name = resolve_llm_provider_name()

    if provider_name == vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI:
        response_record = _extract_keywords_llm_with_gemini(document_text)

        return response_record

    raise ValueError(
        "unsupported LLM provider {provider_name!r}".format(
            provider_name=provider_name))
