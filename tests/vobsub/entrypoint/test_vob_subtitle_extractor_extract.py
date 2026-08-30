import io
from unittest import mock

import vobsub.entrypoint.extract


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
        mock_stdout_flush):
    """extract subcommand writes SRT to stdout and removes the temp work directory."""

    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "en",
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
        "en",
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
        mock_stderr):
    """extract --keep-intermediate leaves the temp work directory on disk."""

    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_keep/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "en",
        "0",
        "--keep-intermediate",
    ])

    assert exit_code == 0
    mock_rmtree.assert_not_called()
    assert "/tmp/vobsub_extract_keep" in mock_stderr.getvalue()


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
        mock_stdout_flush):
    """extract --output-path forwards the per-VOB output directory parent."""

    mock_extract_subtitle_track.return_value = "/tmp/vobsub_extract_abc/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "1",
        "en",
        "0",
        "--output-path",
        "/path/to/output",
    ])

    assert exit_code == 0
    mock_extract_subtitle_track.assert_called_once_with(
        "/path/to/disc",
        1,
        "/tmp/vobsub_extract_abc",
        "en",
        0,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language=None,
        output_path="/path/to/output")
