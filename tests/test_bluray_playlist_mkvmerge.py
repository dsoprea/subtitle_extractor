import os
from unittest import mock

import pytest

import vobsub.bluray_playlist_mkvmerge


SAMPLE_IDENTIFY_JSON = {
    "file_name": "/disc/BDMV/PLAYLIST/00000.mpls",
    "container": {
        "properties": {
            "playlist_duration": 3472535000000,
            "playlist_chapters": 12,
        },
    },
    "chapters": [
        {"num_entries": 12},
    ],
    "tracks": [
        {
            "type": "video",
            "properties": {
                "pixel_dimensions": "1920x1080",
                "format": "MPEG-4p",
            },
        },
        {
            "type": "subtitles",
            "properties": {},
        },
        {
            "type": "subtitles",
            "properties": {},
        },
    ],
}


@mock.patch("vobsub.adapter.mkvmerge.run_identify_json")
def test_get_bluray_playlist_records_marks_longest_playlist(
        mock_run_identify_json,
        tmp_path):
    """Blu-ray playlist listing identifies each MPLS file and marks main feature."""

    disc_root = str(tmp_path / "bluray")
    playlist_directory_path = os.path.join(disc_root, "BDMV", "PLAYLIST")
    os.makedirs(playlist_directory_path)
    first_mpls_filepath = os.path.join(playlist_directory_path, "00000.mpls")
    second_mpls_filepath = os.path.join(playlist_directory_path, "00301.mpls")
    with open(first_mpls_filepath, "wb") as handle:
        handle.write(b"")
    with open(second_mpls_filepath, "wb") as handle:
        handle.write(b"")

    short_identify_json = {
        "file_name": second_mpls_filepath,
        "container": {
            "properties": {
                "playlist_duration": 60000000000,
                "playlist_chapters": 1,
            },
        },
        "chapters": [],
        "tracks": [
            {
                "type": "video",
                "properties": {
                    "pixel_dimensions": "1920x1080",
                },
            },
        ],
    }

    mock_run_identify_json.side_effect = [
        SAMPLE_IDENTIFY_JSON,
        short_identify_json,
    ]

    bluray_playlist_records = (
        vobsub.bluray_playlist_mkvmerge.get_bluray_playlist_records(disc_root))

    assert len(bluray_playlist_records) == 2
    assert bluray_playlist_records[0].title_number == 1
    assert bluray_playlist_records[0].playlist_mpls_name == "00000.mpls"
    assert bluray_playlist_records[0].chapter_count == 12
    assert bluray_playlist_records[0].subpicture_count == 2
    assert bluray_playlist_records[0].video_width == 1920
    assert bluray_playlist_records[0].is_longest_track is True
    assert bluray_playlist_records[1].title_number == 2
    assert bluray_playlist_records[1].is_longest_track is False

    mock_run_identify_json.assert_any_call(first_mpls_filepath)
    mock_run_identify_json.assert_any_call(second_mpls_filepath)


def test_get_bluray_playlist_records_raises_when_no_playlists(tmp_path):
    """Blu-ray listing fails when the rip has no MPLS playlists."""

    disc_root = str(tmp_path / "bluray")
    os.makedirs(os.path.join(disc_root, "BDMV", "PLAYLIST"))

    with pytest.raises(ValueError, match="no Blu-ray playlists found"):
        vobsub.bluray_playlist_mkvmerge.get_bluray_playlist_records(disc_root)
