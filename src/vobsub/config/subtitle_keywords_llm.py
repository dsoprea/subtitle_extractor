"""Constants for LLM-backed subtitle keyword extraction."""

GEMINI_API_SECRET_ENV_NAME = "GEMINI_API_SECRET"
GEMINI_MODEL_NAME = "gemini-2.0-flash"
LLM_PROVIDER_GEMINI = "gemini"

RESPONSE_KEY_TAGS = "tags"
RESPONSE_KEY_THEMES = "themes"
RESPONSE_KEY_POTENTIAL_DISLIKE_REASONS = "potential_dislike_reasons"
RESPONSE_KEY_CHILDREN_APPROPRIATENESS_REASONS = \
    "children_appropriateness_reasons"

REQUIRED_RESPONSE_KEYS = (
    RESPONSE_KEY_TAGS,
    RESPONSE_KEY_THEMES,
    RESPONSE_KEY_POTENTIAL_DISLIKE_REASONS,
    RESPONSE_KEY_CHILDREN_APPROPRIATENESS_REASONS,
)

KEYWORDS_LLM_PROMPT = \
    "You are analyzing a movie from its contiguous subtitle dialogue text " \
    "attached as a file. Respond with a single JSON object only (no markdown " \
    "fences, no commentary) using exactly these keys:\n" \
    "- \"tags\": a JSON array of short open theme-tag strings for the film\n" \
    "- \"themes\": a JSON array of recurring theme phrase strings\n" \
    "- \"potential_dislike_reasons\": a prose string summarizing why some " \
    "viewers may dislike this movie\n" \
    "- \"children_appropriateness_reasons\": a JSON array of strings covering " \
    "reasons the film may or may not be appropriate for children\n"
