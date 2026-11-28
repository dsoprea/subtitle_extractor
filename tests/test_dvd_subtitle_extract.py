import json
import os
import shutil
from unittest import mock

import vobsub.disc_input
import vobsub.dvd_subtitle_extract
import vobsub.srt_timing


def _build_dvd_disc_input(disc_root, title_vob_filepaths):
    """Return a DVD folder DiscInput spanning the given title VOB filepaths."""

    return vobsub.disc_input.DiscInput(
        disc_root,
        "dvd_folder",
        title_vob_filepaths[0],
        mkvmerge_append_sources=title_vob_filepaths[1:],
        title_number=1)


@mock.patch("vobsub.adapter.ffprobe.get_vob_video_duration_seconds", return_value=None)
@mock.patch("vobsub.srt_timing.trim_srt_file_to_playback_end")
@mock.patch("vobsub.srt_timing.merge_srt_files")
@mock.patch("vobsub.srt_timing.shift_srt_file_timestamps")
@mock.patch("vobsub.srt_timing.repair_srt_timestamp_discontinuities")
@mock.patch(
    "vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds",
    return_value=39.139)
@mock.patch("vobsub.adapter.subtile_ocr.run_subtile_ocr")
@mock.patch("vobsub.adapter.mkvextract.run_extract_track")
@mock.patch("vobsub.adapter.ffmpeg.run_extract_dvd_subtitle_stream")
@mock.patch("vobsub.adapter.ffprobe.vob_filepath_has_dvd_subtitle_stream", return_value=True)
@mock.patch("vobsub.adapter.ffprobe.compute_title_vob_playback_offsets")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_feature_subtitle_end_seconds", return_value=100.0)
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_title_length_seconds", return_value=200.0)
def test_extract_dvd_subtitle_to_srt_writes_per_vob_srt_with_video_sync_shift(
        mock_get_title_length_seconds,
        mock_get_dvd_feature_subtitle_end_seconds,
        mock_compute_title_vob_playback_offsets,
        mock_vob_filepath_has_dvd_subtitle_stream,
        mock_run_extract_dvd_subtitle_stream,
        mock_run_extract_track,
        mock_run_subtile_ocr,
        mock_get_dvd_subtitle_stream_video_sync_offset_seconds,
        mock_repair_srt_timestamp_discontinuities,
        mock_shift_srt_file_timestamps,
        mock_merge_srt_files,
        mock_trim_srt_file_to_playback_end,
        mock_get_vob_video_duration_seconds,
        tmp_path):
    """Per-VOB SRT repairs OCR PTS jumps, shifts by format sync, then trims."""

    disc_root = str(tmp_path / "dvd")
    output_directory_path = str(tmp_path / "work")
    output_path = str(tmp_path / "output")
    per_vob_output_directory_path = os.path.join(output_path, "per_vob")
    os.makedirs(output_directory_path)
    first_vob_filepath = os.path.join(disc_root, "VIDEO_TS", "VTS_01_1.VOB")
    os.makedirs(os.path.dirname(first_vob_filepath))
    open(first_vob_filepath, "wb").close()

    dvd_disc_input = _build_dvd_disc_input(disc_root, [first_vob_filepath])
    mock_compute_title_vob_playback_offsets.return_value = [
        (first_vob_filepath, 0.0),
    ]

    def _write_local_segment_srt(idx_filepath, segment_srt_filepath, tesseract_language):
        with open(segment_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write("raw segment\n")

    def _repair_segment_srt(input_srt_filepath, output_srt_filepath, max_continuous_gap_seconds=None):
        if input_srt_filepath == output_srt_filepath:
            return

        shutil.copyfile(input_srt_filepath, output_srt_filepath)

    def _shift_segment_srt(input_srt_filepath, offset_seconds, output_srt_filepath):
        with open(output_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "shifted {offset_seconds}\n".format(
                    offset_seconds=offset_seconds))

    mock_run_subtile_ocr.side_effect = _write_local_segment_srt
    mock_repair_srt_timestamp_discontinuities.side_effect = _repair_segment_srt
    mock_shift_srt_file_timestamps.side_effect = _shift_segment_srt

    output_srt_filepath = os.path.join(output_directory_path, "en_0.srt")
    vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt(
        dvd_disc_input,
        0x20,
        output_srt_filepath,
        tesseract_language="eng",
        show_progress=False,
        per_vob_output_directory_path=per_vob_output_directory_path)

    per_vob_srt_filepath = os.path.join(
        per_vob_output_directory_path,
        "VTS_01_1.srt")

    with open(per_vob_srt_filepath, encoding="utf-8") as handle:
        assert handle.read() == "shifted 39.139\n"

    metadata_filepath = os.path.join(output_path, "metadata.json")

    with open(metadata_filepath, encoding="utf-8") as handle:
        metadata = json.load(handle)

    assert metadata == {
        "video_sync_shifts_by_vob": {
            first_vob_filepath: 39.139,
        },
    }

    mock_get_dvd_subtitle_stream_video_sync_offset_seconds.assert_called_once_with(
        first_vob_filepath,
        0x20)

    assert mock_repair_srt_timestamp_discontinuities.call_count == 2

    per_vob_repair_call = mock_repair_srt_timestamp_discontinuities.call_args_list[0]
    assert per_vob_repair_call.args[2] == vobsub.srt_timing._MAX_SRT_CONTINUOUS_GAP_SECONDS

    per_vob_shift_call = mock_shift_srt_file_timestamps.call_args_list[0]
    assert per_vob_shift_call.args[1] == 39.139
    assert per_vob_shift_call.args[2] == per_vob_srt_filepath

    merged_shift_call = mock_shift_srt_file_timestamps.call_args_list[1]
    assert merged_shift_call.args[1] == 39.139


@mock.patch("vobsub.adapter.ffprobe.get_vob_video_duration_seconds", return_value=None)
@mock.patch("vobsub.srt_timing.trim_srt_file_to_playback_end")
@mock.patch("vobsub.srt_timing.merge_srt_files")
@mock.patch("vobsub.srt_timing.shift_srt_file_timestamps")
@mock.patch("vobsub.srt_timing.repair_srt_timestamp_discontinuities")
@mock.patch(
    "vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds")
@mock.patch("vobsub.adapter.subtile_ocr.run_subtile_ocr")
@mock.patch("vobsub.adapter.mkvextract.run_extract_track")
@mock.patch("vobsub.adapter.ffmpeg.run_extract_dvd_subtitle_stream")
@mock.patch("vobsub.adapter.ffprobe.vob_filepath_has_dvd_subtitle_stream", return_value=True)
@mock.patch("vobsub.adapter.ffprobe.compute_title_vob_playback_offsets")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_feature_subtitle_end_seconds", return_value=3600.0)
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_title_length_seconds", return_value=3600.0)
def test_extract_dvd_subtitle_to_srt_merges_with_playback_plus_video_sync_offsets(
        mock_get_title_length_seconds,
        mock_get_dvd_feature_subtitle_end_seconds,
        mock_compute_title_vob_playback_offsets,
        mock_vob_filepath_has_dvd_subtitle_stream,
        mock_run_extract_dvd_subtitle_stream,
        mock_run_extract_track,
        mock_run_subtile_ocr,
        mock_get_dvd_subtitle_stream_video_sync_offset_seconds,
        mock_repair_srt_timestamp_discontinuities,
        mock_shift_srt_file_timestamps,
        mock_merge_srt_files,
        mock_trim_srt_file_to_playback_end,
        mock_get_vob_video_duration_seconds,
        tmp_path):
    """Merged title SRT shifts each VOB by playback offset plus format sync."""

    disc_root = str(tmp_path / "dvd")
    output_directory_path = str(tmp_path / "work")
    os.makedirs(output_directory_path)
    first_vob_filepath = os.path.join(disc_root, "VIDEO_TS", "VTS_01_1.VOB")
    second_vob_filepath = os.path.join(disc_root, "VIDEO_TS", "VTS_01_2.VOB")
    os.makedirs(os.path.dirname(first_vob_filepath))
    open(first_vob_filepath, "wb").close()
    open(second_vob_filepath, "wb").close()

    dvd_disc_input = _build_dvd_disc_input(
        disc_root,
        [first_vob_filepath, second_vob_filepath])
    mock_compute_title_vob_playback_offsets.return_value = [
        (first_vob_filepath, 0.0),
        (second_vob_filepath, 1196.162),
    ]
    mock_get_dvd_subtitle_stream_video_sync_offset_seconds.side_effect = [
        39.139,
        0.538,
    ]

    def _write_local_segment_srt(idx_filepath, segment_srt_filepath, tesseract_language):
        with open(segment_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write("raw segment\n")

    def _repair_segment_srt(input_srt_filepath, output_srt_filepath, max_continuous_gap_seconds=None):
        if input_srt_filepath == output_srt_filepath:
            return

        shutil.copyfile(input_srt_filepath, output_srt_filepath)

    def _shift_segment_srt(input_srt_filepath, offset_seconds, output_srt_filepath):
        with open(output_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "shifted {offset_seconds}\n".format(
                    offset_seconds=offset_seconds))

    mock_run_subtile_ocr.side_effect = _write_local_segment_srt
    mock_repair_srt_timestamp_discontinuities.side_effect = _repair_segment_srt
    mock_shift_srt_file_timestamps.side_effect = _shift_segment_srt

    output_srt_filepath = os.path.join(output_directory_path, "en_0.srt")
    vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt(
        dvd_disc_input,
        0x20,
        output_srt_filepath,
        tesseract_language="eng",
        show_progress=False)

    # Without per_vob output, only the title-merge shifts run (one per VOB).
    assert mock_shift_srt_file_timestamps.call_count == 2
    assert mock_shift_srt_file_timestamps.call_args_list[0].args[1] == 39.139
    assert mock_shift_srt_file_timestamps.call_args_list[1].args[1] == 1196.7


@mock.patch("vobsub.adapter.ffprobe.get_vob_video_duration_seconds", return_value=120.0)
@mock.patch("vobsub.srt_timing.merge_srt_files")
@mock.patch("vobsub.srt_timing.shift_srt_file_timestamps")
@mock.patch("vobsub.srt_timing.repair_srt_timestamp_discontinuities")
@mock.patch(
    "vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds",
    return_value=0.0)
@mock.patch("vobsub.adapter.subtile_ocr.run_subtile_ocr")
@mock.patch("vobsub.adapter.mkvextract.run_extract_track")
@mock.patch("vobsub.adapter.ffmpeg.run_extract_dvd_subtitle_stream")
@mock.patch("vobsub.adapter.ffprobe.vob_filepath_has_dvd_subtitle_stream", return_value=True)
@mock.patch("vobsub.adapter.ffprobe.compute_title_vob_playback_offsets")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_feature_subtitle_end_seconds", return_value=100.0)
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_title_length_seconds", return_value=200.0)
def test_extract_dvd_subtitle_to_srt_trims_per_vob_srt_in_place(
        mock_get_title_length_seconds,
        mock_get_dvd_feature_subtitle_end_seconds,
        mock_compute_title_vob_playback_offsets,
        mock_vob_filepath_has_dvd_subtitle_stream,
        mock_run_extract_dvd_subtitle_stream,
        mock_run_extract_track,
        mock_run_subtile_ocr,
        mock_get_dvd_subtitle_stream_video_sync_offset_seconds,
        mock_repair_srt_timestamp_discontinuities,
        mock_shift_srt_file_timestamps,
        mock_merge_srt_files,
        mock_get_vob_video_duration_seconds,
        tmp_path):
    """Per-VOB trim clips to main-feature end and VOB duration when shorter."""

    disc_root = str(tmp_path / "dvd")
    work_directory_path = str(tmp_path / "work")
    output_path = str(tmp_path / "output")
    per_vob_output_directory_path = os.path.join(output_path, "per_vob")
    os.makedirs(work_directory_path)
    first_vob_filepath = os.path.join(disc_root, "VIDEO_TS", "VTS_01_1.VOB")
    os.makedirs(os.path.dirname(first_vob_filepath))
    open(first_vob_filepath, "wb").close()

    dvd_disc_input = _build_dvd_disc_input(disc_root, [first_vob_filepath])
    mock_compute_title_vob_playback_offsets.return_value = [
        (first_vob_filepath, 0.0),
    ]

    def _write_local_segment_srt(idx_filepath, segment_srt_filepath, tesseract_language):
        with open(segment_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write("raw segment\n")

    def _repair_segment_srt(input_srt_filepath, output_srt_filepath, max_continuous_gap_seconds=None):
        if input_srt_filepath == output_srt_filepath:
            return

        shutil.copyfile(input_srt_filepath, output_srt_filepath)

    def _shift_segment_srt(input_srt_filepath, offset_seconds, output_srt_filepath):
        with open(output_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "1\n"
                "00:00:00,000 --> 00:03:00,000\n"
                "shifted\n")

    mock_run_subtile_ocr.side_effect = _write_local_segment_srt
    mock_repair_srt_timestamp_discontinuities.side_effect = _repair_segment_srt
    mock_shift_srt_file_timestamps.side_effect = _shift_segment_srt

    def _write_merged_srt(shifted_segment_srt_filepaths, merged_srt_filepath):
        with open(merged_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "1\n"
                "00:00:00,000 --> 00:03:00,000\n"
                "merged\n")

    mock_merge_srt_files.side_effect = _write_merged_srt

    output_srt_filepath = os.path.join(work_directory_path, "en_0.srt")
    vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt(
        dvd_disc_input,
        0x20,
        output_srt_filepath,
        tesseract_language="eng",
        show_progress=False,
        per_vob_output_directory_path=per_vob_output_directory_path)

    per_vob_srt_filepath = os.path.join(
        per_vob_output_directory_path,
        "VTS_01_1.srt")

    with open(per_vob_srt_filepath, encoding="utf-8") as handle:
        assert handle.read() == (
            "1\n"
            "00:00:00,000 --> 00:01:40,000\n"
            "shifted\n\n")

    mock_get_vob_video_duration_seconds.assert_called_once_with(first_vob_filepath)


@mock.patch("vobsub.adapter.ffprobe.get_vob_video_duration_seconds", return_value=120.0)
@mock.patch("vobsub.srt_timing.merge_srt_files")
@mock.patch("vobsub.srt_timing.shift_srt_file_timestamps")
@mock.patch("vobsub.srt_timing.repair_srt_timestamp_discontinuities")
@mock.patch(
    "vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds",
    return_value=0.0)
@mock.patch("vobsub.adapter.subtile_ocr.run_subtile_ocr")
@mock.patch("vobsub.adapter.mkvextract.run_extract_track")
@mock.patch("vobsub.adapter.ffmpeg.run_extract_dvd_subtitle_stream")
@mock.patch("vobsub.adapter.ffprobe.vob_filepath_has_dvd_subtitle_stream", return_value=True)
@mock.patch("vobsub.adapter.ffprobe.compute_title_vob_playback_offsets")
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_dvd_feature_subtitle_end_seconds", return_value=100.0)
@mock.patch("vobsub.dvd_subtitle_lsdvd.get_title_length_seconds", return_value=200.0)
def test_extract_dvd_subtitle_to_srt_omits_empty_per_vob_srt_after_trim(
        mock_get_title_length_seconds,
        mock_get_dvd_feature_subtitle_end_seconds,
        mock_compute_title_vob_playback_offsets,
        mock_vob_filepath_has_dvd_subtitle_stream,
        mock_run_extract_dvd_subtitle_stream,
        mock_run_extract_track,
        mock_run_subtile_ocr,
        mock_get_dvd_subtitle_stream_video_sync_offset_seconds,
        mock_repair_srt_timestamp_discontinuities,
        mock_shift_srt_file_timestamps,
        mock_merge_srt_files,
        mock_get_vob_video_duration_seconds,
        tmp_path):
    """Per-VOB output is omitted when main-feature trim removes every cue."""

    disc_root = str(tmp_path / "dvd")
    work_directory_path = str(tmp_path / "work")
    output_path = str(tmp_path / "output")
    per_vob_output_directory_path = os.path.join(output_path, "per_vob")
    os.makedirs(work_directory_path)
    bonus_vob_filepath = os.path.join(disc_root, "VIDEO_TS", "VTS_01_7.VOB")
    os.makedirs(os.path.dirname(bonus_vob_filepath))
    open(bonus_vob_filepath, "wb").close()

    dvd_disc_input = _build_dvd_disc_input(disc_root, [bonus_vob_filepath])
    mock_compute_title_vob_playback_offsets.return_value = [
        (bonus_vob_filepath, 150.0),
    ]

    def _write_local_segment_srt(idx_filepath, segment_srt_filepath, tesseract_language):
        with open(segment_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "1\n"
                "00:00:00,000 --> 00:00:05,000\n"
                "bonus\n")

    def _repair_segment_srt(input_srt_filepath, output_srt_filepath, max_continuous_gap_seconds=None):
        if input_srt_filepath == output_srt_filepath:
            return

        shutil.copyfile(input_srt_filepath, output_srt_filepath)

    def _shift_segment_srt(input_srt_filepath, offset_seconds, output_srt_filepath):
        shutil.copyfile(input_srt_filepath, output_srt_filepath)

    mock_run_subtile_ocr.side_effect = _write_local_segment_srt
    mock_repair_srt_timestamp_discontinuities.side_effect = _repair_segment_srt
    mock_shift_srt_file_timestamps.side_effect = _shift_segment_srt

    def _write_merged_srt(shifted_segment_srt_filepaths, merged_srt_filepath):
        with open(merged_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "1\n"
                "00:00:00,000 --> 00:00:05,000\n"
                "merged\n")

    mock_merge_srt_files.side_effect = _write_merged_srt

    output_srt_filepath = os.path.join(work_directory_path, "en_0.srt")
    vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt(
        dvd_disc_input,
        0x20,
        output_srt_filepath,
        tesseract_language="eng",
        show_progress=False,
        per_vob_output_directory_path=per_vob_output_directory_path)

    per_vob_srt_filepath = os.path.join(
        per_vob_output_directory_path,
        "VTS_01_7.srt")

    assert not os.path.isfile(per_vob_srt_filepath)
