import os

import pytest

import vobsub.config.disc_input
import vobsub.disc_input


def test_classify_dvd_folder(tmp_path):
    """DVD folder with VIDEO_TS uses the main title VOB for mkvmerge."""

    disc_root = str(tmp_path / "MyDvd")
    video_ts_path = os.path.join(disc_root, "VIDEO_TS")
    os.makedirs(video_ts_path)
    first_vob_filepath = os.path.join(video_ts_path, "VTS_01_1.VOB")
    second_vob_filepath = os.path.join(video_ts_path, "VTS_01_2.VOB")
    with open(first_vob_filepath, "wb") as handle:
        handle.write(b"")
    with open(second_vob_filepath, "wb") as handle:
        handle.write(b"")

    disc_input = vobsub.disc_input.classify_disc_root(disc_root, 1)

    assert disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_FOLDER
    assert disc_input.title_number == 1
    assert disc_input.mkvmerge_source == first_vob_filepath
    assert disc_input.mkvmerge_append_sources == [second_vob_filepath]


def test_classify_bluray_folder(tmp_path):
    """Blu-ray folder with BDMV uses bluray: mkvmerge source."""

    disc_root = str(tmp_path / "MyBluray")
    bdmv_path = os.path.join(disc_root, "BDMV")
    os.makedirs(bdmv_path)

    disc_input = vobsub.disc_input.classify_disc_root(disc_root, 1)

    assert disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER
    assert disc_input.mkvmerge_source == "bluray:{disc_root}".format(
        disc_root=disc_root)


def test_build_mkvmerge_mux_invocation_bluray_folder_uses_mpls(tmp_path):
    """Blu-ray mux uses MPLS filepath; mkvmerge no longer accepts --playlist."""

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
    mkvmerge_mux_source, mkvmerge_mux_prefix_arguments = (
        vobsub.disc_input.build_mkvmerge_mux_invocation(disc_input))

    assert mkvmerge_mux_source == mpls_filepath
    assert mkvmerge_mux_prefix_arguments == []


def test_classify_dvd_iso(tmp_path):
    """ISO file is classified as dvd_iso."""

    iso_filepath = str(tmp_path / "disc.iso")
    with open(iso_filepath, "wb") as handle:
        handle.write(b"")

    disc_input = vobsub.disc_input.classify_disc_root(iso_filepath, 1)

    assert disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_ISO
    assert disc_input.mkvmerge_source == iso_filepath


def test_reject_mkv_file(tmp_path):
    """MKV files are rejected as disc input."""

    mkv_filepath = str(tmp_path / "movie.mkv")
    with open(mkv_filepath, "wb") as handle:
        handle.write(b"")

    with pytest.raises(ValueError, match="MKV is not accepted"):
        vobsub.disc_input.classify_disc_root(mkv_filepath, 1)


def test_reject_plain_directory(tmp_path):
    """Directories without VIDEO_TS or BDMV are rejected."""

    disc_root = str(tmp_path / "not_a_disc")
    os.makedirs(disc_root)

    with pytest.raises(ValueError, match="not a DVD or Blu-ray rip"):
        vobsub.disc_input.classify_disc_root(disc_root, 1)


def test_classify_dvd_folder_with_title_number(tmp_path):
    """DVD folder honors an explicit title number for mkvmerge VOB sources."""

    disc_root = str(tmp_path / "MyDvd")
    video_ts_path = os.path.join(disc_root, "VIDEO_TS")
    os.makedirs(video_ts_path)
    title_one_vob_filepath = os.path.join(video_ts_path, "VTS_01_1.VOB")
    title_four_vob_filepath = os.path.join(video_ts_path, "VTS_04_1.VOB")
    with open(title_one_vob_filepath, "wb") as handle:
        handle.write(b"")
    with open(title_four_vob_filepath, "wb") as handle:
        handle.write(b"")

    disc_input = vobsub.disc_input.classify_disc_root(disc_root, 4)

    assert disc_input.title_number == 4
    assert disc_input.mkvmerge_source == title_four_vob_filepath
    assert disc_input.mkvmerge_append_sources == []


def test_resolve_dvd_title_number_rejects_missing_title(tmp_path):
    """Explicit DVD title numbers must exist on the rip."""

    disc_root = str(tmp_path / "MyDvd")
    video_ts_path = os.path.join(disc_root, "VIDEO_TS")
    os.makedirs(video_ts_path)
    title_one_vob_filepath = os.path.join(video_ts_path, "VTS_01_1.VOB")
    with open(title_one_vob_filepath, "wb") as handle:
        handle.write(b"")

    with pytest.raises(ValueError, match="title 9 does not exist"):
        vobsub.disc_input.resolve_dvd_title_number(
            disc_root,
            9,
            vobsub.config.disc_input.DISC_KIND_DVD_FOLDER)


def test_discover_dvd_ifo_filepath_for_selected_title(tmp_path):
    """discover_dvd_ifo_filepath prefers the selected title IFO."""

    disc_root = str(tmp_path / "dvd")
    video_ts_path = os.path.join(disc_root, "VIDEO_TS")
    os.makedirs(video_ts_path)
    title_four_ifo_filepath = os.path.join(video_ts_path, "VTS_04_0.IFO")
    title_one_vob_filepath = os.path.join(video_ts_path, "VTS_01_1.VOB")
    title_four_vob_filepath = os.path.join(video_ts_path, "VTS_04_1.VOB")
    with open(title_four_ifo_filepath, "wb") as handle:
        handle.write(b"")
    with open(title_one_vob_filepath, "wb") as handle:
        handle.write(b"")
    with open(title_four_vob_filepath, "wb") as handle:
        handle.write(b"")

    disc_input = vobsub.disc_input.classify_disc_root(disc_root, 4)
    discovered_ifo_filepath = vobsub.disc_input.discover_dvd_ifo_filepath(disc_input)

    assert discovered_ifo_filepath == title_four_ifo_filepath


def test_discover_dvd_ifo_filepath(tmp_path):
    """discover_dvd_ifo_filepath returns VTS_01_0.IFO when present."""

    disc_root = str(tmp_path / "dvd")
    video_ts_path = os.path.join(disc_root, "VIDEO_TS")
    os.makedirs(video_ts_path)
    ifo_filepath = os.path.join(video_ts_path, "VTS_01_0.IFO")
    with open(ifo_filepath, "wb") as handle:
        handle.write(b"")
    title_vob_filepath = os.path.join(video_ts_path, "VTS_01_1.VOB")
    with open(title_vob_filepath, "wb") as handle:
        handle.write(b"")

    disc_input = vobsub.disc_input.classify_disc_root(disc_root, 1)
    discovered_ifo_filepath = vobsub.disc_input.discover_dvd_ifo_filepath(disc_input)

    assert discovered_ifo_filepath == ifo_filepath
