from unittest import mock

import vobsub.adapter.ffprobe


SAMPLE_SHOW_STREAMS_JSON = {
    "streams": [
        {"index": 0, "codec_type": "video", "id": "0x1e0"},
        {"index": 6, "codec_type": "subtitle", "id": "0x25"},
        {"index": 11, "codec_type": "subtitle", "id": "0x20"},
    ],
}


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_find_subtitle_stream_index_for_dvd_stream_id(mock_run_show_streams_json):
    """DVD subtitle stream id maps to the ffprobe stream index."""

    mock_run_show_streams_json.return_value = SAMPLE_SHOW_STREAMS_JSON

    stream_index = vobsub.adapter.ffprobe.find_subtitle_stream_index_for_dvd_stream_id(
        "/path/to/title.vob",
        0x20)

    assert stream_index == 11


@mock.patch("vobsub.adapter.ffprobe.run_show_streams_json")
def test_find_subtitle_stream_index_for_dvd_stream_id_returns_none_when_missing(
        mock_run_show_streams_json):
    """Missing DVD subtitle stream id returns None."""

    mock_run_show_streams_json.return_value = SAMPLE_SHOW_STREAMS_JSON

    stream_index = vobsub.adapter.ffprobe.find_subtitle_stream_index_for_dvd_stream_id(
        "/path/to/title.vob",
        0x22)

    assert stream_index is None
