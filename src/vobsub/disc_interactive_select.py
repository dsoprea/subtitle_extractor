import sys

import vobsub.config.entrypoint.extract
import vobsub.disc_title_list
import vobsub.dvd_title_list_output
import vobsub.extract_subtitle
import vobsub.subtitle_list_output


def is_interactive_number_sentinel(argument_text):
    """Return whether argument_text is the NULL interactive-selection sentinel."""

    return (
        argument_text == vobsub.config.entrypoint.extract.INTERACTIVE_NUMBER_SENTINEL)


def read_integer_choice_from_stdin(valid_integer_choices, entity_label):
    """Read one integer choice from stdin after prompting on stderr."""

    valid_choice_set = set(valid_integer_choices)

    while True:
        sys.stderr.write(
            "Type a {entity_label} from the table: ".format(
                entity_label=entity_label))
        sys.stderr.flush()

        input_line = sys.stdin.readline()

        if input_line == "":
            raise ValueError(
                "stdin closed before selecting a {entity_label}".format(
                    entity_label=entity_label))

        stripped_input = input_line.strip()

        try:
            selected_integer = int(stripped_input)
        except ValueError:
            sys.stderr.write(
                "Unrecognized input; type an integer {entity_label} from the "
                "table.\n".format(
                    entity_label=entity_label))
            continue

        if selected_integer not in valid_choice_set:
            sys.stderr.write(
                "{selected_integer} is not a valid {entity_label}; choose from "
                "the table.\n".format(
                    selected_integer=selected_integer,
                    entity_label=entity_label))
            continue

        return selected_integer


def prompt_for_dvd_title_number(disc_root):
    """Print DVD titles on stderr and read a title_number from stdin."""

    sys.stderr.write("Loading titles...\n")
    sys.stderr.flush()

    disc_title_records = vobsub.disc_title_list.load_disc_title_records(
        disc_root)

    if len(disc_title_records) == 0:
        raise ValueError("no titles found on disc: {disc_root}".format(
            disc_root=disc_root))

    vobsub.dvd_title_list_output.write_dvd_list_titles_table_to_stderr(
        disc_title_records)
    sys.stderr.flush()

    title_numbers = [
        disc_title_record.title_number
        for disc_title_record in disc_title_records]

    return read_integer_choice_from_stdin(title_numbers, "title_number")


def prompt_for_subtitle_track_number(disc_root, title_number):
    """Print subtitle tracks on stderr and read a track_number from stdin."""

    sys.stderr.write("Loading subtitle tracks...\n")
    sys.stderr.flush()

    subtitle_stream_records, _disc_input = (
        vobsub.extract_subtitle.load_subtitle_stream_records(
            disc_root,
            title_number))

    if len(subtitle_stream_records) == 0:
        raise ValueError(
            "no subtitle tracks found for title {title_number}".format(
                title_number=title_number))

    vobsub.subtitle_list_output.write_subtitle_stream_table_to_stderr(
        subtitle_stream_records)
    sys.stderr.flush()

    track_numbers = [
        subtitle_stream_record.track_index
        for subtitle_stream_record in subtitle_stream_records]

    return read_integer_choice_from_stdin(track_numbers, "track_number")