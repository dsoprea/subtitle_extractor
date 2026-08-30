from unittest import mock

import pytest

import vobsub.adapter.ffprobe


SAMPLE_SHOW_STREAMS_JSON = {
    "streams": [
        {"index": 0, "codec_type": "video", "id": "0x1e0"},
        {"index": 6, "codec_type": "subtitle", "id": "0x25"},
        {"index": 11, "codec_type": "subtitle", "id": "0x20"},
    ],
}


@mock.patch("vobsub.adapter.vob_input.run_command_checked_with_vob_input")
def test_run_show_streams_json_deep_vob_probe_passes_analyzeduration(
        mock_run_command_checked_with_vob_input):
    """Deep VOB probe asks ffprobe to scan past late-appearing DVD subtitle streams."""

    mock_run_command_checked_with_vob_input.return_value = mock.Mock(stdout='{"streams": []}')

    vobsub.adapter.ffprobe.run_show_streams_json(
        "/path/VTS_01_1.VOB",
        deep_vob_probe=True)

    command_arguments_before_input = mock_run_command_checked_with_vob_input.call_args[0][0]

    assert "-analyzeduration" in command_arguments_before_input
    assert "100M" in command_arguments_before_input
    assert "-probesize" in command_arguments_before_input


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_find_subtitle_stream_index_for_dvd_stream_id(mock_run_show_streams_json):
    """DVD subtitle stream id maps to the ffprobe stream index."""

    mock_run_show_streams_json.return_value = SAMPLE_SHOW_STREAMS_JSON

    stream_index = vobsub.adapter.ffprobe.find_subtitle_stream_index_for_dvd_stream_id(
        "/path/to/title.vob",
        0x20)

    assert stream_index == 11
    mock_run_show_streams_json.assert_called_once_with(
        "/path/to/title.vob",
        deep_vob_probe=True)


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_find_subtitle_stream_index_for_dvd_stream_id_returns_none_when_missing(
        mock_run_show_streams_json):
    """Missing DVD subtitle stream id returns None."""

    mock_run_show_streams_json.return_value = SAMPLE_SHOW_STREAMS_JSON

    stream_index = vobsub.adapter.ffprobe.find_subtitle_stream_index_for_dvd_stream_id(
        "/path/to/title.vob",
        0x22)

    assert stream_index is None


@mock.patch("vobsub.adapter.vob_input.get_vob_payload_byte_length", return_value=1)
@mock.patch("vobsub.adapter.ffprobe._probe_vob_video_duration_seconds")
def test_resolve_title_vob_durations_replaces_single_outlier(
        mock_probe_vob_video_duration_seconds,
        mock_get_vob_payload_byte_length):
    """One ffprobe duration outlier is replaced from the title length residual."""

    mock_probe_vob_video_duration_seconds.side_effect = [
        1196.0,
        1191.0,
        None,
        282.0,
    ]

    title_vob_durations = vobsub.adapter.ffprobe._resolve_title_vob_durations(
        [
            "/path/VTS_01_1.VOB",
            "/path/VTS_01_2.VOB",
            "/path/VTS_01_7.VOB",
            "/path/VTS_01_8.VOB",
        ],
        7666.6)

    assert title_vob_durations[0] == 1196.0
    assert title_vob_durations[1] == 1191.0
    assert title_vob_durations[3] == 282.0
    assert title_vob_durations[2] == pytest.approx(4997.6, rel=1e-4)


@mock.patch("vobsub.adapter.vob_input.get_vob_payload_byte_length")
@mock.patch("vobsub.adapter.ffprobe._probe_vob_video_duration_seconds")
def test_resolve_title_vob_durations_splits_residual_by_payload_size(
        mock_probe_vob_video_duration_seconds,
        mock_get_vob_payload_byte_length):
    """Missing VOB durations share the title residual by MPEG payload byte length."""

    mock_probe_vob_video_duration_seconds.side_effect = [
        None,
        1000.0,
        None,
    ]
    mock_get_vob_payload_byte_length.side_effect = [
        1000,
        3000,
    ]

    title_vob_durations = vobsub.adapter.ffprobe._resolve_title_vob_durations(
        [
            "/path/VTS_01_1.VOB",
            "/path/VTS_01_2.VOB",
            "/path/VTS_01_3.VOB",
        ],
        5000.0)

    assert title_vob_durations[1] == 1000.0
    assert title_vob_durations[0] == pytest.approx(1000.0, rel=1e-4)
    assert title_vob_durations[2] == pytest.approx(3000.0, rel=1e-4)


@mock.patch("vobsub.adapter.vob_input.get_vob_payload_byte_length", return_value=1)
@mock.patch("vobsub.adapter.ffprobe._probe_vob_video_duration_seconds")
def test_compute_title_vob_playback_offsets_skips_outlier_duration(
        mock_probe_vob_video_duration_seconds,
        mock_get_vob_payload_byte_length):
    """Playback offsets ignore bogus ffprobe durations on title VOB files."""

    mock_probe_vob_video_duration_seconds.side_effect = [
        1196.0,
        1191.0,
        None,
        282.0,
    ]

    playback_offsets = vobsub.adapter.ffprobe.compute_title_vob_playback_offsets(
        [
            "/path/VTS_01_1.VOB",
            "/path/VTS_01_2.VOB",
            "/path/VTS_01_7.VOB",
            "/path/VTS_01_8.VOB",
        ],
        7666.6)

    assert playback_offsets == [
        ("/path/VTS_01_1.VOB", 0.0),
        ("/path/VTS_01_2.VOB", 1196.0),
        ("/path/VTS_01_7.VOB", 2387.0),
        ("/path/VTS_01_8.VOB", 7384.6),
    ]
