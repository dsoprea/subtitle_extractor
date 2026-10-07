from unittest import mock

import vobsub.config.disc_input
import vobsub.disc_title_list


@mock.patch("vobsub.bluray_playlist_mkvmerge.get_bluray_playlist_records")
@mock.patch("vobsub.disc_input.detect_disc_kind")
def test_load_disc_title_records_uses_bluray_folder_playlists(
        mock_detect_disc_kind,
        mock_get_bluray_playlist_records):
    """Blu-ray folder rips load playlists from mkvmerge."""

    mock_detect_disc_kind.return_value = (
        vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER)
    mock_get_bluray_playlist_records.return_value = ["playlist"]

    disc_title_records = vobsub.disc_title_list.load_disc_title_records(
        "/path/to/disc")

    assert disc_title_records == ["playlist"]
    mock_get_bluray_playlist_records.assert_called_once_with("/path/to/disc")


@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_title_records")
@mock.patch("vobsub.bluray_playlist_mkvmerge.try_get_bluray_playlist_records")
@mock.patch("vobsub.disc_input.detect_disc_kind")
def test_load_disc_title_records_prefers_bluray_iso_playlists(
        mock_detect_disc_kind,
        mock_try_get_bluray_playlist_records,
        mock_get_dvd_title_records):
    """Blu-ray ISO images use mkvmerge playlists before lsdvd."""

    mock_detect_disc_kind.return_value = (
        vobsub.config.disc_input.DISC_KIND_DVD_ISO)
    mock_try_get_bluray_playlist_records.return_value = ["playlist"]

    disc_title_records = vobsub.disc_title_list.load_disc_title_records(
        "/path/to/disc.iso")

    assert disc_title_records == ["playlist"]
    mock_get_dvd_title_records.assert_not_called()
