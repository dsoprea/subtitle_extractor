import io

import vobsub.cli_progress


class _FakeStderr(io.StringIO):
    """StringIO stand-in for stderr with configurable isatty()."""

    def __init__(self, is_tty):
        super().__init__()
        self._is_tty = is_tty

    def isatty(self):
        return self._is_tty


def test_stderr_progress_bar_writes_plain_lines_when_not_tty():
    stderr_stream = _FakeStderr(is_tty=False)
    progress_bar = vobsub.cli_progress.StderrProgressBar(
        2,
        stderr_stream=stderr_stream)

    progress_bar.advance("mux subtitle track")
    progress_bar.advance("demux subtitle payload")
    progress_bar.finish()

    assert stderr_stream.getvalue() == (
        "progress 1/2: mux subtitle track\n"
        "progress 2/2: demux subtitle payload\n")


def test_stderr_progress_bar_writes_carriage_return_when_tty():
    stderr_stream = _FakeStderr(is_tty=True)
    progress_bar = vobsub.cli_progress.StderrProgressBar(
        2,
        stderr_stream=stderr_stream)

    progress_bar.advance("extract VTS_01_2.VOB")
    progress_bar.finish()

    output_text = stderr_stream.getvalue()
    assert output_text.startswith("\rextract VTS_01_2.VOB [")
    assert "1/2" in output_text
    assert output_text.endswith("\n")
