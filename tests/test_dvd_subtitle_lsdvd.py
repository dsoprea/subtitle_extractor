import vobsub.config.subtitle_stream
import vobsub.dvd_subtitle_lsdvd


SAMPLE_LSDVD_OUTPUT = """\
	Subtitle: 01, Language: en - English, Content: Normal, Stream id: 0x20,
	Subtitle: 02, Language: fr - Francais, Content: Undefined, Stream id: 0x21,
	Subtitle: 04, Language: fr - Francais, Content: Large, Stream id: 0x23,
"""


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
    assert subtitle_stream_records[2].track_name == "Francais (Large)"
