import os

import vobsub.adapter.ffmpeg
import vobsub.adapter.ffprobe
import vobsub.adapter.mkvmerge


def _list_title_vob_filepaths(disc_input):
    """Return ordered title VOB filepaths from disc_input."""

    title_vob_filepaths = [disc_input.mkvmerge_source]
    title_vob_filepaths.extend(disc_input.mkvmerge_append_sources)

    return title_vob_filepaths


def _filter_vob_filepaths_with_dvd_subtitle_stream(
        title_vob_filepaths,
        dvd_stream_id):
    """Return VOB filepaths that contain dvd_stream_id."""

    matching_vob_filepaths = []

    for vob_filepath in title_vob_filepaths:
        if vobsub.adapter.ffprobe.vob_filepath_has_dvd_subtitle_stream(
                vob_filepath,
                dvd_stream_id):
            matching_vob_filepaths.append(vob_filepath)

    return matching_vob_filepaths


def _build_segment_mkv_filepath(output_directory_path, segment_index):
    """Return temp segment MKV path for one VOB subtitle extract."""

    return os.path.join(
        output_directory_path,
        ".vobsub_dvd_segment_{segment_index}.mkv".format(
            segment_index=segment_index))


def _merge_segment_mkv_filepaths(segment_mkv_filepaths, output_mkv_filepath):
    """Merge segment MKVs into output_mkv_filepath."""

    if len(segment_mkv_filepaths) == 0:
        raise RuntimeError("no DVD subtitle segments to merge")

    if len(segment_mkv_filepaths) == 1:
        os.replace(segment_mkv_filepaths[0], output_mkv_filepath)

        return

    first_segment_mkv_filepath = segment_mkv_filepaths[0]
    append_segment_mkv_filepaths = segment_mkv_filepaths[1:]

    vobsub.adapter.mkvmerge.run_mux_append_sources(
        first_segment_mkv_filepath,
        output_mkv_filepath,
        append_segment_mkv_filepaths)


def build_dvd_subtitle_temp_mkv(
        disc_input,
        dvd_stream_id,
        output_mkv_filepath):
    """Mux one DVD subtitle stream from title VOBs into output_mkv_filepath."""

    output_directory_path = os.path.dirname(output_mkv_filepath)
    title_vob_filepaths = _list_title_vob_filepaths(disc_input)
    matching_vob_filepaths = _filter_vob_filepaths_with_dvd_subtitle_stream(
        title_vob_filepaths,
        dvd_stream_id)

    if len(matching_vob_filepaths) == 0:
        raise RuntimeError(
            "no title VOB files contain DVD subtitle stream id "
            "0x{stream_id:02x}".format(
                stream_id=dvd_stream_id))

    segment_mkv_filepaths = []
    segment_index = 0

    try:
        for vob_filepath in matching_vob_filepaths:
            segment_mkv_filepath = _build_segment_mkv_filepath(
                output_directory_path,
                segment_index)
            vobsub.adapter.ffmpeg.run_extract_dvd_subtitle_stream(
                vob_filepath,
                dvd_stream_id,
                segment_mkv_filepath)
            segment_mkv_filepaths.append(segment_mkv_filepath)
            segment_index = segment_index + 1

        if os.path.isfile(output_mkv_filepath):
            os.remove(output_mkv_filepath)

        _merge_segment_mkv_filepaths(segment_mkv_filepaths, output_mkv_filepath)
    finally:
        for segment_mkv_filepath in segment_mkv_filepaths:
            if os.path.isfile(segment_mkv_filepath):
                os.remove(segment_mkv_filepath)
