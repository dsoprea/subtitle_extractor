import os
from unittest import mock

import pytest

import vobsub.config.disc_input
import vobsub.config.subtitle_stream
import vobsub.disc_input
import vobsub.extract_subtitle
import vobsub.subtitle_stream


SAMPLE_IDENTIFY_JSON = {
    "tracks": [
        {
            "id": 5,
            "type": "subtitles",
            "codec": "UTF-8",
            "properties": {
                "codec_id": "S_TEXT/UTF8",
                "language": "en",
            },
        },
    ],
}

TEMP_IDENTIFY_JSON = {
    "tracks": [
        {
            "id": 0,
            "type": "subtitles",
            "codec": "UTF-8",
            "properties": {
                "codec_id": "S_TEXT/UTF8",
                "language": "en",
            },
        },
    ],
}


def _build_dvd_disc_input(disc_root):
    """Return a DVD folder DiscInput for tests."""

    return vobsub.disc_input.DiscInput(
        disc_root,
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER,
        os.path.join(disc_root, "VIDEO_TS", "VTS_01_1.VOB"),
        mkvmerge_append_sources=[os.path.join(disc_root, "VIDEO_TS", "VTS_01_2.VOB")],
        title_number=1)


def _build_utf8_subtitle_stream_record():
    """Return one UTF-8 subtitle stream record for tests."""

    return vobsub.subtitle_stream.SubtitleStreamRecord(
        track_index=0,
        mkvmerge_track_id=5,
        language="en",
        codec="UTF-8",
        codec_id="S_TEXT/UTF8",
        codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8,
        track_name="",
        forced_track=False,
        default_track=False)


def _build_vobsub_subtitle_stream_record():
    """Return one VobSub subtitle stream record for tests."""

    return vobsub.subtitle_stream.SubtitleStreamRecord(
        track_index=0,
        mkvmerge_track_id=0,
        language="en",
        codec="VobSub",
        codec_id="S_VOBSUB",
        codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB,
        track_name="English (Normal)",
        forced_track=False,
        default_track=False,
        dvd_stream_id=0x20)


@mock.patch("vobsub.adapter.mkvextract.run_extract_track")
@mock.patch("vobsub.adapter.mkvmerge.run_mux_subtitle_only")
@mock.patch("vobsub.adapter.mkvmerge.run_identify_json")
@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_extract_text_track_copies_srt(
        mock_load_subtitle_stream_records,
        mock_run_identify_json,
        mock_run_mux_subtitle_only,
        mock_run_extract_track,
        tmp_path):
    """Text UTF-8 track copies mkvextract SRT to final output."""

    disc_root = str(tmp_path / "bluray")
    output_directory_path = str(tmp_path / "out")
    playlist_directory_path = os.path.join(disc_root, "BDMV", "PLAYLIST")
    os.makedirs(playlist_directory_path)
    mpls_filepath = os.path.join(playlist_directory_path, "00000.mpls")
    with open(mpls_filepath, "wb") as handle:
        handle.write(b"")
    os.makedirs(output_directory_path)

    bluray_disc_input = vobsub.disc_input.DiscInput(
        disc_root,
        vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER,
        "bluray:{disc_root}".format(disc_root=disc_root),
        title_number=1)
    mock_load_subtitle_stream_records.return_value = (
        [_build_utf8_subtitle_stream_record()],
        bluray_disc_input)
    mock_run_identify_json.return_value = TEMP_IDENTIFY_JSON

    def _create_extracted_srt(input_mkv_filepath, track_id, output_prefix):
        extracted_srt_filepath = "{output_prefix}.srt".format(
            output_prefix=output_prefix)
        with open(extracted_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write("1\n00:00:01,000 --> 00:00:02,000\nHello\n")

    mock_run_extract_track.side_effect = _create_extracted_srt

    output_srt_filepath = vobsub.extract_subtitle.extract_subtitle_track(
        disc_root,
        1,
        output_directory_path,
        0)

    assert output_srt_filepath == os.path.join(output_directory_path, "en_0.srt")
    assert os.path.isfile(output_srt_filepath)
    mock_run_mux_subtitle_only.assert_called_once_with(
        mpls_filepath,
        os.path.join(output_directory_path, ".vobsub_temp_0.mkv"),
        5,
        mkvmerge_append_sources=[],
        mkvmerge_title_selection_arguments=[])


@mock.patch("vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt")
@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_extract_vobsub_calls_subtile_ocr(
        mock_load_subtitle_stream_records,
        mock_extract_dvd_subtitle_to_srt,
        tmp_path):
    """VobSub track invokes per-VOB DVD subtitle extraction."""

    disc_root = str(tmp_path / "dvd")
    output_directory_path = str(tmp_path / "out")
    os.makedirs(disc_root)
    os.makedirs(output_directory_path)

    dvd_disc_input = _build_dvd_disc_input(disc_root)
    mock_load_subtitle_stream_records.return_value = (
        [_build_vobsub_subtitle_stream_record()],
        dvd_disc_input)

    def _write_srt(
            disc_input,
            dvd_stream_id,
            output_srt_filepath,
            *,
            tesseract_language,
            keep_intermediate=False,
            show_progress=True,
            per_vob_output_directory_path=None):
        with open(output_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write("1\n00:00:01,000 --> 00:00:02,000\nOCR\n")

    mock_extract_dvd_subtitle_to_srt.side_effect = _write_srt

    output_srt_filepath = vobsub.extract_subtitle.extract_subtitle_track(
        disc_root,
        1,
        output_directory_path,
        0)

    assert os.path.isfile(output_srt_filepath)
    mock_extract_dvd_subtitle_to_srt.assert_called_once_with(
        dvd_disc_input,
        0x20,
        os.path.join(output_directory_path, "en_0.srt"),
        tesseract_language="eng",
        keep_intermediate=False,
        show_progress=True,
        per_vob_output_directory_path=None)


@mock.patch("vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt")
@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_extract_subtitle_track_creates_output_path_directories(
        mock_load_subtitle_stream_records,
        mock_extract_dvd_subtitle_to_srt,
        tmp_path):
    """output_path creates OUTPUT_PATH and OUTPUT_PATH/per_vob before DVD extract."""

    disc_root = str(tmp_path / "dvd")
    work_directory_path = str(tmp_path / "work")
    output_path = str(tmp_path / "artifact")
    os.makedirs(disc_root)
    os.makedirs(work_directory_path)

    dvd_disc_input = _build_dvd_disc_input(disc_root)
    mock_load_subtitle_stream_records.return_value = (
        [_build_vobsub_subtitle_stream_record()],
        dvd_disc_input)
    mock_extract_dvd_subtitle_to_srt.return_value = os.path.join(
        work_directory_path,
        "en_0.srt")

    vobsub.extract_subtitle.extract_subtitle_track(
        disc_root,
        1,
        work_directory_path,
        0,
        output_path=output_path)

    assert os.path.isdir(output_path)
    assert os.path.isdir(os.path.join(output_path, "per_vob"))
    mock_extract_dvd_subtitle_to_srt.assert_called_once_with(
        dvd_disc_input,
        0x20,
        os.path.join(work_directory_path, "en_0.srt"),
        tesseract_language="eng",
        keep_intermediate=False,
        show_progress=True,
        per_vob_output_directory_path=os.path.join(output_path, "per_vob"))


@mock.patch("vobsub.adapter.pgsocr.run_pgsocr")
@mock.patch("vobsub.adapter.mkvextract.run_extract_track")
@mock.patch("vobsub.adapter.mkvmerge.run_mux_subtitle_only")
@mock.patch("vobsub.adapter.mkvmerge.run_identify_json")
@mock.patch("vobsub.disc_input.classify_disc_root")
def test_extract_pgs_calls_pgsocr(
        mock_classify_disc_root,
        mock_run_identify_json,
        mock_run_mux_subtitle_only,
        mock_run_extract_track,
        mock_run_pgsocr,
        tmp_path):
    """PGS track invokes pgsocr."""

    disc_root = str(tmp_path / "bluray")
    output_directory_path = str(tmp_path / "out")
    playlist_directory_path = os.path.join(disc_root, "BDMV", "PLAYLIST")
    os.makedirs(playlist_directory_path)
    mpls_filepath = os.path.join(playlist_directory_path, "00000.mpls")
    with open(mpls_filepath, "wb") as handle:
        handle.write(b"")
    os.makedirs(output_directory_path)

    pgs_identify_json = {
        "tracks": [
            {
                "id": 4,
                "type": "subtitles",
                "codec": "PGS",
                "properties": {
                    "codec_id": "S_HDMV/PGS",
                    "language": "en",
                },
            },
        ],
    }

    mock_classify_disc_root.return_value = vobsub.disc_input.DiscInput(
        disc_root,
        "bluray_folder",
        "bluray:{disc_root}".format(disc_root=disc_root),
        title_number=1)
    mock_run_identify_json.side_effect = [
        pgs_identify_json,
        TEMP_IDENTIFY_JSON,
    ]

    def _create_extracted_sup(input_mkv_filepath, track_id, output_prefix):
        sup_filepath = "{output_prefix}.sup".format(output_prefix=output_prefix)
        with open(sup_filepath, "wb") as handle:
            handle.write(b"sup")

    mock_run_extract_track.side_effect = _create_extracted_sup

    def _write_pgsocr_srt(sup_filepath, output_directory_path, ocr_language):
        sup_basename = os.path.basename(sup_filepath)
        sup_stem, _ = os.path.splitext(sup_basename)
        srt_filepath = os.path.join(
            output_directory_path,
            "{sup_stem}.srt".format(sup_stem=sup_stem))
        with open(srt_filepath, "w", encoding="utf-8") as handle:
            handle.write("1\n00:00:01,000 --> 00:00:02,000\nPGS\n")

    mock_run_pgsocr.side_effect = _write_pgsocr_srt

    output_srt_filepath = vobsub.extract_subtitle.extract_subtitle_track(
        disc_root,
        1,
        output_directory_path,
        0)

    assert os.path.isfile(output_srt_filepath)
    mock_run_pgsocr.assert_called_once()


def test_find_extracted_filepath_resolves_extensionless_mkvextract_pgs(tmp_path):
    """PGS demux may omit the .sup suffix on the mkvextract output path."""

    work_directory_path = tmp_path / "work"
    work_directory_path.mkdir()
    prefix_filepath = work_directory_path / "vobsub_extract_0"
    prefix_filepath.write_bytes(b"sup-bytes")

    resolved_sup_filepath = vobsub.extract_subtitle._find_extracted_filepath(
        str(work_directory_path),
        0,
        ".sup")

    assert resolved_sup_filepath == str(prefix_filepath)


@mock.patch("vobsub.extract_subtitle.load_subtitle_stream_records")
def test_extract_rejects_track_number_out_of_range(
        mock_load_subtitle_stream_records,
        tmp_path):
    """extract fails when track_number is out of range."""

    disc_root = str(tmp_path / "dvd")
    output_directory_path = str(tmp_path / "out")
    os.makedirs(disc_root)

    mock_load_subtitle_stream_records.return_value = (
        [_build_utf8_subtitle_stream_record()],
        _build_dvd_disc_input(disc_root))

    with pytest.raises(ValueError, match="track_number out of range"):
        vobsub.extract_subtitle.extract_subtitle_track(
            disc_root,
            1,
            output_directory_path,
            3)
