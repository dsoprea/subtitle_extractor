import json

import vobsub.dvd_subtitle_lsdvd
import vobsub.dvd_title_list_output


def test_write_dvd_list_titles_table_includes_duration_chapters_definition_and_main_feature(
        capsys):
    """list_titles table shows duration, chapters, resolution, definition, and main feature."""

    dvd_title_records = (
        vobsub.dvd_subtitle_lsdvd.parse_dvd_title_records_from_lsdvd_json({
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
            ],
        }))

    vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stdout(
        dvd_title_records)

    captured = capsys.readouterr()
    assert "duration" in captured.out
    assert "chapters" in captured.out
    assert "resolution" in captured.out
    assert "definition" in captured.out
    assert "main_feature" in captured.out
    assert "720x480" in captured.out
    assert "NTSC" in captured.out
    assert "yes" in captured.out
    assert "Main feature: The title with the longest duration" in captured.out


def test_write_dvd_list_titles_json_includes_duration_chapters_definition_and_main_feature(
        capsys):
    """list_titles JSON shows duration, chapters, resolution, definition, and main feature."""

    dvd_title_records = (
        vobsub.dvd_subtitle_lsdvd.parse_dvd_title_records_from_lsdvd_json({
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
            ],
        }))

    vobsub.dvd_title_list_output.write_dvd_list_titles_json_to_stdout(
        dvd_title_records)

    captured = capsys.readouterr()
    json_records = json.loads(captured.out)
    assert len(json_records) == 2
    assert json_records[0]["title_number"] == 1
    assert json_records[0]["chapters"] == 13
    assert json_records[0]["resolution"] == "720x480"
    assert json_records[0]["definition"] == "NTSC"
    assert json_records[0]["main_feature"] is True
    assert json_records[0]["duration"].startswith("02:07:46.")
    assert json_records[1]["main_feature"] is False
