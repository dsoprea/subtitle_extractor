from unittest import mock

import pytest

import vobsub.adapter.mkvmerge
import vobsub.adapter.subprocess_run


def test_run_mux_append_sources_accepts_warning_exit_code_when_output_exists(tmp_path):
    """mkvmerge exit code 1 with VobSub warnings still succeeds when output exists."""

    first_segment_mkv_filepath = str(tmp_path / "segment_0.mkv")
    second_segment_mkv_filepath = str(tmp_path / "segment_1.mkv")
    output_mkv_filepath = str(tmp_path / "merged.mkv")

    with open(first_segment_mkv_filepath, "wb") as handle:
        handle.write(b"segment0")
    with open(second_segment_mkv_filepath, "wb") as handle:
        handle.write(b"segment1")

    completed = mock.Mock(returncode=1, stdout="", stderr="warning")

    def _fake_run(command_arguments, **kwargs):
        with open(output_mkv_filepath, "wb") as handle:
            handle.write(b"merged")
        return completed

    with mock.patch("vobsub.adapter.mkvmerge.ensure_mkvmerge_available"):
        with mock.patch("vobsub.adapter.mkvmerge.subprocess.run", side_effect=_fake_run):
            vobsub.adapter.mkvmerge.run_mux_append_sources(
                first_segment_mkv_filepath,
                output_mkv_filepath,
                [second_segment_mkv_filepath])


def test_run_mux_append_sources_raises_when_warning_exit_without_output(tmp_path):
    """mkvmerge exit code 1 without output still fails."""

    first_segment_mkv_filepath = str(tmp_path / "segment_0.mkv")
    second_segment_mkv_filepath = str(tmp_path / "segment_1.mkv")
    output_mkv_filepath = str(tmp_path / "merged.mkv")

    completed = mock.Mock(returncode=1, stdout="", stderr="warning")
    with mock.patch("vobsub.adapter.mkvmerge.ensure_mkvmerge_available"):
        with mock.patch("vobsub.adapter.mkvmerge.subprocess.run", return_value=completed):
            with pytest.raises(vobsub.adapter.subprocess_run.SubprocessCommandError):
                vobsub.adapter.mkvmerge.run_mux_append_sources(
                    first_segment_mkv_filepath,
                    output_mkv_filepath,
                    [second_segment_mkv_filepath])
