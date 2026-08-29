from unittest import mock

import vobsub.entrypoint.list


@mock.patch("vobsub.subtitle_list_output.write_subtitle_stream_table_to_stdout")
@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_list_main_prints_table(
        mock_load_subtitle_stream_records,
        mock_write_subtitle_stream_table_to_stdout):
    """list subcommand loads tracks and prints the table."""

    mock_load_subtitle_stream_records.return_value = ([], mock.MagicMock())

    exit_code = vobsub.entrypoint.list.main(["/path/to/disc"])

    assert exit_code == 0
    mock_load_subtitle_stream_records.assert_called_once_with(
        "/path/to/disc",
        title_number=None)
    mock_write_subtitle_stream_table_to_stdout.assert_called_once()
