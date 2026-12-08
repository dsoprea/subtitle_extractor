from unittest import mock

import vobsub.entrypoint.list_titles



@mock.patch("vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout")
@mock.patch("vobsub.disc_title_list.load_disc_title_records")
def test_list_titles_main_prints_table(
        mock_load_disc_title_records,
        mock_write_dvd_list_titles_table_to_stdout):
    """list_titles subcommand loads disc titles and prints the table."""

    mock_load_disc_title_records.return_value = []

    exit_code = vobsub.entrypoint.list_titles.main(["/path/to/disc"])

    assert exit_code == 0
    mock_load_disc_title_records.assert_called_once_with("/path/to/disc")
    mock_write_dvd_list_titles_table_to_stdout.assert_called_once_with([])


@mock.patch("vobsub.dvd_title_list_output.write_dvd_list_titles_json_to_stdout")
@mock.patch("vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout")
@mock.patch("vobsub.disc_title_list.load_disc_title_records")
def test_list_titles_main_writes_json_when_requested(
        mock_load_disc_title_records,
        mock_write_dvd_list_titles_table_to_stdout,
        mock_write_dvd_list_titles_json_to_stdout):
    """list_titles --json writes JSON instead of the table."""

    mock_load_disc_title_records.return_value = []

    exit_code = vobsub.entrypoint.list_titles.main(["/path/to/disc", "--json"])

    assert exit_code == 0
    mock_write_dvd_list_titles_json_to_stdout.assert_called_once_with([])
    mock_write_dvd_list_titles_table_to_stdout.assert_not_called()
