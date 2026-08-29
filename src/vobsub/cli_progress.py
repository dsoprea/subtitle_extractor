import sys


_PROGRESS_BAR_WIDTH = 40


class StderrProgressBar:
    """Render extract progress to stderr."""

    def __init__(self, total_steps, stderr_stream=None):
        self._total_steps = max(total_steps, 1)
        self._completed_steps = 0
        self._stderr_stream = stderr_stream if stderr_stream is not None else sys.stderr

    def advance(self, step_label):
        """Advance one step and render the progress bar."""

        self._completed_steps = self._completed_steps + 1
        self._write_progress(step_label)

    def finish(self):
        """Finish the progress bar with a trailing newline."""

        if self._stderr_stream.isatty():
            self._stderr_stream.write("\n")

        self._stderr_stream.flush()

    def _write_progress(self, step_label):
        """Write one progress update to stderr."""

        if self._stderr_stream.isatty():
            self._write_tty_progress(step_label)

            return

        self._stderr_stream.write(
            "progress {completed_steps}/{total_steps}: {step_label}\n".format(
                completed_steps=self._completed_steps,
                total_steps=self._total_steps,
                step_label=step_label))
        self._stderr_stream.flush()

    def _write_tty_progress(self, step_label):
        """Write a carriage-return progress bar for interactive stderr."""

        progress_fraction = self._completed_steps / self._total_steps
        filled_width = int(_PROGRESS_BAR_WIDTH * progress_fraction)
        unfilled_width = _PROGRESS_BAR_WIDTH - filled_width
        progress_bar_text = ("=" * filled_width) + (">" if filled_width < _PROGRESS_BAR_WIDTH else "") + (" " * max(unfilled_width - (1 if filled_width < _PROGRESS_BAR_WIDTH else 0), 0))
        progress_line = "{step_label} [{progress_bar_text}] {completed_steps}/{total_steps}".format(
            step_label=step_label,
            progress_bar_text=progress_bar_text,
            completed_steps=self._completed_steps,
            total_steps=self._total_steps)

        self._stderr_stream.write("\r{progress_line}".format(
            progress_line=progress_line.ljust(100)))
        self._stderr_stream.flush()
