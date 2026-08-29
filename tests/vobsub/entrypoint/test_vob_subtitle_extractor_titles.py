from unittest import mock

import vobsub.dvd_subtitle_lsdvd
import vobsub.entrypoint.titles


@mock.patch("vobsub.dvd_title_list_output.write_dvd_title_table_to_stdout")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_title_records")
@mock.patch("vobsub.disc_input.classify_disc_root")
def test_titles_main_prints_table(
        mock_classify_disc_root,
        mock_get_dvd_title_records,
        mock_write_dvd_title_table_to_stdout):
    """titles subcommand loads DVD titles and prints the table."""

    mock_classify_disc_root.return_value = mock.MagicMock(
        disc_root="/path/to/disc",
        disc_kind="dvd_folder")
    mock_get_dvd_title_records.return_value = []

    exit_code = vobsub.entrypoint.titles.main(["/path/to/disc"])

    assert exit_code == 0
    mock_get_dvd_title_records.assert_called_once_with("/path/to/disc")
    mock_write_dvd_title_table_to_stdout.assert_called_once_with([])
