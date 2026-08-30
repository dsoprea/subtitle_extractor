import vobsub.srt_timing


def test_repair_srt_timestamp_discontinuities_collapses_pts_jump(tmp_path):
    """repair_srt_timestamp_discontinuities removes large forward PTS gaps."""

    input_srt_filepath = str(tmp_path / "input.srt")
    output_srt_filepath = str(tmp_path / "output.srt")

    with open(input_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "00:17:43,000 --> 00:17:44,000\n"
            "Before jump\n"
            "\n"
            "2\n"
            "25:52:30,000 --> 25:52:32,000\n"
            "After jump\n"
            "\n"
            "3\n"
            "25:52:33,000 --> 25:52:35,000\n"
            "Still after jump\n"
            "\n")

    vobsub.srt_timing.repair_srt_timestamp_discontinuities(
        input_srt_filepath,
        output_srt_filepath)

    with open(output_srt_filepath, encoding="utf-8") as handle:
        output_text = handle.read()

    assert "00:17:43,000 --> 00:17:44,000" in output_text
    assert "00:17:44,000 --> 00:17:46,000" in output_text
    assert "00:17:47,000 --> 00:17:49,000" in output_text
    assert "25:52:" not in output_text


def test_parse_srt_cue_records_keeps_blank_lines_inside_cue_text():
    """Blank lines inside OCR cue text must not split one cue into several."""

    cue_records = vobsub.srt_timing._parse_srt_cue_records([
        "1",
        "00:00:00,000 --> 00:00:04,390",
        "It would be a pleasure",
        "",
        "to help madame with any",
        "",
        "of her shopping needs.",
        "Doug.",
        "",
        "2",
        "00:00:11,778 --> 00:00:13,478",
        "Next cue",
        "",
    ])

    assert len(cue_records) == 2
    assert cue_records[0][2:] == [
        "It would be a pleasure",
        "",
        "to help madame with any",
        "",
        "of her shopping needs.",
        "Doug.",
    ]


def test_shift_srt_file_timestamps(tmp_path):
    """shift_srt_file_timestamps moves cue times by the requested offset."""

    input_srt_filepath = str(tmp_path / "input.srt")
    output_srt_filepath = str(tmp_path / "output.srt")

    with open(input_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "Hello\n"
            "\n")

    vobsub.srt_timing.shift_srt_file_timestamps(
        input_srt_filepath,
        90.0,
        output_srt_filepath)

    with open(output_srt_filepath, encoding="utf-8") as handle:
        output_text = handle.read()

    assert "00:01:31,000 --> 00:01:32,000" in output_text


def test_merge_srt_files_renumbers_cues(tmp_path):
    """merge_srt_files concatenates cues with fresh indices."""

    first_srt_filepath = str(tmp_path / "first.srt")
    second_srt_filepath = str(tmp_path / "second.srt")
    output_srt_filepath = str(tmp_path / "merged.srt")

    with open(first_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "One\n"
            "\n")

    with open(second_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "9\n"
            "00:00:03,000 --> 00:00:04,000\n"
            "Two\n"
            "\n")

    vobsub.srt_timing.merge_srt_files(
        [first_srt_filepath, second_srt_filepath],
        output_srt_filepath)

    with open(output_srt_filepath, encoding="utf-8") as handle:
        output_lines = handle.read().splitlines()

    assert output_lines[0] == "1"
    assert output_lines[4] == "2"
    assert output_lines[5] == "00:00:03,000 --> 00:00:04,000"


def test_merge_srt_files_sorts_cues_by_start_time(tmp_path):
    """merge_srt_files orders cues chronologically across segment files."""

    first_srt_filepath = str(tmp_path / "first.srt")
    second_srt_filepath = str(tmp_path / "second.srt")
    output_srt_filepath = str(tmp_path / "merged.srt")

    with open(first_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "02:13:41,000 --> 02:13:42,000\n"
            "Late segment cue\n"
            "\n")

    with open(second_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "02:03:09,000 --> 02:03:10,000\n"
            "Earlier segment cue\n"
            "\n")

    vobsub.srt_timing.merge_srt_files(
        [first_srt_filepath, second_srt_filepath],
        output_srt_filepath)

    with open(output_srt_filepath, encoding="utf-8") as handle:
        output_text = handle.read()

    assert output_text.index("Earlier segment cue") < output_text.index("Late segment cue")


def test_trim_srt_file_to_playback_end_drops_late_cues_and_clips_overlap(tmp_path):
    """trim_srt_file_to_playback_end removes post-feature cues and clips ends."""

    input_srt_filepath = str(tmp_path / "input.srt")
    output_srt_filepath = str(tmp_path / "trimmed.srt")

    with open(input_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "02:00:07,984 --> 02:00:09,414\n"
            "Keep\n"
            "\n"
            "2\n"
            "02:01:34,000 --> 02:01:36,000\n"
            "Clip end\n"
            "\n"
            "3\n"
            "02:03:09,000 --> 02:03:10,000\n"
            "Drop\n"
            "\n")

    vobsub.srt_timing.trim_srt_file_to_playback_end(
        input_srt_filepath,
        7294.767,
        output_srt_filepath)

    with open(output_srt_filepath, encoding="utf-8") as handle:
        output_text = handle.read()

    assert "Keep" in output_text
    assert "02:01:34,000 --> 02:01:34,767" in output_text
    assert "Drop" not in output_text
    assert "02:03:09" not in output_text


def test_load_srt_cue_records_from_filepath_parses_cues(tmp_path):
    """load_srt_cue_records_from_filepath returns structured cue dicts."""

    input_srt_filepath = str(tmp_path / "input.srt")

    with open(input_srt_filepath, "w", encoding="utf-8") as handle:
        handle.write(
            "1\n"
            "00:00:01,000 --> 00:00:02,000\n"
            "Hello\n"
            "\n"
            "2\n"
            "00:00:03,500 --> 00:00:04,250\n"
            "Line one\n"
            "Line two\n"
            "\n")

    cue_records = vobsub.srt_timing.load_srt_cue_records_from_filepath(
        input_srt_filepath)

    assert len(cue_records) == 2
    assert cue_records[0] == {
        "cue_number": 1,
        "start_second_absolute": 1.0,
        "stop_second_absolute": 2.0,
        "start_timestamp": "00:00:01,000",
        "stop_timestamp": "00:00:02,000",
        "text": "Hello",
    }
    assert cue_records[1]["cue_number"] == 2
    assert cue_records[1]["start_second_absolute"] == 3.5
    assert cue_records[1]["stop_second_absolute"] == 4.25
    assert cue_records[1]["text"] == "Line one\nLine two"


def test_format_srt_cue_records_jsonl_writes_one_object_per_line():
    """format_srt_cue_records_jsonl returns JSON Lines for cue records."""

    jsonl_text = vobsub.srt_timing.format_srt_cue_records_jsonl([
        {
            "cue_number": 1,
            "start_second_absolute": 1.0,
            "stop_second_absolute": 2.0,
            "start_timestamp": "00:00:01,000",
            "stop_timestamp": "00:00:02,000",
            "text": "Hello",
        },
    ])

    assert jsonl_text == (
        '{"cue_number": 1, "start_second_absolute": 1.0, "stop_second_absolute": 2.0, '
        '"start_timestamp": "00:00:01,000", "stop_timestamp": "00:00:02,000", '
        '"text": "Hello"}\n')
