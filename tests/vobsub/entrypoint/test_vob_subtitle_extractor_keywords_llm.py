import io
import json
from unittest import mock

import vobsub.config.subtitle_keywords_llm
import vobsub.entrypoint.keywords_llm


@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stderr", new_callable=io.StringIO)
@mock.patch("vobsub.subtitle_keywords_llm.remove_temporary_directory")
@mock.patch("vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text")
@mock.patch("vobsub.subtitle_keywords_llm.generate_gemini_keywords_response_text")
@mock.patch("vobsub.subtitle_keywords_llm.upload_gemini_file")
@mock.patch("vobsub.subtitle_keywords_llm.resolve_tags_vocabulary_filepath")
@mock.patch("vobsub.subtitle_keywords_llm.write_temporary_dialogue_txt")
@mock.patch("vobsub.subtitle_keywords_llm.create_gemini_client")
@mock.patch("vobsub.subtitle_keywords_llm.resolve_llm_provider_name")
@mock.patch("vobsub.subtitle_tags.build_document_text_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_keywords_llm_main_writes_json_dictionary_to_stdout(
        mock_load_srt_cue_records_from_filepath,
        mock_build_document_text_from_cue_records,
        mock_resolve_llm_provider_name,
        mock_create_gemini_client,
        mock_write_temporary_dialogue_txt,
        mock_resolve_tags_vocabulary_filepath,
        mock_upload_gemini_file,
        mock_generate_gemini_keywords_response_text,
        mock_parse_keywords_llm_response_text,
        mock_remove_temporary_directory,
        mock_stderr,
        mock_stdout,
        mock_stdout_flush):
    """keywords_llm subcommand writes the LLM JSON dictionary to stdout."""

    cue_records = [
        {"text": "Hello."},
        {"text": "World."},
    ]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_build_document_text_from_cue_records.return_value = "Hello.\nWorld."
    mock_resolve_llm_provider_name.return_value = \
        vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI
    mock_client = mock.Mock()
    mock_create_gemini_client.return_value = mock_client
    mock_resolve_tags_vocabulary_filepath.return_value = \
        "/project/asset/tags.txt"
    mock_write_temporary_dialogue_txt.return_value = (
        "/tmp/vobsub_keywords_llm_abc",
        "/tmp/vobsub_keywords_llm_abc/dialogue.txt",
    )
    mock_uploaded_dialogue_file = mock.Mock(name="dialogue")
    mock_uploaded_tags_vocabulary_file = mock.Mock(name="tags")
    mock_upload_gemini_file.side_effect = [
        mock_uploaded_dialogue_file,
        mock_uploaded_tags_vocabulary_file,
    ]
    mock_generate_gemini_keywords_response_text.return_value = "{}"
    mock_parse_keywords_llm_response_text.return_value = {
        "content_negative": [
            {
                "category": "Violence & Scariness",
                "description": "intense fighting.",
                "rating": "medium-high",
            },
        ],
        "content_positive": [
            {
                "category": "Positive Messages",
                "description": "family loyalty.",
                "rating": "medium",
            },
        ],
        "tags": ["crime", "drama"],
        "themes": ["white collar crime"],
    }

    exit_code = vobsub.entrypoint.keywords_llm.main([
        "/path/to/scrubbed.srt",
    ])

    assert \
        exit_code == 0, \
        "keywords_llm should exit successfully for a valid SRT"
    mock_load_srt_cue_records_from_filepath.assert_called_once_with(
        "/path/to/scrubbed.srt")
    mock_build_document_text_from_cue_records.assert_called_once_with(
        cue_records)
    mock_resolve_tags_vocabulary_filepath.assert_called_once_with()
    assert \
        mock_upload_gemini_file.call_args_list == [
            mock.call(
                mock_client,
                "/tmp/vobsub_keywords_llm_abc/dialogue.txt"),
            mock.call(
                mock_client,
                "/project/asset/tags.txt"),
        ], \
        "keywords_llm should upload dialogue then tags vocabulary"
    mock_generate_gemini_keywords_response_text.assert_called_once_with(
        mock_client,
        mock_uploaded_dialogue_file,
        mock_uploaded_tags_vocabulary_file)
    mock_remove_temporary_directory.assert_called_once_with(
        "/tmp/vobsub_keywords_llm_abc")
    parsed_output = json.loads(mock_stdout.getvalue())
    assert \
        parsed_output == {
            "content_negative": [
                {
                    "category": "Violence & Scariness",
                    "description": "intense fighting.",
                    "rating": "medium-high",
                },
            ],
            "content_positive": [
                {
                    "category": "Positive Messages",
                    "description": "family loyalty.",
                    "rating": "medium",
                },
            ],
            "prompt": vobsub.config.subtitle_keywords_llm.KEYWORDS_LLM_PROMPT,
            "tags": ["crime", "drama"],
            "themes": ["white collar crime"],
        }, \
        "stdout should be the sorted-keys JSON dictionary from the LLM"
    stderr_text = mock_stderr.getvalue()
    assert \
        "loading SubRip cues from /path/to/scrubbed.srt..." in stderr_text, \
        "stderr should report SRT loading"
    assert \
        "uploading dialogue attachment to Gemini..." in stderr_text, \
        "stderr should report Gemini dialogue upload"
    assert \
        "uploading tags vocabulary attachment from /project/asset/tags.txt..." \
        in stderr_text, \
        "stderr should report Gemini tags vocabulary upload"
    assert \
        "generating keywords with Gemini model {model_name}...".format(
            model_name=vobsub.config.subtitle_keywords_llm.GEMINI_MODEL_NAME) \
        in stderr_text, \
        "stderr should report Gemini generation with the configured model"
    mock_stdout_flush.assert_called()


@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stderr", new_callable=io.StringIO)
@mock.patch("vobsub.subtitle_keywords_llm.remove_temporary_directory")
@mock.patch("vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text")
@mock.patch("vobsub.subtitle_keywords_llm.generate_gemini_keywords_response_text")
@mock.patch("vobsub.subtitle_keywords_llm.upload_gemini_file")
@mock.patch("vobsub.subtitle_keywords_llm.resolve_tags_vocabulary_filepath")
@mock.patch("vobsub.subtitle_keywords_llm.write_temporary_dialogue_txt")
@mock.patch("vobsub.subtitle_keywords_llm.create_gemini_client")
@mock.patch("vobsub.subtitle_keywords_llm.resolve_llm_provider_name")
@mock.patch("vobsub.subtitle_tags.build_document_text_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_keywords_llm_main_omits_mpaa_when_imdb_id_missing(
        mock_load_srt_cue_records_from_filepath,
        mock_build_document_text_from_cue_records,
        mock_resolve_llm_provider_name,
        mock_create_gemini_client,
        mock_write_temporary_dialogue_txt,
        mock_resolve_tags_vocabulary_filepath,
        mock_upload_gemini_file,
        mock_generate_gemini_keywords_response_text,
        mock_parse_keywords_llm_response_text,
        mock_remove_temporary_directory,
        mock_stderr,
        mock_stdout,
        mock_stdout_flush):
    """keywords_llm drops mpaa_* keys when --imdb-id is not provided."""

    mock_load_srt_cue_records_from_filepath.return_value = [
        {"text": "Hello."},
    ]
    mock_build_document_text_from_cue_records.return_value = "Hello."
    mock_resolve_llm_provider_name.return_value = \
        vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI
    mock_create_gemini_client.return_value = mock.Mock()
    mock_resolve_tags_vocabulary_filepath.return_value = \
        "/project/asset/tags.txt"
    mock_write_temporary_dialogue_txt.return_value = (
        "/tmp/vobsub_keywords_llm_abc",
        "/tmp/vobsub_keywords_llm_abc/dialogue.txt",
    )
    mock_upload_gemini_file.side_effect = [
        mock.Mock(name="dialogue"),
        mock.Mock(name="tags"),
    ]
    mock_generate_gemini_keywords_response_text.return_value = "{}"
    mock_parse_keywords_llm_response_text.return_value = {
        "content_negative": [
            {
                "category": "Violence & Scariness",
                "description": "intense fighting.",
                "rating": "medium-high",
            },
        ],
        "content_positive": [
            {
                "category": "Positive Messages",
                "description": "family loyalty.",
                "rating": "medium",
            },
        ],
        "mpaa_explanation": "Rated R for violence (invented).",
        "mpaa_rating": "R",
        "tags": ["crime"],
        "themes": ["vigilante justice"],
    }

    exit_code = vobsub.entrypoint.keywords_llm.main([
        "/path/to/scrubbed.srt",
    ])

    assert \
        exit_code == 0, \
        "keywords_llm without --imdb-id should exit successfully"
    parsed_output = json.loads(mock_stdout.getvalue())
    assert \
        "mpaa_rating" not in parsed_output, \
        "mpaa_rating must be omitted without --imdb-id"
    assert \
        "mpaa_explanation" not in parsed_output, \
        "mpaa_explanation must be omitted without --imdb-id"
    assert \
        parsed_output == {
            "content_negative": [
                {
                    "category": "Violence & Scariness",
                    "description": "intense fighting.",
                    "rating": "medium-high",
                },
            ],
            "content_positive": [
                {
                    "category": "Positive Messages",
                    "description": "family loyalty.",
                    "rating": "medium",
                },
            ],
            "prompt": vobsub.config.subtitle_keywords_llm.KEYWORDS_LLM_PROMPT,
            "tags": ["crime"],
            "themes": ["vigilante justice"],
        }, \
        "stdout should keep only non-MPAA keyword fields"
    mock_remove_temporary_directory.assert_called_once()
    mock_stdout_flush.assert_called()
    assert \
        "loading official MPAA fields" not in mock_stderr.getvalue(), \
        "stderr should not report an IMDb MPAA lookup without --imdb-id"


@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stderr", new_callable=io.StringIO)
@mock.patch(
    "vobsub.subtitle_imdb_mpaa.load_official_mpaa_record_from_imdb_id")
@mock.patch("vobsub.subtitle_keywords_llm.remove_temporary_directory")
@mock.patch("vobsub.subtitle_keywords_llm.parse_keywords_llm_response_text")
@mock.patch("vobsub.subtitle_keywords_llm.generate_gemini_keywords_response_text")
@mock.patch("vobsub.subtitle_keywords_llm.upload_gemini_file")
@mock.patch("vobsub.subtitle_keywords_llm.resolve_tags_vocabulary_filepath")
@mock.patch("vobsub.subtitle_keywords_llm.write_temporary_dialogue_txt")
@mock.patch("vobsub.subtitle_keywords_llm.create_gemini_client")
@mock.patch("vobsub.subtitle_keywords_llm.resolve_llm_provider_name")
@mock.patch("vobsub.subtitle_tags.build_document_text_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_keywords_llm_main_merges_official_mpaa_when_imdb_id_set(
        mock_load_srt_cue_records_from_filepath,
        mock_build_document_text_from_cue_records,
        mock_resolve_llm_provider_name,
        mock_create_gemini_client,
        mock_write_temporary_dialogue_txt,
        mock_resolve_tags_vocabulary_filepath,
        mock_upload_gemini_file,
        mock_generate_gemini_keywords_response_text,
        mock_parse_keywords_llm_response_text,
        mock_remove_temporary_directory,
        mock_load_official_mpaa_record_from_imdb_id,
        mock_stderr,
        mock_stdout,
        mock_stdout_flush):
    """keywords_llm merges IMDb MPAA fields when --imdb-id is provided."""

    mock_load_srt_cue_records_from_filepath.return_value = [
        {"text": "Hello."},
    ]
    mock_build_document_text_from_cue_records.return_value = "Hello."
    mock_resolve_llm_provider_name.return_value = \
        vobsub.config.subtitle_keywords_llm.LLM_PROVIDER_GEMINI
    mock_create_gemini_client.return_value = mock.Mock()
    mock_resolve_tags_vocabulary_filepath.return_value = \
        "/project/asset/tags.txt"
    mock_write_temporary_dialogue_txt.return_value = (
        "/tmp/vobsub_keywords_llm_abc",
        "/tmp/vobsub_keywords_llm_abc/dialogue.txt",
    )
    mock_upload_gemini_file.side_effect = [
        mock.Mock(name="dialogue"),
        mock.Mock(name="tags"),
    ]
    mock_generate_gemini_keywords_response_text.return_value = "{}"
    mock_parse_keywords_llm_response_text.return_value = {
        "content_negative": [
            {
                "category": "Violence & Scariness",
                "description": "intense fighting.",
                "rating": "medium-high",
            },
        ],
        "content_positive": [
            {
                "category": "Positive Messages",
                "description": "family loyalty.",
                "rating": "medium",
            },
        ],
        "tags": ["crime"],
        "themes": ["vigilante justice"],
    }
    mock_load_official_mpaa_record_from_imdb_id.return_value = {
        "mpaa_explanation": (
            "Rated R for strong violence and language throughout"),
        "mpaa_rating": "R",
    }

    exit_code = vobsub.entrypoint.keywords_llm.main([
        "/path/to/scrubbed.srt",
        "--imdb-id",
        "tt2140479",
    ])

    assert \
        exit_code == 0, \
        "keywords_llm with --imdb-id should exit successfully"
    mock_load_official_mpaa_record_from_imdb_id.assert_called_once_with(
        "tt2140479")
    parsed_output = json.loads(mock_stdout.getvalue())
    assert \
        parsed_output == {
            "content_negative": [
                {
                    "category": "Violence & Scariness",
                    "description": "intense fighting.",
                    "rating": "medium-high",
                },
            ],
            "content_positive": [
                {
                    "category": "Positive Messages",
                    "description": "family loyalty.",
                    "rating": "medium",
                },
            ],
            "mpaa_explanation": (
                "Rated R for strong violence and language throughout"),
            "mpaa_rating": "R",
            "prompt": vobsub.config.subtitle_keywords_llm.KEYWORDS_LLM_PROMPT,
            "tags": ["crime"],
            "themes": ["vigilante justice"],
        }, \
        "stdout should include official IMDb MPAA fields"
    assert \
        "loading official MPAA fields from IMDb id tt2140479..." \
        in mock_stderr.getvalue(), \
        "stderr should report the IMDb MPAA lookup"
    mock_stdout_flush.assert_called()
