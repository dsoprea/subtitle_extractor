import io

import vobsub.cli_progress


class _FakeStderr(io.StringIO):
    """StringIO stand-in for stderr with configurable isatty()."""

    def __init__(self, is_tty):
        super().__init__()
        self._is_tty = is_tty

    def isatty(self):
        return self._is_tty


def test_stderr_progress_bar_writes_step_labels_with_tqdm():
    stderr_stream = _FakeStderr(is_tty=False)
    progress_bar = vobsub.cli_progress.StderrProgressBar(
        2,
        stderr_stream=stderr_stream)

    progress_bar.advance("mux subtitle track")
    progress_bar.advance("demux subtitle payload")
    progress_bar.finish()

    output_text = stderr_stream.getvalue()
    assert "mux subtitle track" in output_text
    assert "demux subtitle payload" in output_text
    assert "2/2" in output_text


def test_stderr_progress_bar_uses_tqdm_on_tty_stderr():
    stderr_stream = _FakeStderr(is_tty=True)
    progress_bar = vobsub.cli_progress.StderrProgressBar(
        2,
        stderr_stream=stderr_stream)

    progress_bar.advance("extract VTS_01_2.VOB")
    progress_bar.finish()

    output_text = stderr_stream.getvalue()
    assert "extract VTS_01_2.VOB" in output_text
    assert "1/2" in output_text
