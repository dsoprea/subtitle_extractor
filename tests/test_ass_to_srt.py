import pytest

import vobsub.ass_to_srt


def test_convert_ass_timestamp_to_srt(tmp_path):
    """ASS centisecond timestamps convert to SubRip milliseconds."""

    ass_filepath = str(tmp_path / "sample.ass")
    output_srt_filepath = str(tmp_path / "sample.srt")

    with open(ass_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
            "Dialogue: 0,0:00:01.50,0:00:03.25,Default,,0,0,0,,Hello\\Nworld\n")

    vobsub.ass_to_srt.convert_ass_file_to_srt(ass_filepath, output_srt_filepath)

    with open(output_srt_filepath, encoding="utf-8") as handle:
        output_text = handle.read()

    assert "00:00:01,500 --> 00:00:03,250" in output_text
    assert "Hello\nworld" in output_text
