import sys

from tqdm import tqdm


class StderrProgressBar:
    """Render extract progress to stderr with tqdm."""

    def __init__(self, total_steps, stderr_stream=None):
        stderr_stream = stderr_stream if stderr_stream is not None else sys.stderr

        self._progress_bar = tqdm(
            total=max(total_steps, 1),
            file=stderr_stream,
            dynamic_ncols=True)

    def advance(self, step_label):
        """Advance one step and update the tqdm description."""

        self._progress_bar.set_description(str(step_label))
        self._progress_bar.update(1)

    def finish(self):
        """Close the tqdm progress bar."""

        self._progress_bar.close()
