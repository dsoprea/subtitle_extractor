import io
import json
import os
from unittest import mock

import vobsub.entrypoint.profanity


@mock.patch("vobsub.entrypoint.profanity.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.profanity.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.subtitle_profanity.build_profanity_cue_records_from_cue_records")
@mock.patch("vobsub.subtitle_profanity.build_profanity_word_counts_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_profanity_main_writes_word_counts_json_to_stdout(
        mock_load_srt_cue_records_from_filepath,
        mock_build_profanity_word_counts_from_cue_records,
        mock_build_profanity_cue_records_from_cue_records,
        mock_stdout,
        mock_stdout_flush):
    """profanity subcommand writes word count JSON to stdout."""

    cue_records = [{"text": "What the damn hell."}]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_build_profanity_word_counts_from_cue_records.return_value = {
        "damn": 1,
        "hell": 1,
    }
    mock_build_profanity_cue_records_from_cue_records.return_value = [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn", "hell"],
    }]

    exit_code = vobsub.entrypoint.profanity.main([
        "/path/to/scrubbed.srt",
    ])

    assert exit_code == 0
    mock_load_srt_cue_records_from_filepath.assert_called_once_with(
        "/path/to/scrubbed.srt")
    mock_build_profanity_word_counts_from_cue_records.assert_called_once_with(
        cue_records)
    mock_build_profanity_cue_records_from_cue_records.assert_called_once_with(
        cue_records)
    parsed_output = json.loads(mock_stdout.getvalue())
    assert parsed_output == {
        "damn": 1,
        "hell": 1,
    }
    mock_stdout_flush.assert_called_once()


@mock.patch("vobsub.subtitle_profanity.build_profanity_cue_records_from_cue_records")
@mock.patch("vobsub.subtitle_profanity.build_profanity_word_counts_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_profanity_main_writes_profanity_jsonl_when_output_path_set(
        mock_load_srt_cue_records_from_filepath,
        mock_build_profanity_word_counts_from_cue_records,
        mock_build_profanity_cue_records_from_cue_records,
        tmp_path):
    """profanity subcommand writes profanity.jsonl when --output-path is set."""

    cue_records = [{"text": "Damn."}]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_build_profanity_word_counts_from_cue_records.return_value = {
        "damn": 1,
    }
    mock_build_profanity_cue_records_from_cue_records.return_value = [{
        "cue_number": 1,
        "start_seconds": 1.0,
        "stop_seconds": 2.0,
        "words": ["damn"],
    }]

    output_directory_path = str(tmp_path)
    profanity_jsonl_filepath = os.path.join(
        output_directory_path,
        "profanity.jsonl")

    with mock.patch("vobsub.entrypoint.profanity.sys.stdout", new_callable=io.StringIO):
        exit_code = vobsub.entrypoint.profanity.main([
            "/path/to/scrubbed.srt",
            "--output-path",
            output_directory_path,
        ])

    assert exit_code == 0

    with open(profanity_jsonl_filepath, encoding="utf-8") as handle:
        profanity_jsonl_text = handle.read()

    assert profanity_jsonl_text == (
        '{"cue_number": 1, "start_seconds": 1.0, "stop_seconds": 2.0, '
        '"words": ["damn"]}\n')


@mock.patch("vobsub.subtitle_profanity.build_profanity_cue_records_from_cue_records")
@mock.patch("vobsub.subtitle_profanity.build_profanity_word_counts_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_profanity_main_writes_empty_profanity_jsonl_when_no_profanity_found(
        mock_load_srt_cue_records_from_filepath,
        mock_build_profanity_word_counts_from_cue_records,
        mock_build_profanity_cue_records_from_cue_records,
        tmp_path):
    """profanity subcommand writes an empty profanity.jsonl when no profanity is found."""

    cue_records = [{"text": "Hello there."}]
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_build_profanity_word_counts_from_cue_records.return_value = {}
    mock_build_profanity_cue_records_from_cue_records.return_value = []

    output_directory_path = str(tmp_path)
    profanity_jsonl_filepath = os.path.join(
        output_directory_path,
        "profanity.jsonl")

    with mock.patch("vobsub.entrypoint.profanity.sys.stdout", new_callable=io.StringIO):
        exit_code = vobsub.entrypoint.profanity.main([
            "/path/to/scrubbed.srt",
            "--output-path",
            output_directory_path,
        ])

    assert exit_code == 0

    with open(profanity_jsonl_filepath, encoding="utf-8") as handle:
        profanity_jsonl_text = handle.read()

    assert profanity_jsonl_text == ""
