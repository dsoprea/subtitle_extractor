import os

import vobsub.adapter.vob_input


def test_find_mpeg_pack_start_byte_offset_returns_zero_at_file_start(tmp_path):
    """VOB files that start with a pack header need no byte skip."""

    vob_filepath = os.path.join(str(tmp_path), "VTS_01_2.VOB")
    vob_bytes = b"\x00\x00\x01\xba" + b"\x00" * 64

    with open(vob_filepath, "wb") as handle:
        handle.write(vob_bytes)

    vobsub.adapter.vob_input.find_mpeg_pack_start_byte_offset.cache_clear()

    pack_start_byte_offset = vobsub.adapter.vob_input.find_mpeg_pack_start_byte_offset(
        vob_filepath)

    assert pack_start_byte_offset == 0


def test_find_mpeg_pack_start_byte_offset_skips_leading_zero_padding(tmp_path):
    """Some rips prepend a zero block before the first MPEG pack header."""

    vob_filepath = os.path.join(str(tmp_path), "VTS_01_1.VOB")
    leading_padding_bytes = b"\x00" * 16
    vob_bytes = leading_padding_bytes + b"\x00\x00\x01\xba" + b"\x00" * 64

    with open(vob_filepath, "wb") as handle:
        handle.write(vob_bytes)

    vobsub.adapter.vob_input.find_mpeg_pack_start_byte_offset.cache_clear()

    pack_start_byte_offset = vobsub.adapter.vob_input.find_mpeg_pack_start_byte_offset(
        vob_filepath)

    assert pack_start_byte_offset == len(leading_padding_bytes)
