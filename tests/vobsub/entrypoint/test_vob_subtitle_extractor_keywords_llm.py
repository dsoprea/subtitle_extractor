import io
import json
from unittest import mock

import vobsub.entrypoint.keywords_llm


@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.keywords_llm.sys.stdout", new_callable=io.StringIO)
@mock.patch(
    "vobsub.subtitle_keywords_llm.extract_keywords_llm_from_document_text")
@mock.patch("vobsub.subtitle_tags.build_document_text_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_keywords_llm_main_writes_json_dictionary_to_stdout(
        mock_load_srt_cue_records_from_filepath,
        mock_build_document_text_from_cue_records,
        mock_extract_keywords_llm_from_document_text,
        mock_stdout,
        mock_stdout_flush):
    """keywords_llm subcommand writes the LLM JSON dictionary to stdout."""

    cue_records = [
        {"text": "Hello."},
        {"text": "World."},
    ]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_build_document_text_from_cue_records.return_value = "Hello.\nWorld."
    mock_extract_keywords_llm_from_document_text.return_value = {
        "children_appropriateness_reasons": [
            "Violence.",
        ],
        "potential_dislike_reasons": "Slow pacing.",
        "tags": ["fraud"],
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
    mock_extract_keywords_llm_from_document_text.assert_called_once_with(
        "Hello.\nWorld.")
    parsed_output = json.loads(mock_stdout.getvalue())
    assert \
        parsed_output == {
            "children_appropriateness_reasons": [
                "Violence.",
            ],
            "potential_dislike_reasons": "Slow pacing.",
            "tags": ["fraud"],
            "themes": ["white collar crime"],
        }, \
        "stdout should be the sorted-keys JSON dictionary from the LLM"
    mock_stdout_flush.assert_called_once()
