import re

import vobsub.config.subtitle_tags

_SPEAKER_PREFIX_PATTERN = re.compile(
    r"^[A-Z0-9][A-Z0-9 '.\-]*:\s*")
_SOUND_DESCRIPTION_PATTERN = re.compile(
    r"\([^)]*\)|\[[^\]]*\]")
_PROPER_NOUN_TOKEN_PATTERN = re.compile(
    r"\b[A-Z][a-z]{2,}\b")
_SPEAKER_LABEL_PATTERN = re.compile(
    r"^([A-Z0-9][A-Z0-9 '.\-]+):")
_CONTRACTION_FRAGMENT_TAG_PATTERN = re.compile(
    r"^[a-z]{2,5}(?:n|t|re|ve|ll|d)$")


def normalize_cue_text_for_tagging(cue_text):
    """Return cue dialogue with speaker labels and sound descriptions removed."""

    stripped_text = cue_text.strip()
    stripped_text = _SPEAKER_PREFIX_PATTERN.sub("", stripped_text)
    stripped_text = _SOUND_DESCRIPTION_PATTERN.sub(" ", stripped_text)
    stripped_text = re.sub(r"\s+", " ", stripped_text)

    return stripped_text.strip()


def build_document_text_from_cue_records(cue_records):
    """Return contiguous dialogue text from all cue records."""

    cue_text_lines = []

    for cue_record in cue_records:
        cue_text_lines.append(cue_record["text"])

    return "\n".join(cue_text_lines)


def build_tagging_cue_texts_from_cue_records(cue_records):
    """Return normalized per-cue strings used for tag candidate selection."""

    tagging_cue_texts = []

    for cue_record in cue_records:
        normalized_cue_text = normalize_cue_text_for_tagging(cue_record["text"])

        if normalized_cue_text != "":
            tagging_cue_texts.append(normalized_cue_text)

    return tagging_cue_texts


def build_document_chunks_from_cue_records(cue_records, cues_per_chunk):
    """Return normalized dialogue chunks sized for KeyBERT embedding limits."""

    document_chunks = []
    cue_text_lines = []

    for cue_record in cue_records:
        normalized_cue_text = normalize_cue_text_for_tagging(cue_record["text"])

        if normalized_cue_text == "":
            continue

        cue_text_lines.append(normalized_cue_text)

        if len(cue_text_lines) >= cues_per_chunk:
            document_chunks.append("\n".join(cue_text_lines))
            cue_text_lines = []

    if len(cue_text_lines) > 0:
        document_chunks.append("\n".join(cue_text_lines))

    return document_chunks


def collect_proper_noun_tokens_from_cue_records(cue_records):
    """Return lowercase tokens that look like names from raw cue text."""

    proper_noun_tokens = set()

    for cue_record in cue_records:
        raw_cue_text = cue_record["text"]
        speaker_label_match = _SPEAKER_LABEL_PATTERN.match(raw_cue_text)

        if speaker_label_match is not None:
            speaker_label_text = speaker_label_match.group(1)

            for speaker_token in re.split(r"[\s.]+", speaker_label_text):
                if speaker_token != "":
                    proper_noun_tokens.add(speaker_token.lower())

        for proper_noun_match in _PROPER_NOUN_TOKEN_PATTERN.finditer(raw_cue_text):
            proper_noun_tokens.add(proper_noun_match.group().lower())

    return proper_noun_tokens


def build_candidate_terms_from_tagging_cue_texts(tagging_cue_texts):
    """Return recurring unigram candidates using per-cue document frequency."""

    if len(tagging_cue_texts) == 0:
        return []

    try:
        import sklearn.feature_extraction.text
    except ImportError as error:
        raise ImportError(
            "scikit-learn is required for tags; install with pip install -e \".[tags]\"") from error

    cue_count = len(tagging_cue_texts)
    min_document_frequency = vobsub.config.subtitle_tags.MIN_CUE_DOCUMENT_FREQUENCY
    max_document_frequency = vobsub.config.subtitle_tags.MAX_CUE_DOCUMENT_FREQUENCY

    if cue_count < min_document_frequency:
        min_document_frequency = 1

    if cue_count < 10:
        min_document_frequency = min(min_document_frequency, 2)

    max_document_count = int(max_document_frequency * cue_count)

    if max_document_count < min_document_frequency:
        max_document_frequency = 1.0

    count_vectorizer = sklearn.feature_extraction.text.CountVectorizer(
        ngram_range=(1, 1),
        stop_words="english",
        min_df=min_document_frequency,
        max_df=max_document_frequency,
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")
    count_vectorizer.fit(tagging_cue_texts)
    candidate_terms = list(count_vectorizer.get_feature_names_out())

    return candidate_terms


def _rank_candidate_terms_by_cue_frequency(candidate_terms, tagging_cue_texts):
    """Return the most frequent candidate terms across cues for KeyBERT."""

    cue_frequency_by_term = {}

    for candidate_term in candidate_terms:
        term_pattern = re.compile(
            r"\b{term}\b".format(term=re.escape(candidate_term)),
            flags=re.IGNORECASE)
        cue_frequency = 0

        for tagging_cue_text in tagging_cue_texts:
            if term_pattern.search(tagging_cue_text) is not None:
                cue_frequency = cue_frequency + 1

        cue_frequency_by_term[candidate_term] = cue_frequency

    ranked_candidate_terms = sorted(
        candidate_terms,
        key=lambda candidate_term: cue_frequency_by_term[candidate_term],
        reverse=True)

    return ranked_candidate_terms[
        :vobsub.config.subtitle_tags.MAX_KEYBERT_CANDIDATE_TERMS]


def _is_general_theme_tag(tag_text, proper_noun_tokens):
    """Return True when tag_text looks like a general theme rather than a name."""

    normalized_tag_text = tag_text.strip().lower()

    if normalized_tag_text == "":
        return False

    if " " in normalized_tag_text:
        return False

    if len(normalized_tag_text) < 3:
        return False

    if not normalized_tag_text.isalpha():
        return False

    if normalized_tag_text in proper_noun_tokens:
        return False

    if normalized_tag_text in vobsub.config.subtitle_tags.THEME_TAG_STOP_WORDS:
        return False

    if normalized_tag_text in vobsub.config.subtitle_tags.PROFANITY_THEME_TAG_STOP_WORDS:
        return False

    if _CONTRACTION_FRAGMENT_TAG_PATTERN.match(normalized_tag_text) is not None:
        return False

    return True


def merge_keyphrase_score_pairs_by_chunk_frequency(
        tag_score_pairs_by_chunk,
        top_n,
        min_chunk_occurrences):
    """Merge chunk keyphrase lists, preferring terms that recur across chunks."""

    chunk_occurrence_count_by_tag = {}
    score_sum_by_tag = {}

    for chunk_tag_score_pairs in tag_score_pairs_by_chunk:
        seen_tags_in_chunk = set()

        for tag_text, tag_score in chunk_tag_score_pairs:
            normalized_tag_text = tag_text.strip().lower()

            if normalized_tag_text in seen_tags_in_chunk:
                continue

            seen_tags_in_chunk.add(normalized_tag_text)

            if normalized_tag_text not in chunk_occurrence_count_by_tag:
                chunk_occurrence_count_by_tag[normalized_tag_text] = 0
                score_sum_by_tag[normalized_tag_text] = 0.0

            chunk_occurrence_count_by_tag[normalized_tag_text] = \
                chunk_occurrence_count_by_tag[normalized_tag_text] + 1
            score_sum_by_tag[normalized_tag_text] = \
                score_sum_by_tag[normalized_tag_text] + float(tag_score)

    ranked_tag_score_pairs = []

    for normalized_tag_text in chunk_occurrence_count_by_tag.keys():
        chunk_occurrence_count = chunk_occurrence_count_by_tag[normalized_tag_text]

        if chunk_occurrence_count < min_chunk_occurrences:
            continue

        average_score = \
            score_sum_by_tag[normalized_tag_text] / float(chunk_occurrence_count)
        ranked_score = average_score * float(chunk_occurrence_count)
        ranked_tag_score_pairs.append(
            (normalized_tag_text, ranked_score))

    ranked_tag_score_pairs.sort(
        key=lambda tag_score_pair: tag_score_pair[1],
        reverse=True)

    return ranked_tag_score_pairs[:top_n]


def load_keybert_model():
    """Return a KeyBERT model, raising a clear error when tags extras are missing."""

    try:
        import keybert
    except ImportError as error:
        raise ImportError(
            "keybert is required for tags; install with pip install -e \".[tags]\"") from error

    return keybert.KeyBERT()


def extract_theme_tags_from_cue_records(
        cue_records,
        top_n,
        cues_per_chunk=vobsub.config.subtitle_tags.DEFAULT_CUES_PER_CHUNK):
    """Extract open theme tags from subtitle cue records using KeyBERT."""

    tagging_cue_texts = build_tagging_cue_texts_from_cue_records(cue_records)
    document_chunks = build_document_chunks_from_cue_records(
        cue_records,
        cues_per_chunk)

    if len(document_chunks) == 0:
        return []

    proper_noun_tokens = collect_proper_noun_tokens_from_cue_records(cue_records)
    candidate_terms = build_candidate_terms_from_tagging_cue_texts(
        tagging_cue_texts)
    filtered_candidate_terms = []

    for candidate_term in candidate_terms:
        if _is_general_theme_tag(candidate_term, proper_noun_tokens):
            filtered_candidate_terms.append(candidate_term)

    if len(filtered_candidate_terms) == 0:
        return []

    ranked_candidate_terms = _rank_candidate_terms_by_cue_frequency(
        filtered_candidate_terms,
        tagging_cue_texts)

    keyword_model = load_keybert_model()
    tag_score_pairs_by_chunk = []
    internal_top_n = top_n * vobsub.config.subtitle_tags.INTERNAL_CANDIDATE_MULTIPLIER

    for document_chunk in document_chunks:
        chunk_tag_score_pairs = keyword_model.extract_keywords(
            document_chunk,
            candidates=ranked_candidate_terms,
            keyphrase_ngram_range=(1, 1),
            stop_words="english",
            use_mmr=True,
            diversity=vobsub.config.subtitle_tags.KEYBERT_DIVERSITY,
            top_n=internal_top_n)
        tag_score_pairs_by_chunk.append(chunk_tag_score_pairs)

    min_chunk_occurrences = vobsub.config.subtitle_tags.MIN_CHUNK_TAG_OCCURRENCES

    if len(document_chunks) < min_chunk_occurrences:
        min_chunk_occurrences = 1

    merged_tag_score_pairs = merge_keyphrase_score_pairs_by_chunk_frequency(
        tag_score_pairs_by_chunk,
        top_n * vobsub.config.subtitle_tags.INTERNAL_CANDIDATE_MULTIPLIER,
        min_chunk_occurrences)

    general_tag_score_pairs = []

    for tag_text, tag_score in merged_tag_score_pairs:
        if _is_general_theme_tag(tag_text, proper_noun_tokens):
            general_tag_score_pairs.append((tag_text, tag_score))

    return general_tag_score_pairs[:top_n]
