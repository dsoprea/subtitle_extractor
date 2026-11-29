import io
from unittest import mock

import vobsub.config.disc_input
import vobsub.entrypoint.extract


def test_extract_help_documents_docker_host_output():
    """extract -h explains stdout redirect and bind mounts for container runs."""

    argument_parser = vobsub.entrypoint.extract.build_argument_parser()
    help_text = argument_parser.format_help()

    assert "stdout" in help_text
    assert "bind-mount" in help_text
    assert "script/run.sh extract" in help_text


@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
@mock.patch("vobsub.entrypoint.extract.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.extract.sys.stdout", new_callable=io.StringIO)
@mock.patch(
    "vobsub.entrypoint.extract.open",
    new_callable=mock.mock_open,
    read_data="1\n00:00:01,000 --> 00:00:02,000\nHi\n\n")
@mock.patch("vobsub.entrypoint.extract.shutil.rmtree")
@mock.patch(
    "vobsub.entrypoint.extract.tempfile.mkdtemp",
    return_value="/tmp/vobsub_extract_abc")
@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
def test_extract_main_writes_srt_to_stdout(
        mock_extract_subtitle_track,
        mock_mkdtemp,
        mock_rmtree,
        mock_open,
        mock_stdout,
        mock_stdout_flush,
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number):
    """extract subcommand writes SRT to stdout and removes the temp work directory."""

    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "0",
        "--tesseract-lang",
        "eng",
    ])

    assert exit_code == 0
    mock_mkdtemp.assert_called_once_with(
        prefix="vobsub_extract_",
        dir=mock.ANY)
    mock_extract_subtitle_track.assert_called_once_with(
        "/path/to/disc",
        1,
        "/tmp/vobsub_extract_abc",
        0,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language="eng",
        output_path=None)
    mock_open.assert_called_once_with(
        "/tmp/vobsub_extract_abc/en_0.srt",
        encoding="utf-8")
    assert mock_stdout.getvalue() == "1\n00:00:01,000 --> 00:00:02,000\nHi\n\n"
    mock_stdout_flush.assert_called_once()
    mock_rmtree.assert_called_once_with("/tmp/vobsub_extract_abc")


@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
@mock.patch("vobsub.entrypoint.extract.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.extract.sys.stdout", new_callable=io.StringIO)
@mock.patch("vobsub.srt_timing.format_srt_cue_records_jsonl")
@mock.patch("vobsub.srt_timing.load_srt_cue_records_from_filepath")
@mock.patch("vobsub.entrypoint.extract.shutil.rmtree")
@mock.patch(
    "vobsub.entrypoint.extract.tempfile.mkdtemp",
    return_value="/tmp/vobsub_extract_abc")
@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
def test_extract_main_writes_jsonl_to_stdout(
        mock_extract_subtitle_track,
        mock_mkdtemp,
        mock_rmtree,
        mock_load_srt_cue_records_from_filepath,
        mock_format_srt_cue_records_jsonl,
        mock_stdout,
        mock_stdout_flush,
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number):
    """extract --jsonl writes JSON Lines cue records to stdout."""

    cue_records = [{
        "cue_number": 1,
        "start_second_absolute": 1.0,
        "stop_second_absolute": 2.0,
        "start_timestamp": "00:00:01,000",
        "stop_timestamp": "00:00:02,000",
        "text": "Hi",
    }]
    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_0.srt"
    mock_load_srt_cue_records_from_filepath.return_value = cue_records
    mock_format_srt_cue_records_jsonl.return_value = '{"cue_number": 1}\n'

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "0",
        "--jsonl",
    ])

    assert exit_code == 0
    mock_load_srt_cue_records_from_filepath.assert_called_once_with(
        "/tmp/vobsub_extract_abc/en_0.srt")
    mock_format_srt_cue_records_jsonl.assert_called_once_with(cue_records)
    assert mock_stdout.getvalue() == '{"cue_number": 1}\n'
    mock_stdout_flush.assert_called_once()


@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
@mock.patch("vobsub.entrypoint.extract.sys.stderr", new_callable=io.StringIO)
@mock.patch("vobsub.entrypoint.extract.sys.stdout", new_callable=io.StringIO)
@mock.patch(
    "vobsub.entrypoint.extract.open",
    new_callable=mock.mock_open,
    read_data="")
@mock.patch("vobsub.entrypoint.extract.shutil.rmtree")
@mock.patch(
    "vobsub.entrypoint.extract.tempfile.mkdtemp",
    return_value="/tmp/vobsub_extract_keep")
@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
def test_extract_main_keeps_temp_work_directory_when_requested(
        mock_extract_subtitle_track,
        mock_mkdtemp,
        mock_rmtree,
        mock_open,
        mock_stdout,
        mock_stderr,
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number):
    """extract --keep-intermediate leaves the temp work directory on disk."""

    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_keep/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "0",
        "--keep-intermediate",
    ])

    assert exit_code == 0
    mock_rmtree.assert_not_called()
    assert "/tmp/vobsub_extract_keep" in mock_stderr.getvalue()


@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
@mock.patch("vobsub.entrypoint.extract.sys.stdout.flush")
@mock.patch("vobsub.entrypoint.extract.sys.stdout", new_callable=io.StringIO)
@mock.patch(
    "vobsub.entrypoint.extract.open",
    new_callable=mock.mock_open,
    read_data="")
@mock.patch("vobsub.entrypoint.extract.shutil.rmtree")
@mock.patch(
    "vobsub.entrypoint.extract.tempfile.mkdtemp",
    return_value="/tmp/vobsub_extract_abc")
@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
def test_extract_main_passes_output_path(
        mock_extract_subtitle_track,
        mock_mkdtemp,
        mock_rmtree,
        mock_open,
        mock_stdout,
        mock_stdout_flush,
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number):
    """extract --output-path forwards the per-VOB output directory parent."""

    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "0",
        "--output-path",
        "/path/to/output",
    ])

    assert exit_code == 0
    mock_extract_subtitle_track.assert_called_once_with(
        "/path/to/disc",
        1,
        "/tmp/vobsub_extract_abc",
        0,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language=None,
        output_path="/path/to/output")


@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
@mock.patch("vobsub.entrypoint.extract.shutil.rmtree")
@mock.patch(
    "vobsub.entrypoint.extract.tempfile.mkdtemp",
    return_value="/tmp/vobsub_extract_abc")
@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
@mock.patch("vobsub.disc_interactive_select.prompt_for_dvd_title_number")
def test_extract_main_prompts_for_title_when_null(
        mock_prompt_for_dvd_title_number,
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number,
        mock_mkdtemp,
        mock_rmtree,
        mock_extract_subtitle_track):
    """extract NULL TITLE_NUMBER prompts before extracting."""

    mock_detect_disc_kind.return_value = vobsub.config.disc_input.DISC_KIND_DVD_ISO
    mock_prompt_for_dvd_title_number.return_value = 3
    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_0.srt"

    with mock.patch(
            "vobsub.entrypoint.extract.open",
            new_callable=mock.mock_open,
            read_data=""):
        with mock.patch(
                "vobsub.entrypoint.extract.sys.stdout",
                new_callable=io.StringIO):
            exit_code = vobsub.entrypoint.extract.main([
                "/path/to/disc.iso",
                "NULL",
                "0",
            ])

    assert exit_code == 0
    mock_prompt_for_dvd_title_number.assert_called_once_with(
        "/path/to/disc.iso")
    mock_extract_subtitle_track.assert_called_once_with(
        "/path/to/disc.iso",
        3,
        "/tmp/vobsub_extract_abc",
        0,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language=None,
        output_path=None)


@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
@mock.patch("vobsub.entrypoint.extract.shutil.rmtree")
@mock.patch(
    "vobsub.entrypoint.extract.tempfile.mkdtemp",
    return_value="/tmp/vobsub_extract_abc")
@mock.patch("vobsub.disc_input.resolve_dvd_title_number")
@mock.patch("vobsub.disc_input.detect_disc_kind")
@mock.patch("vobsub.disc_interactive_select.prompt_for_subtitle_track_number")
def test_extract_main_prompts_for_track_when_null(
        mock_prompt_for_subtitle_track_number,
        mock_detect_disc_kind,
        mock_resolve_dvd_title_number,
        mock_mkdtemp,
        mock_rmtree,
        mock_extract_subtitle_track):
    """extract NULL TRACK_NUMBER prompts before extracting."""

    mock_prompt_for_subtitle_track_number.return_value = 2
    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_2.srt"

    with mock.patch(
            "vobsub.entrypoint.extract.open",
            new_callable=mock.mock_open,
            read_data=""):
        with mock.patch(
                "vobsub.entrypoint.extract.sys.stdout",
                new_callable=io.StringIO):
            exit_code = vobsub.entrypoint.extract.main([
                "/path/to/disc",
                "1",
                "NULL",
            ])

    assert exit_code == 0
    mock_prompt_for_subtitle_track_number.assert_called_once_with(
        "/path/to/disc",
        1)
    mock_extract_subtitle_track.assert_called_once_with(
        "/path/to/disc",
        1,
        "/tmp/vobsub_extract_abc",
        2,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language=None,
        output_path=None)