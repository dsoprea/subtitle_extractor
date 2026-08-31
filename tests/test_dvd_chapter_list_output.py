import json

import pytest

import vobsub.dvd_chapter_list_output
import vobsub.dvd_subtitle_lsdvd


def test_write_dvd_chapter_table_includes_chapter_time_offset_and_length(capsys):
    """list_chapters table shows chapter number, time offset, and length."""

    dvd_chapter_records = [
        vobsub.dvd_subtitle_lsdvd.DvdChapterRecord(
            chapter_number=1,
            length_seconds=780.667,
            start_offset_seconds=0.0),
        vobsub.dvd_subtitle_lsdvd.DvdChapterRecord(
            chapter_number=2,
            length_seconds=371.333,
            start_offset_seconds=780.667),
    ]

    vobsub.dvd_chapter_list_output.write_dvd_chapter_table_to_stdout(
        dvd_chapter_records)

    captured = capsys.readouterr()

    assert "Chapter" in captured.out
    assert "Time Offset" in captured.out
    assert "Length" in captured.out
    assert "1" in captured.out
    assert "00:00:00.000" in captured.out
    assert "00:13:00.667" in captured.out
    assert "2" in captured.out
    assert "00:06:11.333" in captured.out


def test_write_dvd_chapter_jsonl_includes_chapter_time_offset_and_length(capsys):
    """list_chapters JSONL shows chapter number, time offset, and length."""

    dvd_chapter_records = [
        vobsub.dvd_subtitle_lsdvd.DvdChapterRecord(
            chapter_number=1,
            length_seconds=780.667,
            start_offset_seconds=0.0),
    ]

    vobsub.dvd_chapter_list_output.write_dvd_chapter_jsonl_to_stdout(
        dvd_chapter_records)

    captured = capsys.readouterr()
    json_record = json.loads(captured.out.strip())

    assert json_record["chapter_number"] == 1
    assert json_record["time_offset_seconds"] == 0.0
    assert json_record["time_offset"] == "00:00:00.000"
    assert json_record["length"] == "00:13:00.667"
    assert json_record["length_seconds"] == pytest.approx(780.667, rel=1e-3)
