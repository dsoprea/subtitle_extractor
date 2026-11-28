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


def create_gemini_client():
    """Return a google.genai Client authenticated with GEMINI_API_SECRET."""

    google_genai_module = _load_google_genai_module()
    gemini_api_secret = os.environ[
        vobsub.config.subtitle_keywords_llm.GEMINI_API_SECRET_ENV_NAME]
    client = google_genai_module.Client(api_key=gemini_api_secret)

    return client


def resolve_tags_vocabulary_filepath():
    """Return the absolute filepath of asset/tags.txt under the project root."""

    # Walk ancestors of this module looking for asset/tags.txt.
    search_directory_path = os.path.dirname(os.path.abspath(__file__))
    relative_filepath = \
        vobsub.config.subtitle_keywords_llm.TAGS_VOCABULARY_RELATIVE_FILEPATH
    module_directory_path = search_directory_path

    while True:
        candidate_filepath = os.path.join(
            search_directory_path,
            relative_filepath)
        if os.path.isfile(candidate_filepath):
            return candidate_filepath

        parent_directory_path = os.path.dirname(search_directory_path)
        if parent_directory_path == search_directory_path:
            break

        search_directory_path = parent_directory_path

    raise FileNotFoundError(
        "tags vocabulary file not found; expected {relative_filepath} under a "
        "parent of {module_directory_path}".format(
            relative_filepath=relative_filepath,
            module_directory_path=module_directory_path))


def write_temporary_dialogue_txt(document_text):
    """Write dialogue text to a temp .txt file; return directory and filepath."""

    temporary_directory_path = tempfile.mkdtemp(prefix="vobsub_keywords_llm_")
    document_txt_filepath = os.path.join(
        temporary_directory_path,
        "dialogue.txt")

    with open(document_txt_filepath, "w", encoding="utf-8") as handle:
        handle.write(document_text)

    return temporary_directory_path, document_txt_filepath


def remove_temporary_directory(temporary_directory_path):
    """Remove a temporary directory tree created for keywords_llm."""

    shutil.rmtree(temporary_directory_path, ignore_errors=True)


def upload_gemini_file(client, filepath):
    """Upload a text file via the Gemini Files API."""

    uploaded_file = client.files.upload(file=filepath)

    return uploaded_file


def generate_gemini_keywords_response_text(
        client,
        uploaded_dialogue_file,
        uploaded_tags_vocabulary_file):
    """Call Gemini generate_content with prompt, dialogue, and tags vocabulary."""

    generate_content_response = client.models.generate_content(
        model=vobsub.config.subtitle_keywords_llm.GEMINI_MODEL_NAME,
        contents=[
            vobsub.config.subtitle_keywords_llm.KEYWORDS_LLM_PROMPT,
            uploaded_dialogue_file,
            uploaded_tags_vocabulary_file,
        ])
    response_text = generate_content_response.text

    return response_text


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
    content_negative_value = response_record[
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_CONTENT_NEGATIVE]
    content_positive_value = response_record[
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_CONTENT_POSITIVE]

    if not isinstance(tags_value, list):
        raise ValueError("keywords_llm response key 'tags' must be a list")

    if not isinstance(themes_value, list):
        raise ValueError("keywords_llm response key 'themes' must be a list")

    if not isinstance(content_negative_value, list):
        raise ValueError(
            "keywords_llm response key 'content_negative' must be a list")

    if not isinstance(content_positive_value, list):
        raise ValueError(
            "keywords_llm response key 'content_positive' must be a list")

    return {
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_TAGS: tags_value,
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_THEMES: themes_value,
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_CONTENT_NEGATIVE: (
            content_negative_value),
        vobsub.config.subtitle_keywords_llm.RESPONSE_KEY_CONTENT_POSITIVE: (
            content_positive_value),
    }


def extract_keywords_llm_from_document_text(document_text):
    """Return tags/themes/content JSON for contiguous subtitle text."""

    provider_name = resolve_llm_provider_name()

    if provider_name != vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI:
        raise ValueError(
            "unsupported LLM provider {provider_name!r}".format(
                provider_name=provider_name))

    client = create_gemini_client()
    tags_vocabulary_filepath = resolve_tags_vocabulary_filepath()
    temporary_directory_path, document_txt_filepath = \
        write_temporary_dialogue_txt(document_text)

    try:
        uploaded_dialogue_file = upload_gemini_file(
            client,
            document_txt_filepath)
        uploaded_tags_vocabulary_file = upload_gemini_file(
            client,
            tags_vocabulary_filepath)
        response_text = generate_gemini_keywords_response_text(
            client,
            uploaded_dialogue_file,
            uploaded_tags_vocabulary_file)
        response_record = parse_keywords_llm_response_text(response_text)

        return response_record
    finally:
        remove_temporary_directory(temporary_directory_path)
