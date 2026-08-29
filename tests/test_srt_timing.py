import vobsub.srt_timing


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
