import vobsub.bluray_playlist_mkvmerge
import vobsub.config.disc_input
import vobsub.disc_input
import vobsub.dvd_subtitle_lsdvd


def load_disc_title_records(disc_root):
    """Return title or playlist records for a DVD or Blu-ray rip or ISO."""

    disc_kind = vobsub.disc_input.detect_disc_kind(disc_root)

    if disc_kind == vobsub.config.disc_input.DISC_KIND_BLURAY_FOLDER:
        return vobsub.bluray_playlist_mkvmerge.get_bluray_playlist_records(
            disc_root)

    if disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_ISO:
        bluray_playlist_records = (
            vobsub.bluray_playlist_mkvmerge.try_get_bluray_playlist_records(
                disc_root))

        if len(bluray_playlist_records) > 0:
            return bluray_playlist_records

        return vobsub.dvd_subtitle_lsdvd.get_dvd_title_records(disc_root)

    if disc_kind == vobsub.config.disc_input.DISC_KIND_DVD_FOLDER:
        return vobsub.dvd_subtitle_lsdvd.get_dvd_title_records(disc_root)

    raise ValueError(
        "unsupported disc kind for title listing: {disc_kind}".format(
            disc_kind=disc_kind))
