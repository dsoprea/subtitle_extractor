from unittest import mock

import pytest

import vobsub.adapter.ffprobe


SAMPLE_VOB_SHOW_STREAMS_JSON = {
    "format": {
        "start_time": "0.045500",
    },
    "streams": [
        {"codec_type": "video", "start_time": "0.045500"},
        {"codec_type": "subtitle", "id": "0x21", "start_time": "39.017767"},
        {"codec_type": "subtitle", "id": "0x20", "start_time": "39.184600"},
    ],
}

SAMPLE_CONTINUATION_VOB_SHOW_STREAMS_JSON = {
    "format": {
        "start_time": "1196.269511",
    },
    "streams": [
        {"codec_type": "video", "start_time": "1196.690944"},
        {"codec_type": "subtitle", "id": "0x20", "start_time": "1196.807733"},
    ],
}


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_get_dvd_subtitle_stream_video_sync_offset_seconds(mock_run_show_streams_json):
    """Per-VOB sync offset is subtitle start_time minus format start_time."""

    mock_run_show_streams_json.return_value = SAMPLE_VOB_SHOW_STREAMS_JSON

    sync_offset_seconds = (
        vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds(
            "/path/VTS_01_1.VOB",
            0x20))

    assert sync_offset_seconds == pytest.approx(39.1391, rel=1e-3)
    mock_run_show_streams_json.assert_called_once_with(
        "/path/VTS_01_1.VOB",
        deep_vob_probe=True)


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_get_dvd_subtitle_stream_video_sync_offset_seconds_uses_format_start_on_continuation_vob(
        mock_run_show_streams_json):
    """Continuation VOBs align to file format start_time, not video start_time."""

    mock_run_show_streams_json.return_value = SAMPLE_CONTINUATION_VOB_SHOW_STREAMS_JSON

    sync_offset_seconds = (
        vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds(
            "/path/VTS_01_2.VOB",
            0x20))

    assert sync_offset_seconds == pytest.approx(0.538222, rel=1e-3)


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_get_dvd_subtitle_stream_video_sync_offset_seconds_returns_zero_when_missing(
        mock_run_show_streams_json):
    """Missing subtitle stream returns zero sync offset."""

    mock_run_show_streams_json.return_value = {
        "format": {
            "start_time": "0.045500",
        },
        "streams": [
            {"codec_type": "video", "start_time": "0.045500"},
        ],
    }

    sync_offset_seconds = (
        vobsub.adapter.ffprobe.get_dvd_subtitle_stream_video_sync_offset_seconds(
            "/path/VTS_01_1.VOB",
            0x20))

    assert sync_offset_seconds == 0.0
