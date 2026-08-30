import glob
import os
import shutil

import vobsub.adapter.mkvextract
import vobsub.adapter.mkvmerge
import vobsub.adapter.pgsocr
import vobsub.adapter.subprocess_run
import vobsub.adapter.subtile_ocr
import vobsub.ass_to_srt
import vobsub.cli_progress
import vobsub.config.disc_input
import vobsub.config.subtitle_stream
import vobsub.disc_input
import vobsub.dvd_subtitle_extract
import vobsub.dvd_subtitle_lsdvd
import vobsub.subtitle_stream


def _resolve_tesseract_language(language, tesseract_language):
    """Return tesseract language code for subtile-ocr."""

    if tesseract_language is not None:
        return tesseract_language

    if len(language) == 2 and language == "en":
        return "eng"

    return language


def _resolve_pgsocr_language(language):
    """Return language code for pgsocr."""

    if len(language) == 2 and language == "en":
        return "eng"

    return language


def _languages_match(requested_language, track_language):
    """Return True when requested and track languages match case-insensitively."""

    return requested_language.lower() == track_language.lower()


def _validate_track_selection(subtitle_stream_record, language, track_index):
    """Raise ValueError when language or track_index do not match the record."""

    if subtitle_stream_record.track_index != track_index:
        raise ValueError(
            "internal track index mismatch for track_index={track_index}".format(
                track_index=track_index))

    if not _languages_match(language, subtitle_stream_record.language):
        raise ValueError(
            "language mismatch for track_index={track_index}: requested "
            "language={requested_language}, track language={track_language}".format(
                track_index=track_index,
                requested_language=language,
                track_language=subtitle_stream_record.language))


def _load_identify_json_with_bluray_iso_fallback(disc_input):
    """Run mkvmerge identify, retrying Blu-ray ISO when DVD ISO fails."""

    mkvmerge_title_selection_arguments = (
        vobsub.disc_input.build_mkvmerge_title_selection_arguments(disc_input))

    try:
        return (
            vobsub.adapter.mkvmerge.run_identify_json(
                disc_input.mkvmerge_source,
                mkvmerge_title_selection_arguments=mkvmerge_title_selection_arguments),
            disc_input)
    except vobsub.adapter.subprocess_run.SubprocessCommandError:
        if disc_input.disc_kind != vobsub.config.disc_input.DISC_KIND_DVD_ISO:
            raise

    bluray_disc_input = vobsub.disc_input.build_bluray_iso_disc_input(
        disc_input.disc_root,
        title_number=disc_input.title_number)
    bluray_title_selection_arguments = (
        vobsub.disc_input.build_mkvmerge_title_selection_arguments(bluray_disc_input))
    identify_json = vobsub.adapter.mkvmerge.run_identify_json(
        bluray_disc_input.mkvmerge_source,
        mkvmerge_title_selection_arguments=bluray_title_selection_arguments)

    return identify_json, bluray_disc_input


def load_subtitle_stream_records(disc_root, title_number):
    """Classify disc_root and return subtitle stream records."""

    disc_input = vobsub.disc_input.classify_disc_root(
        disc_root,
        title_number)

    if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
        subtitle_stream_records = (
            vobsub.dvd_subtitle_lsdvd.build_subtitle_stream_records_from_lsdvd(
                disc_input.disc_root,
                disc_input.title_number))

        return subtitle_stream_records, disc_input

    identify_json, resolved_disc_input = _load_identify_json_with_bluray_iso_fallback(
        disc_input)
    subtitle_stream_records = vobsub.subtitle_stream.build_subtitle_stream_records(
        identify_json)

    return subtitle_stream_records, resolved_disc_input


def _build_output_srt_filepath(output_directory_path, language, track_index):
    """Return final SRT filepath for one extraction."""

    output_filename = "{language}_{track_index}.srt".format(
        language=language,
        track_index=track_index)

    return os.path.join(output_directory_path, output_filename)


def _build_temp_mkv_filepath(output_directory_path, track_index):
    """Return temp MKV filepath for subtitle-only mux."""

    return os.path.join(
        output_directory_path,
        ".vobsub_temp_{track_index}.mkv".format(track_index=track_index))


def _build_extract_prefix(output_directory_path, track_index):
    """Return mkvextract output prefix for one track."""

    return os.path.join(
        output_directory_path,
        "vobsub_extract_{track_index}".format(track_index=track_index))


def _find_extracted_filepath(output_directory_path, track_index, extension):
    """Return filepath for mkvextract output with given extension."""

    prefix = _build_extract_prefix(output_directory_path, track_index)

    return "{prefix}{extension}".format(
        prefix=prefix,
        extension=extension)


def _move_file_to_output(source_filepath, destination_filepath):
    """Move source_filepath to destination_filepath, replacing destination."""

    if os.path.isfile(destination_filepath):
        os.remove(destination_filepath)

    shutil.move(source_filepath, destination_filepath)


def _find_pgsocr_output_srt(output_directory_path, sup_filepath):
    """Return the SRT filepath pgsocr wrote for sup_filepath."""

    sup_basename = os.path.basename(sup_filepath)
    sup_stem, _ = os.path.splitext(sup_basename)
    candidate_filepath = os.path.join(output_directory_path, "{stem}.srt".format(stem=sup_stem))

    if os.path.isfile(candidate_filepath):
        return candidate_filepath

    srt_filepaths = sorted(glob.glob(os.path.join(output_directory_path, "*.srt")))
    if len(srt_filepaths) == 0:
        raise RuntimeError(
            "pgsocr did not create an SRT file under {output_directory_path}".format(
                output_directory_path=output_directory_path))

    return srt_filepaths[-1]


def _get_single_subtitle_track_id_from_mkv(mkv_filepath):
    """Return mkvmerge track id for the only subtitle track in mkv_filepath."""

    identify_json = vobsub.adapter.mkvmerge.run_identify_json(mkv_filepath)
    subtitle_stream_records = vobsub.subtitle_stream.build_subtitle_stream_records(
        identify_json)

    if len(subtitle_stream_records) != 1:
        raise RuntimeError(
            "expected exactly one subtitle track in temp MKV: {mkv_filepath}".format(
                mkv_filepath=mkv_filepath))

    return subtitle_stream_records[0].mkvmerge_track_id


def _convert_text_extract_to_srt(
        output_directory_path,
        track_index,
        codec_kind,
        output_srt_filepath):
    """Convert mkvextract text output to final SRT."""

    if codec_kind == vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8:
        extracted_srt_filepath = _find_extracted_filepath(
            output_directory_path,
            track_index,
            ".srt")
        _move_file_to_output(extracted_srt_filepath, output_srt_filepath)

        return

    if codec_kind == vobsub.config.subtitle_stream.CODEC_KIND_TEXT_ASS:
        extracted_ass_filepath = _find_extracted_filepath(
            output_directory_path,
            track_index,
            ".ass")
        vobsub.ass_to_srt.convert_ass_file_to_srt(
            extracted_ass_filepath,
            output_srt_filepath)

        return

    raise ValueError(
        "track is not a text subtitle codec kind: {codec_kind}".format(
            codec_kind=codec_kind))


def _convert_vobsub_extract_to_srt(
        output_directory_path,
        track_index,
        output_srt_filepath,
        tesseract_language,
        ifo_filepath):
    """OCR mkvextract VobSub output to final SRT."""

    idx_filepath = _find_extracted_filepath(
        output_directory_path,
        track_index,
        ".idx")

    vobsub.adapter.subtile_ocr.run_subtile_ocr(
        idx_filepath,
        output_srt_filepath,
        tesseract_language,
        ifo_filepath=ifo_filepath)


def _convert_pgs_extract_to_srt(
        output_directory_path,
        track_index,
        output_srt_filepath,
        ocr_language):
    """OCR mkvextract PGS output to final SRT."""

    sup_filepath = _find_extracted_filepath(
        output_directory_path,
        track_index,
        ".sup")

    vobsub.adapter.pgsocr.run_pgsocr(
        sup_filepath,
        output_directory_path,
        ocr_language)

    pgsocr_srt_filepath = _find_pgsocr_output_srt(
        output_directory_path,
        sup_filepath)

    if pgsocr_srt_filepath != output_srt_filepath:
        _move_file_to_output(pgsocr_srt_filepath, output_srt_filepath)


def _remove_intermediate_paths(path_filepaths):
    """Remove intermediate files when present."""

    for filepath in path_filepaths:
        if os.path.isfile(filepath):
            os.remove(filepath)


def _collect_intermediate_filepaths(output_directory_path, track_index):
    """Return intermediate file paths for one extraction."""

    intermediate_filepaths = [
        _build_temp_mkv_filepath(output_directory_path, track_index),
        _find_extracted_filepath(output_directory_path, track_index, ".srt"),
        _find_extracted_filepath(output_directory_path, track_index, ".ass"),
        _find_extracted_filepath(output_directory_path, track_index, ".idx"),
        _find_extracted_filepath(output_directory_path, track_index, ".sub"),
        _find_extracted_filepath(output_directory_path, track_index, ".sup"),
    ]

    return intermediate_filepaths


def _build_bluray_extract_progress_step_count():
    """Return total extract progress steps for one Blu-ray subtitle track."""

    return 3


def extract_subtitle_track(
        disc_root,
        title_number,
        output_directory_path,
        language,
        track_index,
        *,
        keep_intermediate=False,
        ifo_filepath=None,
        tesseract_language=None,
        output_path=None):
    """Extract one subtitle track to SRT under output_directory_path."""

    os.makedirs(output_directory_path, exist_ok=True)

    per_vob_output_directory_path = None
    if output_path is not None:
        os.makedirs(output_path, exist_ok=True)
        per_vob_output_directory_path = os.path.join(output_path, "per_vob")
        os.makedirs(per_vob_output_directory_path, exist_ok=True)

    subtitle_stream_records, disc_input = load_subtitle_stream_records(
        disc_root,
        title_number)

    if track_index < 0 or track_index >= len(subtitle_stream_records):
        raise ValueError(
            "track_index out of range: {track_index} (subtitle track count "
            "is {track_count})".format(
                track_index=track_index,
                track_count=len(subtitle_stream_records)))

    subtitle_stream_record = vobsub.subtitle_stream.get_subtitle_stream_record_by_track_index(
        subtitle_stream_records,
        track_index)
    _validate_track_selection(subtitle_stream_record, language, track_index)

    if ifo_filepath is None:
        ifo_filepath = vobsub.disc_input.discover_dvd_ifo_filepath(disc_input)

    output_srt_filepath = _build_output_srt_filepath(
        output_directory_path,
        language,
        track_index)

    progress_bar = None

    try:
        if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
            if subtitle_stream_record.dvd_stream_id is None:
                raise ValueError(
                    "DVD subtitle track is missing dvd_stream_id for "
                    "track_index={track_index}".format(track_index=track_index))

            resolved_tesseract_language = _resolve_tesseract_language(
                language,
                tesseract_language)
            vobsub.dvd_subtitle_extract.extract_dvd_subtitle_to_srt(
                disc_input,
                subtitle_stream_record.dvd_stream_id,
                output_srt_filepath,
                tesseract_language=resolved_tesseract_language,
                keep_intermediate=keep_intermediate,
                show_progress=True,
                per_vob_output_directory_path=per_vob_output_directory_path)

            return output_srt_filepath

        progress_bar = vobsub.cli_progress.StderrProgressBar(
            _build_bluray_extract_progress_step_count())

        temp_mkv_filepath = _build_temp_mkv_filepath(output_directory_path, track_index)
        mkvmerge_title_selection_arguments = (
            vobsub.disc_input.build_mkvmerge_title_selection_arguments(disc_input))

        progress_bar.advance("mux subtitle track")
        vobsub.adapter.mkvmerge.run_mux_subtitle_only(
            disc_input.mkvmerge_source,
            temp_mkv_filepath,
            subtitle_stream_record.mkvmerge_track_id,
            mkvmerge_append_sources=disc_input.mkvmerge_append_sources,
            mkvmerge_title_selection_arguments=mkvmerge_title_selection_arguments)
        temp_mkv_track_id = _get_single_subtitle_track_id_from_mkv(temp_mkv_filepath)
        extract_prefix = _build_extract_prefix(output_directory_path, track_index)

        progress_bar.advance("demux subtitle payload")
        vobsub.adapter.mkvextract.run_extract_track(
            temp_mkv_filepath,
            temp_mkv_track_id,
            extract_prefix)

        codec_kind = subtitle_stream_record.codec_kind

        if codec_kind in (
                vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8,
                vobsub.config.subtitle_stream.CODEC_KIND_TEXT_ASS):
            progress_bar.advance("convert to SRT")
            _convert_text_extract_to_srt(
                output_directory_path,
                track_index,
                codec_kind,
                output_srt_filepath)

        elif codec_kind == vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB:
            resolved_tesseract_language = _resolve_tesseract_language(
                language,
                tesseract_language)
            progress_bar.advance("OCR VobSub to SRT")
            _convert_vobsub_extract_to_srt(
                output_directory_path,
                track_index,
                output_srt_filepath,
                resolved_tesseract_language,
                ifo_filepath)

        elif codec_kind == vobsub.config.subtitle_stream.CODEC_KIND_PGS:
            resolved_ocr_language = _resolve_pgsocr_language(language)
            progress_bar.advance("OCR PGS to SRT")
            _convert_pgs_extract_to_srt(
                output_directory_path,
                track_index,
                output_srt_filepath,
                resolved_ocr_language)

        else:
            raise ValueError(
                "unsupported subtitle codec for track_index={track_index}: "
                "codec_id={codec_id}, codec={codec}".format(
                    track_index=track_index,
                    codec_id=subtitle_stream_record.codec_id,
                    codec=subtitle_stream_record.codec))

        if not keep_intermediate:
            intermediate_filepaths = _collect_intermediate_filepaths(
                output_directory_path,
                track_index)
            _remove_intermediate_paths(intermediate_filepaths)

        return output_srt_filepath
    finally:
        if progress_bar is not None:
            progress_bar.finish()
