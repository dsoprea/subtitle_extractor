import io

import vobsub.config.subtitle_stream
import vobsub.subtitle_list_output
import vobsub.subtitle_stream


def _build_subtitle_stream_record(
        *,
        track_index,
        language,
        codec_kind,
        dvd_content_label=None,
        default_track=False):
    """Return one subtitle stream record for table output tests."""

    return vobsub.subtitle_stream.SubtitleStreamRecord(
        track_index=track_index,
        mkvmerge_track_id=track_index,
        language=language,
        codec="VobSub",
        codec_id=vobsub.config.subtitle_stream.CODEC_ID_S_VOBSUB,
        codec_kind=codec_kind,
        track_name=language,
        forced_track=False,
        default_track=default_track,
        dvd_stream_id=0x20,
        dvd_content_label=dvd_content_label)


def test_write_subtitle_stream_table_includes_payload_kind(monkeypatch):
    """Subtitle list table includes text vs bitmap kind."""

    stdout_stream = io.StringIO()
    monkeypatch.setattr(
        vobsub.subtitle_list_output.sys,
        "stdout",
        stdout_stream)

    vobsub.subtitle_list_output.write_subtitle_stream_table_to_stdout([
        _build_subtitle_stream_record(
            track_index=0,
            language="en",
            codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8),
        _build_subtitle_stream_record(
            track_index=1,
            language="fr",
            codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB),
    ])

    output_text = stdout_stream.getvalue()
    header_line = output_text.splitlines()[0]
    assert "kind" in header_line
    assert "largest" in header_line
    assert "text" in output_text
    assert "bitmap" in output_text


def test_build_largest_track_index_set_prefers_large_per_language():
    """Largest is yes once per language, preferring DVD Large content."""

    subtitle_stream_records = [
        _build_subtitle_stream_record(
            track_index=0,
            language="en",
            codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB,
            dvd_content_label=vobsub.config.subtitle_stream.DVD_CONTENT_LABEL_NORMAL),
        _build_subtitle_stream_record(
            track_index=1,
            language="fr",
            codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB,
            dvd_content_label="Undefined"),
        _build_subtitle_stream_record(
            track_index=2,
            language="fr",
            codec_kind=vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB,
            dvd_content_label=vobsub.config.subtitle_stream.DVD_CONTENT_LABEL_LARGE),
    ]

    largest_track_index_set = vobsub.subtitle_list_output._build_largest_track_index_set(
        subtitle_stream_records)

    assert largest_track_index_set == {0, 2}
