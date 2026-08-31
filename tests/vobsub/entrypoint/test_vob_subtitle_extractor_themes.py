import io
import json
import os
from unittest import mock

import vobsub.entrypoint.themes


@mock.patch("vobsub.entrypoint.themes.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.themes.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.subtitle_themes.extract_themes_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_themes_main_writes_plain_theme_lines_to_stdout(
        mock_load_srt_cue_records_from_filepath,
        mock_extract_themes_from_cue_records,
        mock_stdout,
        mock_stdout_flush):
  """themes subcommand writes one theme per line on stdout."""

  mock_load_srt_cue_records_from_filepath.return_value = [
      {"text": "Hello."},
      {"text": "World."},
  ]
  mock_extract_themes_from_cue_records.return_value = [
      ("financial fraud", 0.62),
      ("autism support", 0.51),
  ]

  exit_code = vobsub.entrypoint.themes.main([
      "/path/to/scrubbed.srt",
      "--top",
      "10",
  ])

  assert exit_code == 0
  mock_load_srt_cue_records_from_filepath.assert_called_once_with(
      "/path/to/scrubbed.srt")
  mock_extract_themes_from_cue_records.assert_called_once_with(
      mock_load_srt_cue_records_from_filepath.return_value,
      top_n=10)
  assert mock_stdout.getvalue() == "financial fraud\nautism support\n\n"
  mock_stdout_flush.assert_called_once()


@mock.patch("vobsub.entrypoint.themes.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.themes.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.subtitle_themes.extract_themes_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_themes_main_writes_json_array_to_stdout(
        mock_load_srt_cue_records_from_filepath,
        mock_extract_themes_from_cue_records,
        mock_stdout,
        mock_stdout_flush):
  """themes subcommand writes JSON theme records when --json is set."""

  mock_load_srt_cue_records_from_filepath.return_value = [
      {"text": "Hello."},
  ]
  mock_extract_themes_from_cue_records.return_value = [
      ("financial fraud", 0.62),
  ]

  exit_code = vobsub.entrypoint.themes.main([
      "/path/to/scrubbed.srt",
      "--json",
  ])

  assert exit_code == 0
  parsed_output = json.loads(mock_stdout.getvalue())
  assert parsed_output == [
      {"theme": "financial fraud", "score": 0.62},
  ]
  mock_stdout_flush.assert_called_once()


@mock.patch("vobsub.subtitle_themes.extract_themes_from_cue_records")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
def test_themes_main_writes_plain_txt_when_output_path_set(
        mock_load_srt_cue_records_from_filepath,
        mock_extract_themes_from_cue_records,
        tmp_path):
  """themes subcommand writes contiguous dialogue body to plain.txt."""

  mock_load_srt_cue_records_from_filepath.return_value = [
      {"text": "First cue."},
      {"text": "Second cue."},
  ]
  mock_extract_themes_from_cue_records.return_value = []

  output_directory_path = str(tmp_path)
  plain_txt_filepath = os.path.join(
      output_directory_path,
      "plain.txt")

  with mock.patch("vobsub.entrypoint.themes.sys.stdout", new_callable=io.StringIO):
    exit_code = vobsub.entrypoint.themes.main([
        "/path/to/scrubbed.srt",
        "--output-path",
        output_directory_path,
    ])

  assert exit_code == 0

  with open(plain_txt_filepath, encoding="utf-8") as handle:
    plain_txt_text = handle.read()

  assert plain_txt_text == "First cue.\nSecond cue."
