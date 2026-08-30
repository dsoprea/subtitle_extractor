import os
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
        tmp_path):
    """Per-VOB SRT uses tighter PTS repair and ffprobe video-sync offset."""

    disc_root = str(tmp_path / "dvd")
    output_directory_path = str(tmp_path / "work")
    per_vob_output_directory_path = str(tmp_path / "output" / "per_vob")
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

    def _repair_segment(input_srt_filepath, output_srt_filepath, max_continuous_gap_seconds=None):
        with open(output_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "repaired gap={gap_seconds}\n".format(
                    gap_seconds=max_continuous_gap_seconds))

    def _shift_segment_srt(input_srt_filepath, offset_seconds, output_srt_filepath):
        with open(output_srt_filepath, "w", encoding="utf-8") as handle:
            handle.write(
                "shifted {offset_seconds}\n".format(
                    offset_seconds=offset_seconds))

    mock_run_subtile_ocr.side_effect = _write_local_segment_srt
    mock_repair_srt_timestamp_discontinuities.side_effect = _repair_segment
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

    mock_get_dvd_subtitle_stream_video_sync_offset_seconds.assert_called_once_with(
        first_vob_filepath,
        0x20)

    repair_gap_seconds_values = []
    for call in mock_repair_srt_timestamp_discontinuities.call_args_list:
        if len(call.args) > 2:
            repair_gap_seconds_values.append(call.args[2])
        else:
            repair_gap_seconds_values.append(
                call.kwargs.get(
                    "max_continuous_gap_seconds",
                    vobsub.srt_timing._MAX_SRT_CONTINUOUS_GAP_SECONDS))

    assert vobsub.srt_timing._VOB_PER_VOB_MAX_CONTINUOUS_GAP_SECONDS in repair_gap_seconds_values
    assert vobsub.srt_timing._MAX_SRT_CONTINUOUS_GAP_SECONDS in repair_gap_seconds_values
