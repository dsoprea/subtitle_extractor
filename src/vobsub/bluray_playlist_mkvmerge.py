import glob
import os

import vobsub.adapter.mkvmerge
import vobsub.config.disc_input


MKVMERGE_CONTAINER_DURATION_NANOSECONDS = 1000000000


class BlurayPlaylistRecord:
    """One Blu-ray playlist entry from mkvmerge identify."""

    def __init__(
            self,
            title_number,
            length_seconds,
            chapter_count,
            subpicture_count,
            is_longest_track,
            video_width=None,
            video_height=None,
            video_format=None,
            playlist_mpls_name=None):
        self.title_number = title_number
        self.length_seconds = length_seconds
        self.chapter_count = chapter_count
        self.subpicture_count = subpicture_count
        self.is_longest_track = is_longest_track
        self.video_width = video_width
        self.video_height = video_height
        self.video_format = video_format
        self.playlist_mpls_name = playlist_mpls_name


def build_bluray_mkvmerge_source(disc_root):
    """Return mkvmerge bluray: source string for disc_root."""

    normalized_disc_root = os.path.abspath(disc_root)
    bluray_source = "{prefix}{disc_root}".format(
        prefix=vobsub.config.disc_input.BLURAY_MKVMERGE_PREFIX,
        disc_root=normalized_disc_root)

    return bluray_source


def _discover_playlist_mpls_filepaths(disc_root):
    """Return sorted MPLS filepaths under BDMV/PLAYLIST for one Blu-ray folder rip."""

    normalized_disc_root = os.path.abspath(disc_root)
    playlist_directory_path = os.path.join(
        normalized_disc_root,
        vobsub.config.disc_input.BDMV_DIRECTORY_NAME,
        "PLAYLIST")
    mpls_glob_pattern = os.path.join(playlist_directory_path, "*.mpls")

    return sorted(glob.glob(mpls_glob_pattern))


def resolve_mpls_filepath_for_title_number(disc_root, title_number):
    """Return MPLS filepath for list_titles title_number on a Blu-ray folder rip."""

    if title_number < 1:
        raise ValueError(
            "Blu-ray playlist index must be at least 1, not "
            "{title_number}".format(title_number=title_number))

    mpls_filepaths = _discover_playlist_mpls_filepaths(disc_root)
    playlist_index = title_number - 1

    if playlist_index >= len(mpls_filepaths):
        raise ValueError(
            "Blu-ray playlist {title_number} does not exist on {disc_root}".format(
                title_number=title_number,
                disc_root=disc_root))

    return mpls_filepaths[playlist_index]


def _read_container_duration_seconds(identify_json):
    """Return container duration in seconds from mkvmerge identify JSON."""

    try:
        container_properties = identify_json["container"]["properties"]
    except KeyError:
        return 0.0

    duration_raw = None

    try:
        duration_raw = container_properties["playlist_duration"]
    except KeyError:
        try:
            duration_raw = container_properties["duration"]
        except KeyError:
            return 0.0

    duration_seconds = float(duration_raw) / MKVMERGE_CONTAINER_DURATION_NANOSECONDS

    return duration_seconds


def _read_chapter_count(identify_json):
    """Return chapter count from mkvmerge identify JSON."""

    try:
        container_properties = identify_json["container"]["properties"]
    except KeyError:
        container_properties = {}

    try:
        return int(container_properties["playlist_chapters"])
    except KeyError:
        pass

    try:
        chapters = identify_json["chapters"]
    except KeyError:
        return 0

    chapter_count = 0

    for chapter in chapters:
        try:
            chapter_count = chapter_count + int(chapter["num_entries"])
        except KeyError:
            chapter_count = chapter_count + 1

    return chapter_count


def _read_subtitle_track_count(identify_json):
    """Return subtitle track count from mkvmerge identify JSON."""

    subtitle_track_count = 0

    for track in identify_json["tracks"]:
        if track["type"] == "subtitles":
            subtitle_track_count = subtitle_track_count + 1

    return subtitle_track_count


def _read_playlist_mpls_name(identify_json, mpls_filepath):
    """Return MPLS basename from identify JSON or the source filepath."""

    try:
        file_name = identify_json["file_name"]
    except KeyError:
        file_name = mpls_filepath

    return os.path.basename(file_name)


def _read_first_video_track_properties(identify_json):
    """Return properties dict for the first video track, or empty dict."""

    for track in identify_json["tracks"]:
        if track["type"] != "video":
            continue

        return track["properties"]

    return {}


def _read_video_width_height(video_properties):
    """Return (width, height) from mkvmerge video track properties."""

    try:
        pixel_dimensions = video_properties["pixel_dimensions"]
    except KeyError:
        pixel_dimensions = None

    if isinstance(pixel_dimensions, str):
        dimension_parts = pixel_dimensions.split("x")
        if len(dimension_parts) == 2:
            return int(dimension_parts[0]), int(dimension_parts[1])

    if isinstance(pixel_dimensions, dict):
        return pixel_dimensions["width"], pixel_dimensions["height"]

    try:
        width = video_properties["width"]
        height = video_properties["height"]
    except KeyError:
        return None, None

    return width, height


def _read_video_format_label(video_properties, video_height):
    """Return a short definition label for one Blu-ray video track."""

    try:
        video_format = video_properties["format"]
    except KeyError:
        video_format = None

    if video_format is not None and video_format != "":
        return video_format

    if video_height is None:
        return ""

    if video_height >= 1080:
        return "1080p"

    if video_height >= 720:
        return "720p"

    if video_height >= 480:
        return "480p"

    return ""


def _build_bluray_playlist_record(identify_json, title_number, mpls_filepath):
    """Build one BlurayPlaylistRecord from mkvmerge identify JSON."""

    length_seconds = _read_container_duration_seconds(identify_json)
    chapter_count = _read_chapter_count(identify_json)
    subtitle_track_count = _read_subtitle_track_count(identify_json)
    playlist_mpls_name = _read_playlist_mpls_name(identify_json, mpls_filepath)
    video_properties = _read_first_video_track_properties(identify_json)
    video_width, video_height = _read_video_width_height(video_properties)
    video_format = _read_video_format_label(video_properties, video_height)

    return BlurayPlaylistRecord(
        title_number=title_number,
        length_seconds=length_seconds,
        chapter_count=chapter_count,
        subpicture_count=subtitle_track_count,
        is_longest_track=False,
        video_width=video_width,
        video_height=video_height,
        video_format=video_format,
        playlist_mpls_name=playlist_mpls_name)


def _mark_longest_bluray_playlist(bluray_playlist_records):
    """Set is_longest_track on the playlist with the greatest duration."""

    if len(bluray_playlist_records) == 0:
        return

    longest_record = bluray_playlist_records[0]

    for bluray_playlist_record in bluray_playlist_records:
        if bluray_playlist_record.length_seconds > longest_record.length_seconds:
            longest_record = bluray_playlist_record

    for bluray_playlist_record in bluray_playlist_records:
        bluray_playlist_record.is_longest_track = (
            bluray_playlist_record is longest_record)


def _identify_mpls_playlist_json(mpls_filepath):
    """Return mkvmerge identify JSON for one MPLS playlist filepath."""

    return vobsub.adapter.mkvmerge.run_identify_json(mpls_filepath)


def get_bluray_playlist_records(disc_root):
    """Return Blu-ray playlist records for disc_root using mkvmerge identify."""

    mpls_filepaths = _discover_playlist_mpls_filepaths(disc_root)
    bluray_playlist_records = []
    title_number = 1

    for mpls_filepath in mpls_filepaths:
        identify_json = _identify_mpls_playlist_json(mpls_filepath)
        bluray_playlist_record = _build_bluray_playlist_record(
            identify_json,
            title_number,
            mpls_filepath)
        bluray_playlist_records.append(bluray_playlist_record)
        title_number = title_number + 1

    if len(bluray_playlist_records) == 0:
        raise ValueError(
            "no Blu-ray playlists found for {disc_root}".format(
                disc_root=disc_root))

    _mark_longest_bluray_playlist(bluray_playlist_records)

    return bluray_playlist_records


def try_get_bluray_playlist_records(disc_root):
    """Return Blu-ray playlist records, or an empty list when none are found."""

    try:
        return get_bluray_playlist_records(disc_root)
    except ValueError:
        return []
