import vobsub.config.subtitle_stream
import vobsub.subtitle_stream


SAMPLE_IDENTIFY_JSON = {
    "tracks": [
        {
            "id": 0,
            "type": "video",
            "codec": "MPEG-2",
            "properties": {
                "codec_id": "V_MPEG2",
            },
        },
        {
            "id": 1,
            "type": "audio",
            "codec": "AC-3",
            "properties": {
                "codec_id": "A_AC3",
            },
        },
        {
            "id": 2,
            "type": "subtitles",
            "codec": "UTF-8",
            "properties": {
                "codec_id": "S_TEXT/UTF8",
                "language": "eng",
                "track_name": "English",
                "forced_track": False,
                "default_track": True,
            },
        },
        {
            "id": 3,
            "type": "subtitles",
            "codec": "VobSub",
            "properties": {
                "codec_id": "S_VOBSUB",
                "language": "spa",
                "forced_track": True,
                "default_track": False,
            },
        },
    ],
}


def test_build_subtitle_stream_records_assigns_subtitle_only_indices():
    """Subtitle track_index is 0-based among subtitle streams only."""

    subtitle_stream_records = vobsub.subtitle_stream.build_subtitle_stream_records(
        SAMPLE_IDENTIFY_JSON)

    assert len(subtitle_stream_records) == 2
    assert subtitle_stream_records[0].track_index == 0
    assert subtitle_stream_records[0].mkvmerge_track_id == 2
    assert subtitle_stream_records[0].language == "eng"
    assert subtitle_stream_records[0].codec_kind == (
        vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8)
    assert subtitle_stream_records[1].track_index == 1
    assert subtitle_stream_records[1].mkvmerge_track_id == 3
    assert subtitle_stream_records[1].codec_kind == (
        vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB)
    assert subtitle_stream_records[1].forced_track is True


def test_build_subtitle_stream_records_infers_codec_id_from_codec_name():
    """MPLS identify JSON may omit codec_id; infer PGS from the codec field."""

    identify_json = {
        "tracks": [
            {
                "id": 2,
                "type": "subtitles",
                "codec": "HDMV PGS",
                "properties": {
                    "language": "chi",
                },
            },
        ],
    }

    subtitle_stream_records = vobsub.subtitle_stream.build_subtitle_stream_records(
        identify_json)

    assert len(subtitle_stream_records) == 1
    assert subtitle_stream_records[0].codec_id == (
        vobsub.config.subtitle_stream.CODEC_ID_S_HDMV_PGS)
    assert subtitle_stream_records[0].codec_kind == (
        vobsub.config.subtitle_stream.CODEC_KIND_PGS)


def test_get_subtitle_stream_record_by_track_index():
    """get_subtitle_stream_record_by_track_index returns the matching record."""

    subtitle_stream_records = vobsub.subtitle_stream.build_subtitle_stream_records(
        SAMPLE_IDENTIFY_JSON)
    subtitle_stream_record = vobsub.subtitle_stream.get_subtitle_stream_record_by_track_index(
        subtitle_stream_records,
        1)

    assert subtitle_stream_record.mkvmerge_track_id == 3
