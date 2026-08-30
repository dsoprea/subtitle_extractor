from unittest import mock

import vobsub.config.disc_input
import vobsub.dvd_subtitle_lsdvd
import vobsub.entrypoint.list_titles


@mock.patch("vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_title_records")
@mock.patch("vobsub.disc_input.detect_disc_kind")
def test_list_titles_main_prints_table(
        mock_detect_disc_kind,
        mock_get_dvd_title_records,
        mock_write_dvd_list_titles_table_to_stdout):
    """list_titles subcommand loads DVD titles and prints the table."""

    mock_detect_disc_kind.return_value = (
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER)
    mock_get_dvd_title_records.return_value = []

    exit_code = vobsub.entrypoint.list_titles.main(["/path/to/disc"])

    assert exit_code == 0
    mock_get_dvd_title_records.assert_called_once_with("/path/to/disc")
    mock_write_dvd_list_titles_table_to_stdout.assert_called_once_with([])


@mock.patch("vobsub.dvd_title_list_output.write_dvd_list_titles_json_to_stdout")
@mock.patch("vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_title_records")
@mock.patch("vobsub.disc_input.detect_disc_kind")
def test_list_titles_main_writes_json_when_requested(
        mock_detect_disc_kind,
        mock_get_dvd_title_records,
        mock_write_dvd_list_titles_table_to_stdout,
        mock_write_dvd_list_titles_json_to_stdout):
    """list_titles --json writes JSON instead of the table."""

    mock_detect_disc_kind.return_value = (
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER)
    mock_get_dvd_title_records.return_value = []

    exit_code = vobsub.entrypoint.list_titles.main(["/path/to/disc", "--json"])

    assert exit_code == 0
    mock_write_dvd_list_titles_json_to_stdout.assert_called_once_with([])
    mock_write_dvd_list_titles_table_to_stdout.assert_not_called()
