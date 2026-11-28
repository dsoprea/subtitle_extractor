"""Constants for official IMDb MPAA certificate lookup."""

IMDB_TITLE_ID_PREFIX = "tt"

# Theatrical MPAA letters only (longer tokens first so PG-13 matches before PG).
# US certificate strings often also list a TV rating; ignore those for this field.
MPAA_RATING_LETTER_CHOICES = (
    "NC-17",
    "PG-13",
    "PG",
    "G",
    "R",
)

MPAA_RATED_PREFIX = "Rated "
