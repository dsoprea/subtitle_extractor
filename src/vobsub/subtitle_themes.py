import re

import vobsub.config.subtitle_tags
import vobsub.config.subtitle_themes
import vobsub.subtitle_tags

_CONTRACTION_FRAGMENT_TAG_PATTERN = re.compile(
    r"^[a-z]{2,5}(?:n|t|re|ve|ll|d)$")
_SPEAKER_LABEL_PATTERN = re.compile(
    r"^([A-Z0-9][A-Z0-9 '.\-]+):")
_DIGIT_TOKEN_PATTERN = re.compile(
    r"\d")
_TOKEN_PATTERN = re.compile(
    r"[a-z]+")


def _collect_speaker_label_tokens_from_cue_records(cue_records):
    """Return lowercase tokens from subtitle speaker labels only."""

    speaker_label_tokens = set()

    for cue_record in cue_records:
        speaker_label_match = _SPEAKER_LABEL_PATTERN.match(cue_record["text"])

        if speaker_label_match is None:
            continue

        speaker_label_text = speaker_label_match.group(1)

        for speaker_token in re.split(r"[\s.]+", speaker_label_text):
            if speaker_token != "":
                speaker_label_tokens.add(speaker_token.lower())

    return speaker_label_tokens


def _compute_cue_frequency_by_phrase(candidate_phrases, tagging_cue_texts):
    """Return how many cues contain each candidate phrase."""

    cue_frequency_by_phrase = {}

    for candidate_phrase in candidate_phrases:
        phrase_pattern = re.compile(
            r"\b{phrase}\b".format(phrase=re.escape(candidate_phrase)),
            flags=re.IGNORECASE)
        cue_frequency = 0

        for tagging_cue_text in tagging_cue_texts:
            if phrase_pattern.search(tagging_cue_text) is not None:
                cue_frequency = cue_frequency + 1

        cue_frequency_by_phrase[candidate_phrase] = cue_frequency

    return cue_frequency_by_phrase


def _phrase_looks_like_title_case_name(phrase_text, cue_records):
    """Return True when phrase_text appears title-cased as a name in raw cues."""

    phrase_tokens = phrase_text.strip().lower().split()

    if len(phrase_tokens) != 2:
        return False

    title_case_phrase_pattern = re.compile(
        r"\b{first_token} {second_token}\b".format(
            first_token=re.escape(phrase_tokens[0].capitalize()),
            second_token=re.escape(phrase_tokens[1].capitalize())))

    for cue_record in cue_records:
        if title_case_phrase_pattern.search(cue_record["text"]) is not None:
            return True

    return False


def _phrase_has_edge_stop_token(phrase_tokens):
    """Return True when the phrase starts or ends with a dialogue function word."""

    if phrase_tokens[0] in vobsub.config.subtitle_themes.THEME_PHRASE_EDGE_TOKENS:
        return True

    if phrase_tokens[-1] in vobsub.config.subtitle_themes.THEME_PHRASE_EDGE_TOKENS:
        return True

    return False


def _is_valid_theme_phrase(
        phrase_text,
        speaker_label_tokens,
        cue_records):
    """Return True when phrase_text looks like a general 2-word theme phrase."""

    normalized_phrase_text = phrase_text.strip().lower()
    phrase_tokens = normalized_phrase_text.split()
    keyphrase_ngram_range = vobsub.config.subtitle_themes.KEYPHRASE_NGRAM_RANGE

    if len(phrase_tokens) < keyphrase_ngram_range[0]:
        return False

    if len(phrase_tokens) > keyphrase_ngram_range[1]:
        return False

    if normalized_phrase_text in vobsub.config.subtitle_themes.THEME_PHRASE_STOP_PHRASES:
        return False

    if phrase_tokens[0] in vobsub.config.subtitle_themes.THEME_PHRASE_FRAGMENT_LEADING_TOKENS:
        return False

    if phrase_tokens[0] == phrase_tokens[1]:
        return False

    if _phrase_has_edge_stop_token(phrase_tokens):
        return False

    if _phrase_looks_like_title_case_name(normalized_phrase_text, cue_records):
        return False

    if _DIGIT_TOKEN_PATTERN.search(normalized_phrase_text) is not None:
        return False

    has_content_length_token = False
    non_stop_word_token_count = 0

    for phrase_token in phrase_tokens:
        if len(phrase_token) < 2:
            return False

        if not phrase_token.isalpha():
            return False

        if phrase_token in speaker_label_tokens:
            return False

        if phrase_token in vobsub.config.subtitle_themes.THEME_PHRASE_WEAK_TOKENS:
            return False

        if phrase_token in vobsub.config.subtitle_tags.PROFANITY_THEME_TAG_STOP_WORDS:
            return False

        if len(phrase_token) <= 4 \
                and _CONTRACTION_FRAGMENT_TAG_PATTERN.match(phrase_token) is not None:
            return False

        if phrase_token not in vobsub.config.subtitle_tags.THEME_TAG_STOP_WORDS:
            non_stop_word_token_count = non_stop_word_token_count + 1

        if len(phrase_token) >= vobsub.config.subtitle_themes.MIN_CONTENT_TOKEN_LENGTH:
            has_content_length_token = True

    if non_stop_word_token_count == 0:
        return False

    if not has_content_length_token:
        return False

    return True


def _phrase_tokens_are_contiguous_subsequence(inner_phrase_tokens, outer_phrase_tokens):
    """Return True when inner_phrase_tokens appear in order inside outer_phrase_tokens."""

    if len(inner_phrase_tokens) >= len(outer_phrase_tokens):
        return False

    outer_index = 0

    for inner_token in inner_phrase_tokens:
        while outer_index < len(outer_phrase_tokens) \
                and outer_phrase_tokens[outer_index] != inner_token:
            outer_index = outer_index + 1

        if outer_index >= len(outer_phrase_tokens):
            return False

        outer_index = outer_index + 1

    return True


def _drop_subsumed_phrases(phrase_score_pairs):
    """Drop shorter phrases that are subsumed by a higher-scoring phrase."""

    sorted_phrase_score_pairs = sorted(
        phrase_score_pairs,
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)
    kept_phrase_score_pairs = []

    for phrase_text, phrase_score in sorted_phrase_score_pairs:
        phrase_tokens = phrase_text.strip().lower().split()
        is_subsumed = False

        for kept_phrase_text, _kept_phrase_score in kept_phrase_score_pairs:
            kept_phrase_tokens = kept_phrase_text.strip().lower().split()

            if _phrase_tokens_are_contiguous_subsequence(
                    phrase_tokens,
                    kept_phrase_tokens):
                is_subsumed = True
                break

        if not is_subsumed:
            kept_phrase_score_pairs.append((phrase_text, phrase_score))

    return kept_phrase_score_pairs


def _build_tag_score_by_text(cue_records):
    """Return tag scores keyed by normalized tag text."""

    tag_score_pairs = vobsub.subtitle_tags.extract_theme_tags_from_cue_records(
        cue_records,
        top_n=vobsub.config.subtitle_themes.TAG_SEED_COUNT)
    tag_score_by_text = {}

    for tag_text, tag_score in tag_score_pairs:
        tag_score_by_text[tag_text.strip().lower()] = float(tag_score)

    return tag_score_by_text


def _build_tag_adjacent_phrase_score_pairs(
        tagging_cue_texts,
        tag_score_by_text,
        speaker_label_tokens,
        cue_records):
    """Return scored 2-word phrases adjacent in cues and touching a tag seed."""

    cue_count_by_phrase = {}
    tag_seed_texts = set(tag_score_by_text.keys())

    for tagging_cue_text in tagging_cue_texts:
        cue_tokens = _TOKEN_PATTERN.findall(tagging_cue_text.lower())
        seen_phrases_in_cue = set()

        for token_index in range(len(cue_tokens) - 1):
            first_token = cue_tokens[token_index]
            second_token = cue_tokens[token_index + 1]
            phrase_text = "{first_token} {second_token}".format(
                first_token=first_token,
                second_token=second_token)

            if first_token not in tag_seed_texts \
                    and second_token not in tag_seed_texts:
                continue

            if not _is_valid_theme_phrase(
                    phrase_text,
                    speaker_label_tokens,
                    cue_records):
                continue

            if phrase_text in seen_phrases_in_cue:
                continue

            seen_phrases_in_cue.add(phrase_text)

            if phrase_text not in cue_count_by_phrase:
                cue_count_by_phrase[phrase_text] = 0

            cue_count_by_phrase[phrase_text] = cue_count_by_phrase[phrase_text] + 1

    phrase_score_pairs = []

    for phrase_text, cue_count in cue_count_by_phrase.items():
        if cue_count < vobsub.config.subtitle_themes.MIN_PHRASE_CUE_FREQUENCY:
            continue

        phrase_tokens = phrase_text.split()
        tag_score_total = 0.0

        for phrase_token in phrase_tokens:
            try:
                tag_score_total = tag_score_total + tag_score_by_text[phrase_token]
            except KeyError:
                pass

        phrase_score = float(cue_count) * (tag_score_total + 0.1)
        phrase_score_pairs.append((phrase_text, phrase_score))

    phrase_score_pairs.sort(
        key=lambda phrase_score_pair: phrase_score_pair[1],
        reverse=True)

    return phrase_score_pairs


def extract_themes_from_cue_records(
        cue_records,
        top_n,
        cues_per_chunk=vobsub.config.subtitle_themes.DEFAULT_CUES_PER_CHUNK):
    """Extract theme phrases from subtitle cue records using tag-adjacent bigrams."""

    tagging_cue_texts = vobsub.subtitle_tags.build_tagging_cue_texts_from_cue_records(
        cue_records)

    if len(tagging_cue_texts) == 0:
        return []

    speaker_label_tokens = _collect_speaker_label_tokens_from_cue_records(
        cue_records)
    tag_score_by_text = _build_tag_score_by_text(cue_records)
    phrase_score_pairs = _build_tag_adjacent_phrase_score_pairs(
        tagging_cue_texts,
        tag_score_by_text,
        speaker_label_tokens,
        cue_records)
    deduped_theme_score_pairs = _drop_subsumed_phrases(phrase_score_pairs)

    return deduped_theme_score_pairs[:top_n]
