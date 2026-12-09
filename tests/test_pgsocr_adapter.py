import os

import vobsub.adapter.pgsocr


def test_ensure_pgsocr_sup_input_filepath_hard_links_extensionless_payload(tmp_path):
    """pgsocr requires a .sup suffix; mkvextract may write an extensionless file."""

    work_directory_path = tmp_path / "work"
    work_directory_path.mkdir()
    extensionless_sup_filepath = work_directory_path / "vobsub_extract_0"
    extensionless_sup_filepath.write_bytes(b"PG")

    resolved_sup_filepath, created_hardlink = (
        vobsub.adapter.pgsocr._ensure_pgsocr_sup_input_filepath(
            str(extensionless_sup_filepath)))

    expected_sup_filepath = str(work_directory_path / "vobsub_extract_0.sup")
    assert resolved_sup_filepath == expected_sup_filepath
    assert created_hardlink is True
    assert os.path.isfile(expected_sup_filepath)
    assert os.path.samefile(
        str(extensionless_sup_filepath),
        expected_sup_filepath)

    os.remove(expected_sup_filepath)
    assert os.path.isfile(str(extensionless_sup_filepath))


def test_ensure_pgsocr_sup_input_filepath_keeps_existing_dot_sup_path(tmp_path):
    """Paths that already end in .sup are passed through unchanged."""

    sup_filepath = tmp_path / "track.sup"
    sup_filepath.write_bytes(b"PG")

    resolved_sup_filepath, created_hardlink = (
        vobsub.adapter.pgsocr._ensure_pgsocr_sup_input_filepath(str(sup_filepath)))

    assert resolved_sup_filepath == str(sup_filepath)
    assert created_hardlink is False