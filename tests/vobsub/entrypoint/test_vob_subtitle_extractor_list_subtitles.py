from unittest import mock

import vobsub.entrypoint.list_subtitles


@mock.patch("vobsub.subtitle_list_output.write_subtitle_stream_table_to_stdout")
@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_list_subtitles_main_prints_table(
        mock_load_subtitle_stream_records,
        mock_write_subtitle_stream_table_to_stdout):
    """list_subtitles subcommand loads tracks and prints the table."""

    mock_load_subtitle_stream_records.return_value = ([], mock.MagicMock())

    exit_code = vobsub.entrypoint.list_subtitles.main(["/path/to/disc", "1"])

    assert exit_code == 0
    mock_load_subtitle_stream_records.assert_called_once_with(
        "/path/to/disc",
        1)
    mock_write_subtitle_stream_table_to_stdout.assert_called_once()


@mock.patch("vobsub.subtitle_list_output.write_subtitle_stream_json_to_stdout")
@mock.patch("vobsub.subtitle_list_output.write_subtitle_stream_table_to_stdout")
@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_list_subtitles_main_writes_json_when_requested(
        mock_load_subtitle_stream_records,
        mock_write_subtitle_stream_table_to_stdout,
        mock_write_subtitle_stream_json_to_stdout):
    """list_subtitles --json writes JSON instead of the table."""

    mock_load_subtitle_stream_records.return_value = ([], mock.MagicMock())

    exit_code = vobsub.entrypoint.list_subtitles.main([
        "/path/to/disc",
        "1",
        "--json",
    ])

    assert exit_code == 0
    mock_write_subtitle_stream_json_to_stdout.assert_called_once_with([])
    mock_write_subtitle_stream_table_to_stdout.assert_not_called()
