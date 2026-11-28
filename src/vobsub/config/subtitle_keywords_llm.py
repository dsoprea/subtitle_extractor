"""Constants for LLM-backed subtitle keyword extraction."""

GEMINI_API_SECRET_ENV_NAME = "GEMINI_API_SECRET"
GEMINI_MODEL_NAME = "gemini-3.8-flash"
LLM_PROVIDER_GEMINI = "gemini"
TAGS_VOCABULARY_RELATIVE_FILEPATH = "asset/tags.txt"
CONTENT_SEVERITY_ORDINAL_WORDS = (
    "low",
    "low-medium",
    "medium",
    "medium-high",
    "high",
)
CONTENT_SEVERITY_MINIMUM = "medium"

RESPONSE_KEY_TAGS = "tags"
RESPONSE_KEY_THEMES = "themes"
RESPONSE_KEY_CONTENT_NEGATIVE = "content_negative"
RESPONSE_KEY_CONTENT_POSITIVE = "content_positive"
RESPONSE_KEY_PROMPT = "prompt"
RESPONSE_KEY_MPAA_RATING = "mpaa_rating"
RESPONSE_KEY_MPAA_EXPLANATION = "mpaa_explanation"

REQUIRED_RESPONSE_KEYS = (
    RESPONSE_KEY_TAGS,
    RESPONSE_KEY_THEMES,
    RESPONSE_KEY_CONTENT_NEGATIVE,
    RESPONSE_KEY_CONTENT_POSITIVE,
)

KEYWORDS_LLM_PROMPT = \
    ("You are analyzing a movie from its contiguous subtitle dialogue text " \
     "attached as a file, plus a tags vocabulary file also attached. Respond " \
     "with a single JSON object only (no markdown fences, no commentary) " \
     "using exactly these keys:\n" \
     "- \"tags\": a JSON array of labels chosen exclusively from the attached " \
     "tags vocabulary file; copy each selected label verbatim; do not invent " \
     "tags that are not in that file; prefer broad overlapping labels that " \
     "many similar movies would also receive over specific plot details, " \
     "character names, or unique story beats\n" \
     "- \"themes\": a JSON array of recurring theme phrase strings\n" \
     "- \"content_negative\": a JSON array of short strings summarizing " \
     "concerning content in the style of Common Sense Media's parental " \
     "content categories (Violence & Scariness; Sex, Romance & Nudity; " \
     "Language; Products & Purchases; Drinking, Drugs & Smoking). Map " \
     "Common Sense Media's 1-5 severity ratings to these ordinal words in " \
     "order: {severity_ordinal_words}; include only categories whose " \
     "severity is at least {severity_minimum}; omit categories below that " \
     "threshold entirely; state the ordinal severity in each string (for " \
     "example \"Violence & Scariness (medium-high): a lot of intense " \
     "violence\", \"Language (medium): strong language\")\n" \
     "- \"content_positive\": a JSON array of short strings summarizing " \
     "worthwhile content in the style of Common Sense Media's positive " \
     "categories (Positive Messages; Positive Role Models; Diverse " \
     "Representations). Map Common Sense Media's 1-5 severity ratings to " \
     "these ordinal words in order: {severity_ordinal_words}; include only " \
     "categories whose severity is at least {severity_minimum}; omit " \
     "categories below that threshold entirely; state the ordinal severity " \
     "in each string\n" \
     "Do not include mpaa_rating or mpaa_explanation; those come from IMDb " \
     "when the operator supplies an IMDb title ID.\n" \
     "Do not use any profanity in the JSON values. When referring to strong " \
     "language, describe it generally (for example \"strong language\", " \
     "\"frequent swearing\") or use Common Sense Media-style partial " \
     "masking (for example \"f--k\"); never spell out swear words in full.\n").format(
        severity_minimum=CONTENT_SEVERITY_MINIMUM,
        severity_ordinal_words=", ".join(CONTENT_SEVERITY_ORDINAL_WORDS))
