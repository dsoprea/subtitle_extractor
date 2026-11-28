#!/usr/bin/env bash

# Run vob_subtitle_extractor in Docker with host paths bind-mounted at the same
# absolute paths inside the container. Builds the image on demand when missing.
# Usage:
#   run.sh titles DISC_ROOT
#   run.sh list_titles DISC_ROOT
#   run.sh list_chapters DISC_ROOT TITLE_NUMBER
#   run.sh list_subtitles DISC_ROOT TITLE_NUMBER
#   run.sh extract DISC_ROOT TITLE_NUMBER TRACK_INDEX OUTPUT_SRT_FILEPATH [extract flags...]
#   run.sh tags SRT_FILEPATH [tags flags...]
#   run.sh themes SRT_FILEPATH [themes flags...]
#   run.sh keywords_llm SRT_FILEPATH [flags...]
#   run.sh profanity SRT_FILEPATH [profanity flags...]

set -euo pipefail

SCRIPT_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIRECTORY/.." && pwd)"
BUILD_SCRIPT_FILEPATH="${SCRIPT_DIRECTORY}/build.sh"
IMAGE_TAG="vob_subtitle_extractor:latest"
EXTRACT_CONTAINER_OUTPUT_PATH="/tmp/output"

usage_help() {
  cat <<'USAGE'
Usage:
  run.sh titles DISC_ROOT
  run.sh list_titles DISC_ROOT
  run.sh list_chapters DISC_ROOT TITLE_NUMBER
  run.sh list_subtitles DISC_ROOT TITLE_NUMBER
  run.sh extract DISC_ROOT TITLE_NUMBER TRACK_INDEX OUTPUT_SRT_FILEPATH [flags...]
  run.sh tags SRT_FILEPATH [flags...]
  run.sh themes SRT_FILEPATH [flags...]
  run.sh keywords_llm SRT_FILEPATH [flags...]
  run.sh profanity SRT_FILEPATH [flags...]

Bind-mount disc_root (read-only) using the same absolute host path inside the
container. Extract writes SubRip to stdout inside the container; run.sh redirects
that stream to OUTPUT_SRT_FILEPATH. Extract always receives
--output-path /tmp/output inside the container. When run.sh gets --output-path
HOST_DIR, it creates HOST_DIR (and HOST_DIR/per_vob) on the host and bind-mounts
HOST_DIR to /tmp/output. Tags, themes, keywords_llm, and profanity bind-mount the
SRT filepath read-only; with --output-path HOST_DIR, creates HOST_DIR on the host
and bind-mounts it so plain.txt or profanity.jsonl lands on the host.
keywords_llm forwards GEMINI_API_SECRET from the host environment when set.
Builds the Docker image on demand when it is missing or when project source is
newer than the local image.

Force a rebuild anytime: ./script/build.sh

  -h, --help         Show this help
USAGE
}

extract_usage_help() {
  cat <<'USAGE' >&2
Usage:
  run.sh extract DISC_ROOT TITLE_NUMBER TRACK_INDEX OUTPUT_SRT_FILEPATH [flags...]

Arguments:
  DISC_ROOT              DVD/Blu-ray rip directory or disc image (bind-mounted read-only)
  TITLE_NUMBER           Title or playlist index from list_titles
  TRACK_INDEX            Subtitle-only track index from list_subtitles (0-based)
  OUTPUT_SRT_FILEPATH    Host path for the combined SubRip file (parent directory is created)

run.sh runs extract inside Docker, bind-mounts DISC_ROOT at the same absolute path,
and redirects container stdout to OUTPUT_SRT_FILEPATH on the host.

Optional:
  --output-path HOST_DIR   Bind-mount HOST_DIR to /tmp/output in the container; per-VOB
                           SRT files are written under HOST_DIR/per_vob

Other extract flags (--jsonl, --keep-intermediate, --tesseract-lang, etc.) are passed
through to the container. Container extract help: ./script/run.sh extract -h

Example:
  ./script/run.sh extract /media/movie 1 3 ./movie.srt
  ./script/run.sh extract /media/movie 1 3 ./movie.srt --output-path ./movie_out
USAGE
}

die() {
  echo "error: $*" >&2
  exit 1
}

resolve_absolute_path() {
  local INPUT_PATH="$1"

  if [[ ! -e "$INPUT_PATH" ]]; then
    die "path does not exist: ${INPUT_PATH}"
  fi

  readlink -f "$INPUT_PATH"
}

is_image_present_locally() {
  docker image inspect "$IMAGE_TAG" >/dev/null 2>&1
}

get_image_created_epoch() {
  local IMAGE_CREATED_RAW

  IMAGE_CREATED_RAW="$(docker image inspect --format '{{.Created}}' "$IMAGE_TAG")"
  date -d "$IMAGE_CREATED_RAW" +%s.%N
}

get_newest_project_source_epoch() {
  # Hand-edited inputs only (not requirements.docker.txt — build.sh regenerates it every run).
  find \
    "$PROJECT_ROOT/src/vobsub" \
    "$PROJECT_ROOT/asset" \
    "$PROJECT_ROOT/pyproject.toml" \
    "$PROJECT_ROOT/Dockerfile" \
    "$PROJECT_ROOT/script/build.sh" \
    -type f \
    ! -path '*/__pycache__/*' \
    ! -name '*.pyc' \
    -printf '%T@\n' \
    | sort -n \
    | tail -1
}

is_image_stale() {
  local IMAGE_CREATED_EPOCH
  local NEWEST_SOURCE_EPOCH

  if ! is_image_present_locally; then
    return 0
  fi

  IMAGE_CREATED_EPOCH="$(get_image_created_epoch)"
  NEWEST_SOURCE_EPOCH="$(get_newest_project_source_epoch)"

  if [[ "$NEWEST_SOURCE_EPOCH" == "" ]]; then
    return 1
  fi

  awk -v source_epoch="$NEWEST_SOURCE_EPOCH" -v image_epoch="$IMAGE_CREATED_EPOCH" \
    'BEGIN { exit !(source_epoch > image_epoch) }'
}

build_image() {
  echo "Building ${IMAGE_TAG}" >&2
  "$BUILD_SCRIPT_FILEPATH" "$IMAGE_TAG"

  if ! is_image_present_locally; then
    die "Docker build did not produce image: ${IMAGE_TAG}"
  fi
}

ensure_image_available() {
  if ! is_image_present_locally; then
    echo "Image not found locally; building ${IMAGE_TAG}" >&2
    build_image
    return 0
  fi

  if is_image_stale; then
    echo "Project source is newer than ${IMAGE_TAG}; rebuilding" >&2
    build_image
  fi
}

resolve_output_srt_filepath() {
  local OUTPUT_SRT_FILEPATH="$1"
  local OUTPUT_DIRECTORY_PATH

  OUTPUT_DIRECTORY_PATH="$(dirname "$OUTPUT_SRT_FILEPATH")"
  mkdir -p "$OUTPUT_DIRECTORY_PATH"

  if [[ ! -d "$OUTPUT_DIRECTORY_PATH" ]]; then
    die "output directory does not exist: ${OUTPUT_DIRECTORY_PATH}"
  fi

  echo "$(readlink -f "$OUTPUT_DIRECTORY_PATH")/$(basename "$OUTPUT_SRT_FILEPATH")"
}

ensure_output_directory_path() {
  local OUTPUT_DIRECTORY_PATH="$1"

  mkdir -p "$OUTPUT_DIRECTORY_PATH"
  mkdir -p "${OUTPUT_DIRECTORY_PATH}/per_vob"

  if [[ ! -d "$OUTPUT_DIRECTORY_PATH" ]]; then
    die "output directory does not exist: ${OUTPUT_DIRECTORY_PATH}"
  fi

  readlink -f "$OUTPUT_DIRECTORY_PATH"
}

run_docker() {
  docker run --rm --pull never "$@"
}

show_container_subcommand_help() {
  local SUBCOMMAND_NAME="$1"

  run_docker \
    "$IMAGE_TAG" \
    "$SUBCOMMAND_NAME" \
    -h
}

is_help_argument() {
  [[ "$1" == "-h" || "$1" == "--help" ]]
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h | --help)
      usage_help
      exit 0
      ;;
    titles | list_titles | list_chapters | list_subtitles | extract | tags | themes | keywords_llm | profanity)
      break
      ;;
    *)
      die "unknown option or missing subcommand: $1 (use -h for help)"
      ;;
  esac
done

SUBCOMMAND="${1:-}"
if [[ "$SUBCOMMAND" == "" ]]; then
  usage_help >&2
  exit 1
fi
shift

ensure_image_available

case "$SUBCOMMAND" in
  titles)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help titles
      exit 0
    fi

    if [[ $# -lt 1 ]]; then
      die "usage: run.sh titles DISC_ROOT"
    fi

    DISC_ROOT="$(resolve_absolute_path "$1")"
    shift

    run_docker \
      -v "${DISC_ROOT}:${DISC_ROOT}:ro" \
      "$IMAGE_TAG" \
      titles "$DISC_ROOT" \
      "$@"
    ;;

  list_titles)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help list_titles
      exit 0
    fi

    if [[ $# -lt 1 ]]; then
      die "usage: run.sh list_titles DISC_ROOT"
    fi

    DISC_ROOT="$(resolve_absolute_path "$1")"
    shift

    run_docker \
      -v "${DISC_ROOT}:${DISC_ROOT}:ro" \
      "$IMAGE_TAG" \
      list_titles "$DISC_ROOT" \
      "$@"
    ;;

  list_chapters)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help list_chapters
      exit 0
    fi

    if [[ $# -lt 2 ]]; then
      die "usage: run.sh list_chapters DISC_ROOT TITLE_NUMBER"
    fi

    DISC_ROOT="$(resolve_absolute_path "$1")"
    TITLE_NUMBER="$2"
    shift 2

    run_docker \
      -v "${DISC_ROOT}:${DISC_ROOT}:ro" \
      "$IMAGE_TAG" \
      list_chapters "$DISC_ROOT" "$TITLE_NUMBER" \
      "$@"
    ;;

  list_subtitles)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help list_subtitles
      exit 0
    fi

    if [[ $# -lt 2 ]]; then
      die "usage: run.sh list_subtitles DISC_ROOT TITLE_NUMBER"
    fi

    DISC_ROOT="$(resolve_absolute_path "$1")"
    TITLE_NUMBER="$2"
    shift 2

    run_docker \
      -v "${DISC_ROOT}:${DISC_ROOT}:ro" \
      "$IMAGE_TAG" \
      list_subtitles "$DISC_ROOT" "$TITLE_NUMBER" \
      "$@"
    ;;

  extract)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help extract
      exit 0
    fi

    if [[ $# -lt 4 ]]; then
      extract_usage_help
      exit 1
    fi

    DISC_ROOT="$(resolve_absolute_path "$1")"
    TITLE_NUMBER="$2"
    TRACK_INDEX="$3"
    OUTPUT_SRT_FILEPATH="$(resolve_output_srt_filepath "$4")"
    shift 4

    EXTRACT_HOST_OUTPUT_DIRECTORY_PATH=""
    EXTRACT_DOCKER_VOLUME_ARGUMENTS=(-v "${DISC_ROOT}:${DISC_ROOT}:ro")
    EXTRACT_CONTAINER_FLAGS=()

    while [[ $# -gt 0 ]]; do
      case "$1" in
        --output-path)
          if [[ $# -lt 2 ]]; then
            die "--output-path requires a value"
          fi
          EXTRACT_HOST_OUTPUT_DIRECTORY_PATH="$(ensure_output_directory_path "$2")"
          shift 2
          ;;
        *)
          EXTRACT_CONTAINER_FLAGS+=("$1")
          shift
          ;;
      esac
    done

    EXTRACT_CONTAINER_FLAGS+=(
      "--output-path"
      "$EXTRACT_CONTAINER_OUTPUT_PATH"
    )

    if [[ "$EXTRACT_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      EXTRACT_DOCKER_VOLUME_ARGUMENTS+=(
        -v "${EXTRACT_HOST_OUTPUT_DIRECTORY_PATH}:${EXTRACT_CONTAINER_OUTPUT_PATH}"
      )
    fi

    run_docker \
      "${EXTRACT_DOCKER_VOLUME_ARGUMENTS[@]}" \
      "$IMAGE_TAG" \
      extract "$DISC_ROOT" "$TITLE_NUMBER" "$TRACK_INDEX" \
      "${EXTRACT_CONTAINER_FLAGS[@]}" \
      > "$OUTPUT_SRT_FILEPATH"

    echo "wrote ${OUTPUT_SRT_FILEPATH}" >&2
    if [[ "$EXTRACT_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      echo "wrote per-VOB SRT files under ${EXTRACT_HOST_OUTPUT_DIRECTORY_PATH}/per_vob" >&2
    fi
    ;;

  tags)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help tags
      exit 0
    fi

    if [[ $# -lt 1 ]]; then
      die "usage: run.sh tags SRT_FILEPATH [flags...]"
    fi

    SRT_FILEPATH="$(resolve_absolute_path "$1")"
    shift

    TAGS_HOST_OUTPUT_DIRECTORY_PATH=""
    TAGS_DOCKER_VOLUME_ARGUMENTS=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")
    TAGS_CONTAINER_FLAGS=()

    while [[ $# -gt 0 ]]; do
      case "$1" in
        --output-path)
          if [[ $# -lt 2 ]]; then
            die "--output-path requires a value"
          fi
          mkdir -p "$2"
          TAGS_HOST_OUTPUT_DIRECTORY_PATH="$(resolve_absolute_path "$2")"
          shift 2
          ;;
        *)
          TAGS_CONTAINER_FLAGS+=("$1")
          shift
          ;;
      esac
    done

    if [[ "$TAGS_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      TAGS_DOCKER_VOLUME_ARGUMENTS+=(
        -v "${TAGS_HOST_OUTPUT_DIRECTORY_PATH}:${TAGS_HOST_OUTPUT_DIRECTORY_PATH}"
      )
      TAGS_CONTAINER_FLAGS+=(
        "--output-path"
        "$TAGS_HOST_OUTPUT_DIRECTORY_PATH"
      )
    fi

    run_docker \
      "${TAGS_DOCKER_VOLUME_ARGUMENTS[@]}" \
      "$IMAGE_TAG" \
      tags "$SRT_FILEPATH" \
      "${TAGS_CONTAINER_FLAGS[@]}"

    if [[ "$TAGS_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      echo "wrote ${TAGS_HOST_OUTPUT_DIRECTORY_PATH}/plain.txt" >&2
    fi
    ;;

  themes)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help themes
      exit 0
    fi

    if [[ $# -lt 1 ]]; then
      die "usage: run.sh themes SRT_FILEPATH [flags...]"
    fi

    SRT_FILEPATH="$(resolve_absolute_path "$1")"
    shift

    THEMES_HOST_OUTPUT_DIRECTORY_PATH=""
    THEMES_DOCKER_VOLUME_ARGUMENTS=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")
    THEMES_CONTAINER_FLAGS=()

    while [[ $# -gt 0 ]]; do
      case "$1" in
        --output-path)
          if [[ $# -lt 2 ]]; then
            die "--output-path requires a value"
          fi
          mkdir -p "$2"
          THEMES_HOST_OUTPUT_DIRECTORY_PATH="$(resolve_absolute_path "$2")"
          shift 2
          ;;
        *)
          THEMES_CONTAINER_FLAGS+=("$1")
          shift
          ;;
      esac
    done

    if [[ "$THEMES_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      THEMES_DOCKER_VOLUME_ARGUMENTS+=(
        -v "${THEMES_HOST_OUTPUT_DIRECTORY_PATH}:${THEMES_HOST_OUTPUT_DIRECTORY_PATH}"
      )
      THEMES_CONTAINER_FLAGS+=(
        "--output-path"
        "$THEMES_HOST_OUTPUT_DIRECTORY_PATH"
      )
    fi

    run_docker \
      "${THEMES_DOCKER_VOLUME_ARGUMENTS[@]}" \
      "$IMAGE_TAG" \
      themes "$SRT_FILEPATH" \
      "${THEMES_CONTAINER_FLAGS[@]}"

    if [[ "$THEMES_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      echo "wrote ${THEMES_HOST_OUTPUT_DIRECTORY_PATH}/plain.txt" >&2
    fi
    ;;

  profanity)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help profanity
      exit 0
    fi

    if [[ $# -lt 1 ]]; then
      die "usage: run.sh profanity SRT_FILEPATH [flags...]"
    fi

    SRT_FILEPATH="$(resolve_absolute_path "$1")"
    shift

    PROFANITY_HOST_OUTPUT_DIRECTORY_PATH=""
    PROFANITY_DOCKER_VOLUME_ARGUMENTS=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")
    PROFANITY_CONTAINER_FLAGS=()

    while [[ $# -gt 0 ]]; do
      case "$1" in
        --output-path)
          if [[ $# -lt 2 ]]; then
            die "--output-path requires a value"
          fi
          mkdir -p "$2"
          PROFANITY_HOST_OUTPUT_DIRECTORY_PATH="$(resolve_absolute_path "$2")"
          shift 2
          ;;
        *)
          PROFANITY_CONTAINER_FLAGS+=("$1")
          shift
          ;;
      esac
    done

    if [[ "$PROFANITY_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      PROFANITY_DOCKER_VOLUME_ARGUMENTS+=(
        -v "${PROFANITY_HOST_OUTPUT_DIRECTORY_PATH}:${PROFANITY_HOST_OUTPUT_DIRECTORY_PATH}"
      )
      PROFANITY_CONTAINER_FLAGS+=(
        "--output-path"
        "$PROFANITY_HOST_OUTPUT_DIRECTORY_PATH"
      )
    fi

    run_docker \
      "${PROFANITY_DOCKER_VOLUME_ARGUMENTS[@]}" \
      "$IMAGE_TAG" \
      profanity "$SRT_FILEPATH" \
      "${PROFANITY_CONTAINER_FLAGS[@]}"

    if [[ "$PROFANITY_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      echo "wrote ${PROFANITY_HOST_OUTPUT_DIRECTORY_PATH}/profanity.jsonl" >&2
    fi
    ;;

  keywords_llm)
    if [[ $# -ge 1 ]] && is_help_argument "$1"; then
      show_container_subcommand_help keywords_llm
      exit 0
    fi

    if [[ $# -lt 1 ]]; then
      die "usage: run.sh keywords_llm SRT_FILEPATH [flags...]"
    fi

    SRT_FILEPATH="$(resolve_absolute_path "$1")"
    shift

    KEYWORDS_LLM_DOCKER_ARGUMENTS=(-v "${SRT_FILEPATH}:${SRT_FILEPATH}:ro")
    KEYWORDS_LLM_CONTAINER_FLAGS=("$@")

    if [[ -n "${GEMINI_API_SECRET:-}" ]]; then
      KEYWORDS_LLM_DOCKER_ARGUMENTS+=(-e "GEMINI_API_SECRET=${GEMINI_API_SECRET}")
    fi

    run_docker \
      "${KEYWORDS_LLM_DOCKER_ARGUMENTS[@]}" \
      "$IMAGE_TAG" \
      keywords_llm "$SRT_FILEPATH" \
      "${KEYWORDS_LLM_CONTAINER_FLAGS[@]}"
    ;;

  *)
    die "unknown subcommand: ${SUBCOMMAND} (expected titles, list_titles, list_chapters, list_subtitles, extract, tags, themes, keywords_llm, or profanity)"
    ;;
esac
