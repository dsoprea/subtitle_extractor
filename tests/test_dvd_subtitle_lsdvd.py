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
Title: 02, Length: 00:00:00.500 Chapters: 01, Cells: 01, Audio streams: 04, Subpictures: 05
Title: 04, Length: 00:10:38.033 Chapters: 02, Cells: 02, Audio streams: 01, Subpictures: 05
Longest track: 01
"""


def test_parse_dvd_title_records():
    """lsdvd disc summary lines parse into DVD title records."""

    dvd_title_records = vobsub.dvd_subtitle_lsdvd.parse_dvd_title_records(
        SAMPLE_LSDVD_DISC_OUTPUT)

    assert len(dvd_title_records) == 3
    assert dvd_title_records[0].title_number == 1
    assert dvd_title_records[0].subpicture_count == 5
    assert dvd_title_records[0].is_longest_track is True
    assert dvd_title_records[1].title_number == 2
    assert dvd_title_records[1].is_longest_track is False
    assert dvd_title_records[2].title_number == 4
    assert dvd_title_records[2].length_seconds == pytest.approx(638.033, rel=1e-3)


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
