from unittest import mock

import vobsub.config.disc_input
import vobsub.dvd_subtitle_lsdvd
import vobsub.entrypoint.list_chapters


@mock.patch("vobsub.dvd_chapter_list_output.write_dvd_chapter_table_to_stdout")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_chapter_records")
@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
def test_list_chapters_main_prints_table(
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number,
        mock_get_dvd_chapter_records,
        mock_write_dvd_chapter_table_to_stdout):
    """list_chapters subcommand loads DVD chapters and prints the table."""

    mock_detect_disc_kind.return_value = (
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER)
    mock_get_dvd_chapter_records.return_value = []

    exit_code = vobsub.entrypoint.list_chapters.main(["/path/to/disc", "1"])

    assert exit_code == 0
    mock_resolve_dvd_title_number.assert_called_once_with(
        "/path/to/disc",
        1,
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER)
    mock_get_dvd_chapter_records.assert_called_once_with("/path/to/disc", 1)
    mock_write_dvd_chapter_table_to_stdout.assert_called_once_with([])


@mock.patch("vobsub.dvd_chapter_list_output.write_dvd_chapter_jsonl_to_stdout")
@mock.patch("vobsub.dvd_chapter_list_output.write_dvd_chapter_table_to_stdout")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_chapter_records")
@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
def test_list_chapters_main_writes_jsonl_when_requested(
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number,
        mock_get_dvd_chapter_records,
        mock_write_dvd_chapter_table_to_stdout,
        mock_write_dvd_chapter_jsonl_to_stdout):
    """list_chapters --jsonl writes JSON Lines instead of the table."""

    mock_detect_disc_kind.return_value = (
        vobsub.config.disc_input.DISC_KIND_DVD_ISO)
    mock_get_dvd_chapter_records.return_value = []

    exit_code = vobsub.entrypoint.list_chapters.main(
        ["/path/to/disc.iso", "2", "--jsonl"])

    assert exit_code == 0
    mock_write_dvd_chapter_jsonl_to_stdout.assert_called_once_with([])
    mock_write_dvd_chapter_table_to_stdout.assert_not_called()
