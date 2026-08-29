import vobsub.config.subtitle_stream
import vobsub.dvd_subtitle_lsdvd
import pytest


SAMPLE_LSDVD_OUTPUT = """\
	Subtitle: 01, Language: en - English, Content: Normal, Stream id: 0x20,
	Subtitle: 02, Language: fr - Francais, Content: Undefined, Stream id: 0x21,
	Subtitle: 04, Language: fr - Francais, Content: Large, Stream id: 0x23,
"""

SAMPLE_LSDVD_DISC_OUTPUT = """\
Disc Title: unknown
Title: 01, Length: 02:07:46.600 Chapters: 13, Cells: 15, Audio streams: 04, Subpictures: 05
\tVTS: 01, TTN: 01, FPS: 29.97, Format: NTSC, Aspect ratio: 16/9, Width: 720, Height: 480, DF: Letterbox
Title: 02, Length: 00:00:00.500 Chapters: 01, Cells: 01, Audio streams: 04, Subpictures: 05
\tVTS: 01, TTN: 02, FPS: 29.97, Format: NTSC, Aspect ratio: 16/9, Width: 720, Height: 480, DF: Letterbox
Title: 04, Length: 00:10:38.033 Chapters: 02, Cells: 02, Audio streams: 01, Subpictures: 05
Longest track: 01
"""

SAMPLE_LSDVD_DISC_JSON = {
    "longest_track": 1,
    "track": [
        {
            "ix": 1,
            "length": 7666.6,
            "width": 720,
            "height": 480,
            "format": "NTSC",
            "chapter": [{}] * 13,
            "subp": [{}] * 5,
        },
        {
            "ix": 2,
            "length": 0.5,
            "width": 720,
            "height": 480,
            "format": "NTSC",
            "chapter": [{}],
            "subp": [{}] * 5,
        },
        {
            "ix": 4,
            "length": 638.033,
            "width": 720,
            "height": 480,
            "format": "NTSC",
            "chapter": [{}, {}],
            "subp": [{}] * 5,
        },
    ],
}


def test_parse_dvd_title_records():
    """lsdvd disc summary lines parse into DVD title records."""

    dvd_title_records = vobsub.dvd_subtitle_lsdvd.parse_dvd_title_records(
        SAMPLE_LSDVD_DISC_OUTPUT)

    assert len(dvd_title_records) == 3
    assert dvd_title_records[0].title_number == 1
    assert dvd_title_records[0].subpicture_count == 5
    assert dvd_title_records[0].chapter_count == 13
    assert dvd_title_records[0].video_width == 720
    assert dvd_title_records[0].video_height == 480
    assert dvd_title_records[0].video_format == "NTSC"
    assert dvd_title_records[0].is_longest_track is True
    assert dvd_title_records[1].title_number == 2
    assert dvd_title_records[1].is_longest_track is False
    assert dvd_title_records[2].title_number == 4
    assert dvd_title_records[2].length_seconds == pytest.approx(638.033, rel=1e-3)


def test_parse_dvd_title_records_from_lsdvd_json():
    """lsdvd -x -Oj JSON parses into DVD title records with video fields."""

    dvd_title_records = (
        vobsub.dvd_subtitle_lsdvd.parse_dvd_title_records_from_lsdvd_json(
            SAMPLE_LSDVD_DISC_JSON))

    assert len(dvd_title_records) == 3
    assert dvd_title_records[0].title_number == 1
    assert dvd_title_records[0].chapter_count == 13
    assert dvd_title_records[0].video_width == 720
    assert dvd_title_records[0].video_height == 480
    assert dvd_title_records[0].video_format == "NTSC"
    assert dvd_title_records[0].is_longest_track is True
    assert dvd_title_records[1].is_longest_track is False


def test_build_subtitle_stream_records_from_lsdvd_output():
    """lsdvd -x subtitle lines parse into stream records."""

    subtitle_stream_records = (
        vobsub.dvd_subtitle_lsdvd.build_subtitle_stream_records_from_lsdvd_output(
            SAMPLE_LSDVD_OUTPUT))

    assert len(subtitle_stream_records) == 3
    assert subtitle_stream_records[0].track_index == 0
    assert subtitle_stream_records[0].language == "en"
    assert subtitle_stream_records[0].track_name == "English (Normal)"
    assert subtitle_stream_records[0].dvd_stream_id == 0x20
    assert subtitle_stream_records[0].codec_kind == (
        vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB)
    assert subtitle_stream_records[1].track_name == "Francais"
    assert subtitle_stream_records[1].dvd_content_label == "Undefined"
    assert subtitle_stream_records[2].track_name == "Francais (Large)"
    assert subtitle_stream_records[2].dvd_content_label == "Large"
