import vobsub.config.subtitle_stream


class SubtitleStreamRecord:
    """One subtitle track discovered on a disc."""

    def __init__(
            self,
            track_index,
            mkvmerge_track_id,
            language,
            codec,
            codec_id,
            codec_kind,
            track_name,
            forced_track,
            default_track,
            dvd_stream_id=None,
            dvd_content_label=None):
        self.track_index = track_index
        self.mkvmerge_track_id = mkvmerge_track_id
        self.language = language
        self.codec = codec
        self.codec_id = codec_id
        self.codec_kind = codec_kind
        self.track_name = track_name
        self.forced_track = forced_track
        self.default_track = default_track
        self.dvd_stream_id = dvd_stream_id
        self.dvd_content_label = dvd_content_label


def _read_track_language(properties):
    """Return language from mkvmerge track properties."""

    try:
        language = properties["language"]
    except KeyError:
        return vobsub.config.subtitle_stream.LANGUAGE_UNDETERMINED

    if language is None or language == "":
        return vobsub.config.subtitle_stream.LANGUAGE_UNDETERMINED

    return language


def _read_track_name(properties):
    """Return track_name from mkvmerge track properties when present."""

    try:
        track_name = properties["track_name"]
    except KeyError:
        return ""

    if track_name is None:
        return ""

    return track_name


def _read_boolean_property(properties, property_name):
    """Return a boolean mkvmerge property when present."""

    try:
        value = properties[property_name]
    except KeyError:
        return False

    return bool(value)


def _read_codec_id(properties, codec):
    """Return Matroska codec_id from mkvmerge properties, inferring from codec when absent."""

    try:
        return properties["codec_id"]
    except KeyError:
        codec_lower = codec.lower()

        if "pgs" in codec_lower or "hdmv" in codec_lower:
            return vobsub.config.subtitle_stream.CODEC_ID_S_HDMV_PGS

        if "vobsub" in codec_lower:
            return vobsub.config.subtitle_stream.CODEC_ID_S_VOBSUB

        if "ass" in codec_lower or "ssa" in codec_lower:
            return vobsub.config.subtitle_stream.CODEC_ID_S_TEXT_ASS

        if "utf" in codec_lower or "srt" in codec_lower or "subrip" in codec_lower:
            return vobsub.config.subtitle_stream.CODEC_ID_S_TEXT_UTF8

        return ""


def _classify_codec_kind(codec_id, codec):
    """Map mkvmerge codec_id and codec strings to an internal codec kind."""

    if codec_id == vobsub.config.subtitle_stream.CODEC_ID_S_TEXT_UTF8:
        return vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8

    if codec_id == vobsub.config.subtitle_stream.CODEC_ID_S_TEXT_ASS:
        return vobsub.config.subtitle_stream.CODEC_KIND_TEXT_ASS

    if codec_id == vobsub.config.subtitle_stream.CODEC_ID_S_VOBSUB:
        return vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB

    if codec_id == vobsub.config.subtitle_stream.CODEC_ID_S_HDMV_PGS:
        return vobsub.config.subtitle_stream.CODEC_KIND_PGS

    codec_lower = codec.lower()

    if "vobsub" in codec_lower:
        return vobsub.config.subtitle_stream.CODEC_KIND_VOBSUB

    if "pgs" in codec_lower:
        return vobsub.config.subtitle_stream.CODEC_KIND_PGS

    if "ass" in codec_lower or "ssa" in codec_lower:
        return vobsub.config.subtitle_stream.CODEC_KIND_TEXT_ASS

    if "utf" in codec_lower or "srt" in codec_lower or "subrip" in codec_lower:
        return vobsub.config.subtitle_stream.CODEC_KIND_TEXT_UTF8

    return vobsub.config.subtitle_stream.CODEC_KIND_UNKNOWN


def _build_subtitle_stream_record(track, track_index):
    """Build SubtitleStreamRecord from one mkvmerge identify track object."""

    properties = track["properties"]
    codec = track["codec"]
    codec_id = _read_codec_id(properties, codec)
    codec_kind = _classify_codec_kind(codec_id, codec)

    return SubtitleStreamRecord(
        track_index=track_index,
        mkvmerge_track_id=track["id"],
        language=_read_track_language(properties),
        codec=codec,
        codec_id=codec_id,
        codec_kind=codec_kind,
        track_name=_read_track_name(properties),
        forced_track=_read_boolean_property(properties, "forced_track"),
        default_track=_read_boolean_property(properties, "default_track"))


def build_subtitle_stream_records(identify_json):
    """Parse mkvmerge identify JSON into subtitle stream records."""

    subtitle_stream_records = []
    track_index = 0

    for track in identify_json["tracks"]:
        if track["type"] != "subtitles":
            continue

        subtitle_stream_record = _build_subtitle_stream_record(track, track_index)
        subtitle_stream_records.append(subtitle_stream_record)
        track_index = track_index + 1

    return subtitle_stream_records


def get_subtitle_stream_record_by_track_index(
        subtitle_stream_records,
        track_index):
    """Return the record at track_index or raise IndexError."""

    for subtitle_stream_record in subtitle_stream_records:
        if subtitle_stream_record.track_index == track_index:
            return subtitle_stream_record

    raise IndexError(
        "subtitle track index out of range: {track_index}".format(
            track_index=track_index))
