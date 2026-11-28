"""Constants for LLM-backed subtitle keyword extraction."""

GEMINI_API_SECRET_ENV_NAME = "GEMINI_API_SECRET"
GEMINI_MODEL_NAME = "gemini-3.8-flash"
LLM_PROVIDER_GEMINI = "gemini"

RESPONSE_KEY_TAGS = "tags"
RESPONSE_KEY_THEMES = "themes"
RESPONSE_KEY_CONTENT_NEGATIVE = "content_negative"
RESPONSE_KEY_CONTENT_POSITIVE = "content_positive"
RESPONSE_KEY_MPAA_RATING = "mpaa_rating"
RESPONSE_KEY_MPAA_EXPLANATION = "mpaa_explanation"

REQUIRED_RESPONSE_KEYS = (
    RESPONSE_KEY_TAGS,
    RESPONSE_KEY_THEMES,
    RESPONSE_KEY_CONTENT_NEGATIVE,
    RESPONSE_KEY_CONTENT_POSITIVE,
    RESPONSE_KEY_MPAA_RATING,
    RESPONSE_KEY_MPAA_EXPLANATION,
)

KEYWORDS_LLM_PROMPT = \
    "You are analyzing a movie from its contiguous subtitle dialogue text " \
    "attached as a file. Respond with a single JSON object only (no markdown " \
    "fences, no commentary) using exactly these keys:\n" \
    "- \"tags\": a JSON array of very simple, general genre and topic labels " \
    "(for example \"crime\", \"action\", \"family\", \"drama\") that many " \
    "similar movies would also receive; prefer broad overlapping tags over " \
    "specific plot details, character names, or unique story beats\n" \
    "- \"themes\": a JSON array of recurring theme phrase strings\n" \
    "- \"content_negative\": a JSON array of short strings summarizing " \
    "concerning content in the style of Common Sense Media's parental " \
    "content categories (Violence & Scariness; Sex, Romance & Nudity; " \
    "Language; Products & Purchases; Drinking, Drugs & Smoking). Include " \
    "only categories that apply; note intensity when useful (for example " \
    "\"a lot of intense violence\", \"strong language\")\n" \
    "- \"content_positive\": a JSON array of short strings summarizing " \
    "worthwhile content in the style of Common Sense Media's positive " \
    "categories (Positive Messages; Positive Role Models; Diverse " \
    "Representations). Include only categories that apply\n" \
    "- \"mpaa_rating\": a string with the likely MPAA rating letter " \
    "(G, PG, PG-13, R, or NC-17) inferred from the dialogue\n" \
    "- \"mpaa_explanation\": a short prose string explaining why that MPAA " \
    "rating fits, in the style of an MPAA content descriptor\n" \
    "Do not use any profanity in the JSON values. When referring to strong " \
    "language, describe it generally (for example \"strong language\", " \
    "\"frequent swearing\") or use Common Sense Media-style partial " \
    "masking (for example \"f--k\"); never spell out swear words in full.\n"
