import os

import vobsub.bluray_playlist_mkvmerge
import vobsub.config.disc_input


class DiscInput:
    """Validated disc root with mkvmerge source string."""

    def __init__(
            self,
            disc_root,
            disc_kind,
            mkvmerge_source,
            mkvmerge_append_sources=None,
            title_number=None):
        self.disc_root = disc_root
        self.disc_kind = disc_kind
        self.mkvmerge_source = mkvmerge_source
        self.mkvmerge_append_sources = mkvmerge_append_sources or []
        self.title_number = title_number


def _normalize_disc_root(disc_root):
    """Return absolute disc root path."""

    return os.path.abspath(disc_root)


def _extension_is_iso(extension):
    """Return True when extension is a supported disc image suffix."""

    return extension in vobsub.config.disc_input.ISO_EXTENSIONS


def _directory_contains_child(directory_path, child_name):
    """Return True when directory_path contains a child directory child_name."""

    child_path = os.path.join(directory_path, child_name)

    return os.path.isdir(child_path)


def discover_main_dvd_title_number(disc_root):
    """Return the main DVD title number for a VIDEO_TS rip."""

    video_ts_path = os.path.join(
        disc_root,
        vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME)

    title_numbers = []
    for entry_name in os.listdir(video_ts_path):
        if not entry_name.startswith("VTS_"):
            continue
        if not entry_name.endswith("_1.VOB"):
            continue

        title_number_text = entry_name[4:6]
        title_numbers.append(int(title_number_text))

    if len(title_numbers) == 0:
        raise ValueError(
            "DVD rip has no title VOB files under {video_ts_path}".format(
                video_ts_path=video_ts_path))

    return min(title_numbers)


def _validate_dvd_title_number_exists(disc_root, title_number):
    """Raise ValueError when title_number has no multiplex VOB on disc_root."""

    video_ts_path = os.path.join(
        disc_root,
        vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME)
    first_vob_filename = "VTS_{title_number:02d}_1.VOB".format(
        title_number=title_number)
    first_vob_filepath = os.path.join(video_ts_path, first_vob_filename)

    if not os.path.isfile(first_vob_filepath):
        raise ValueError(
            "DVD title {title_number} does not exist under {video_ts_path}".format(
                title_number=title_number,
                video_ts_path=video_ts_path))


def resolve_dvd_title_number(disc_root, title_number, disc_kind):
    """Return DVD title number, validating the title exists on folder rips."""

    if disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
        _validate_dvd_title_number_exists(disc_root, title_number)

    return title_number


def _discover_dvd_title_vob_filepaths(disc_root, title_number):
    """Return ordered title VOB filepaths for one DVD title set."""

    video_ts_path = os.path.join(
        disc_root,
        vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME)

    title_vob_prefix = "VTS_{title_number:02d}_".format(
        title_number=title_number)

    title_vob_filepaths = []
    for entry_name in sorted(os.listdir(video_ts_path)):
        if not entry_name.startswith(title_vob_prefix):
            continue
        if not entry_name.endswith(".VOB"):
            continue
        if entry_name.endswith("_0.VOB"):
            continue

        title_vob_filepaths.append(os.path.join(video_ts_path, entry_name))

    if len(title_vob_filepaths) == 0:
        raise ValueError(
            "DVD rip has no multiplex VOB files for title {title_number} under "
            "{video_ts_path}".format(
                title_number=title_number,
                video_ts_path=video_ts_path))

    return title_vob_filepaths


def _build_dvd_folder_disc_input(disc_root, title_number):
    """Return DiscInput for a DVD folder rip using title VOB filepaths."""

    resolved_title_number = resolve_dvd_title_number(
        disc_root,
        title_number,
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER)
    title_vob_filepaths = _discover_dvd_title_vob_filepaths(
        disc_root,
        resolved_title_number)

    return DiscInput(
        disc_root,
        vobsub.config.disc_input.DISC_KIND_DVD_FOLDER,
        title_vob_filepaths[0],
        mkvmerge_append_sources=title_vob_filepaths[1:],
        title_number=resolved_title_number)


def _classify_directory_disc_root(disc_root, title_number):
    """Classify a directory disc root as DVD or Blu-ray folder."""

    if _directory_contains_child(
            disc_root,
            vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME):

        return _build_dvd_folder_disc_input(disc_root, title_number)

    if _directory_contains_child(
            disc_root,
            vobsub.config.disc_input.BDMV_DIRECTORY_NAME):

        bluray_source = "{prefix}{disc_root}".format(
            prefix=vobsub.config.disc_input.BLURAY_MKVMERGE_PREFIX,
            disc_root=disc_root)

        return DiscInput(
            disc_root,
            vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER,
            bluray_source,
            title_number=title_number)

    raise ValueError(
        "disc root is not a DVD or Blu-ray rip: missing {video_ts} and {bdmv} "
        "under {disc_root}".format(
            video_ts=vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME,
            bdmv=vobsub.config.disc_input.BDMV_DIRECTORY_NAME,
            disc_root=disc_root))


def _classify_file_disc_root(disc_root, title_number):
    """Classify a file disc root as DVD or Blu-ray ISO."""

    _, extension = os.path.splitext(disc_root)
    extension = extension.lower()

    if extension == vobsub.config.disc_input.MKV_EXTENSION:
        raise ValueError(
            "MKV is not accepted as disc input: {disc_root}".format(
                disc_root=disc_root))

    if not _extension_is_iso(extension):
        raise ValueError(
            "disc image must use one of {extensions}: {disc_root}".format(
                extensions=", ".join(vobsub.config.disc_input.ISO_EXTENSIONS),
                disc_root=disc_root))

    return DiscInput(
        disc_root,
        vobsub.config.disc_input.DISC_KIND_DVD_ISO,
        disc_root,
        title_number=title_number)


def detect_disc_kind(disc_root):
    """Return disc kind for disc_root without selecting a title."""

    normalized_disc_root = _normalize_disc_root(disc_root)

    if os.path.isfile(normalized_disc_root):
        _, extension = os.path.splitext(normalized_disc_root)
        extension = extension.lower()

        if extension == vobsub.config.disc_input.MKV_EXTENSION:
            raise ValueError(
                "MKV is not accepted as disc input: {disc_root}".format(
                    disc_root=normalized_disc_root))

        if not _extension_is_iso(extension):
            raise ValueError(
                "disc image must use one of {extensions}: {disc_root}".format(
                    extensions=", ".join(vobsub.config.disc_input.ISO_EXTENSIONS),
                    disc_root=normalized_disc_root))

        return vobsub.config.disc_input.DISC_KIND_DVD_ISO

    if os.path.isdir(normalized_disc_root):
        if _directory_contains_child(
                normalized_disc_root,
                vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME):
            return vobsub.config.disc_input.DISC_KIND_DVD_FOLDER

        if _directory_contains_child(
                normalized_disc_root,
                vobsub.config.disc_input.BDMV_DIRECTORY_NAME):
            return vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER

        raise ValueError(
            "disc root is not a DVD or Blu-ray rip: missing {video_ts} and {bdmv} "
            "under {disc_root}".format(
                video_ts=vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME,
                bdmv=vobsub.config.disc_input.BDMV_DIRECTORY_NAME,
                disc_root=normalized_disc_root))

    raise ValueError(
        "disc root does not exist: {disc_root}".format(
            disc_root=normalized_disc_root))


def classify_disc_root(disc_root, title_number):
    """Validate disc_root and return DiscInput with mkvmerge source."""

    normalized_disc_root = _normalize_disc_root(disc_root)

    if os.path.isfile(normalized_disc_root):
        return _classify_file_disc_root(normalized_disc_root, title_number)

    if os.path.isdir(normalized_disc_root):
        return _classify_directory_disc_root(normalized_disc_root, title_number)

    raise ValueError(
        "disc root does not exist: {disc_root}".format(
            disc_root=normalized_disc_root))


def build_bluray_iso_disc_input(disc_root, title_number):
    """Return DiscInput for a Blu-ray ISO using bluray: mkvmerge source."""

    normalized_disc_root = _normalize_disc_root(disc_root)
    bluray_source = "{prefix}{disc_root}".format(
        prefix=vobsub.config.disc_input.BLURAY_MKVMERGE_PREFIX,
        disc_root=normalized_disc_root)

    return DiscInput(
        normalized_disc_root,
        vobsub.config.disc_input.DISC_KIND_BLURAY_ISO,
        bluray_source,
        title_number=title_number)


def build_mkvmerge_identify_invocation(disc_input):
    """Return mkvmerge source and argv prefix for --identify.

    mkvmerge identification mode accepts only the source path; --playlist and
    similar title selection apply to mux, not identify. Blu-ray folder rips use
    the MPLS filepath for the selected title_number.
    """

    if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER:
        mpls_filepath = (
            vobsub.bluray_playlist_mkvmerge.resolve_mpls_filepath_for_title_number(
                disc_input.disc_root,
                disc_input.title_number))

        return mpls_filepath, []

    if disc_input.disc_kind in (
            vobsub.config.disc_input.DISC_KIND_DVD_ISO,
            vobsub.config.disc_input.DISC_KIND_DVD_FOLDER):
        mkvmerge_title_selection_arguments = (
            build_mkvmerge_title_selection_arguments(disc_input))

        return disc_input.mkvmerge_source, mkvmerge_title_selection_arguments

    if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_ISO:
        return disc_input.mkvmerge_source, []

    return disc_input.mkvmerge_source, []


def build_mkvmerge_mux_invocation(disc_input):
    """Return mkvmerge input source and per-input options for subtitle mux.

    mkvmerge no longer accepts --playlist; Blu-ray folder rips mux from the
    MPLS filepath for the selected title_number (same ordering as list_titles).
    """

    if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER:
        mpls_filepath = (
            vobsub.bluray_playlist_mkvmerge.resolve_mpls_filepath_for_title_number(
                disc_input.disc_root,
                disc_input.title_number))

        return mpls_filepath, []

    if disc_input.disc_kind in (
            vobsub.config.disc_input.DISC_KIND_DVD_ISO,
            vobsub.config.disc_input.DISC_KIND_DVD_FOLDER):
        mkvmerge_title_selection_arguments = (
            build_mkvmerge_title_selection_arguments(disc_input))

        return disc_input.mkvmerge_source, mkvmerge_title_selection_arguments

    if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_ISO:
        return disc_input.mkvmerge_source, []

    return disc_input.mkvmerge_source, []


def build_mkvmerge_title_selection_arguments(disc_input):
    """Return mkvmerge --title arguments for DVD disc_input.title_number."""

    if disc_input.disc_kind in (
            vobsub.config.disc_input.DISC_KIND_DVD_ISO,
            vobsub.config.disc_input.DISC_KIND_DVD_FOLDER):
        return [
            "--title",
            str(disc_input.title_number),
        ]

    return []


def discover_dvd_ifo_filepath(disc_input):
    """Return a VIDEO_TS IFO filepath for VobSub palette when present."""

    if disc_input.disc_kind not in (
            vobsub.config.disc_input.DISC_KIND_DVD_FOLDER,
            vobsub.config.disc_input.DISC_KIND_DVD_ISO):
        return None

    if disc_input.disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_ISO:
        return None

    video_ts_path = os.path.join(
        disc_input.disc_root,
        vobsub.config.disc_input.VIDEO_TS_DIRECTORY_NAME)

    if not os.path.isdir(video_ts_path):
        return None

    if disc_input.title_number is not None:
        title_ifo_filepath = os.path.join(
            video_ts_path,
            "VTS_{title_number:02d}_0.IFO".format(
                title_number=disc_input.title_number))
        if os.path.isfile(title_ifo_filepath):
            return title_ifo_filepath

    candidate_ifo_filepath = os.path.join(video_ts_path, "VTS_01_0.IFO")
    if os.path.isfile(candidate_ifo_filepath):
        return candidate_ifo_filepath

    for entry_name in sorted(os.listdir(video_ts_path)):
        if not entry_name.endswith("_0.IFO"):
            continue
        ifo_filepath = os.path.join(video_ts_path, entry_name)
        if os.path.isfile(ifo_filepath):
            return ifo_filepath

    return None
