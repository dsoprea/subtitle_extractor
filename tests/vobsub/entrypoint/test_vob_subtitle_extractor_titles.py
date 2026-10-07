from unittest import mock

import vobsub.entrypoint.titles


@mock.patch("vobsub.dvd_title_list_output.write_dvd_title_table_to_stdout")
@mock.patch("vobsub.disc_title_list.load_disc_title_records")
def test_titles_main_prints_table(
        mock_load_disc_title_records,
        mock_write_dvd_title_table_to_stdout):
    """titles subcommand loads disc titles and prints the table."""

    mock_load_disc_title_records.return_value = []

    exit_code = vobsub.entrypoint.titles.main(["/path/to/disc"])

    assert exit_code == 0
    mock_load_disc_title_records.assert_called_once_with("/path/to/disc")
    mock_write_dvd_title_table_to_stdout.assert_called_once_with([])
