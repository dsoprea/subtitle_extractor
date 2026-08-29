from unittest import mock

import vobsub.entrypoint.extract


@mock.patch("vobsub.extract_subtitle.extract_subtitle_track")
def test_extract_main_calls_orchestrator(mock_extract_subtitle_track):
    """extract subcommand forwards positionals and flags to extract_subtitle_track."""

    mock_extract_subtitle_track.return_value = "/tmp/out/en_0.srt"

    exit_code = vobsub.entrypoint.extract.main([
        "/path/to/disc",
        "/tmp/out",
        "en",
        "0",
        "--tesseract-lang",
        "eng",
    ])

    assert exit_code == 0
    mock_extract_subtitle_track.assert_called_once_with(
        "/path/to/disc",
        "/tmp/out",
        "en",
        0,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language="eng",
        title_number=None)
