import os
from unittest import mock

import vobsub.config.disc_input
import vobsub.disc_input
import vobsub.extract_subtitle


SAMPLE_IDENTIFY_JSON = {
    "tracks": [
        {
            "id": 2,
            "type": "subtitles",
            "codec": "PGS",
            "properties": {
                "codec_id": "S_HDMV/PGS",
                "language": "en",
            },
        },
    ],
}


@mock.patch("vobsub.adapter.mkvmerge.run_identify_json")
def test_load_subtitle_stream_records_bluray_folder_identifies_mpls(
        mock_run_identify_json,
        tmp_path):
    """Blu-ray folder list_subtitles identifies the MPLS file, not bluray: with --playlist."""

    disc_root = str(tmp_path / "bluray")
    playlist_directory_path = os.path.join(disc_root, "BDMV", "PLAYLIST")
    os.makedirs(playlist_directory_path)
    first_mpls_filepath = os.path.join(playlist_directory_path, "00000.mpls")
    second_mpls_filepath = os.path.join(playlist_directory_path, "00301.mpls")
    with open(first_mpls_filepath, "wb") as handle:
        handle.write(b"")
    with open(second_mpls_filepath, "wb") as handle:
        handle.write(b"")

    mock_run_identify_json.return_value = SAMPLE_IDENTIFY_JSON

    subtitle_stream_records, disc_input = vobsub.extract_subtitle.load_subtitle_stream_records(
        disc_root,
        2)

    assert disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER
    assert len(subtitle_stream_records) == 1
    mock_run_identify_json.assert_called_once_with(
        second_mpls_filepath,
        mkvmerge_title_selection_arguments=[])


def test_build_mkvmerge_identify_invocation_bluray_folder_uses_mpls(tmp_path):
    """build_mkvmerge_identify_invocation maps title_number to sorted MPLS filepath."""

    disc_root = str(tmp_path / "bluray")
    playlist_directory_path = os.path.join(disc_root, "BDMV", "PLAYLIST")
    os.makedirs(playlist_directory_path)
    mpls_filepath = os.path.join(playlist_directory_path, "00000.mpls")
    with open(mpls_filepath, "wb") as handle:
        handle.write(b"")

    disc_input = vobsub.disc_input.DiscInput(
        disc_root,
        vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER,
        "bluray:{disc_root}".format(disc_root=disc_root),
        title_number=1)
    mkvmerge_identify_source, mkvmerge_identify_prefix_arguments = (
        vobsub.disc_input.build_mkvmerge_identify_invocation(disc_input))

    assert mkvmerge_identify_source == mpls_filepath
    assert mkvmerge_identify_prefix_arguments == []
