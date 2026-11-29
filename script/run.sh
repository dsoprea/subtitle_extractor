#!/usr/bin/env bash

# Run vob_subtitle_extractor in Docker with host paths bind-mounted at the same
# absolute paths inside the container. Builds the image on demand when missing.
# Usage:
#   run.sh list_titles DISC_ROOT
#   run.sh list_chapters DISC_ROOT TITLE_NUMBER
#   run.sh list_subtitles DISC_ROOT TITLE_NUMBER
#   run.sh extract DISC_ROOT TITLE_NUMBER TRACK_NUMBER OUTPUT_SRT_FILEPATH [extract flags...]

set -euo pipefail

SCRIPT_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIRECTORY/.." && pwd)"
BUILD_SCRIPT_FILEPATH="${SCRIPT_DIRECTORY}/build.sh"
IMAGE_TAG="vob_subtitle_extractor:latest"
EXTRACT_CONTAINER_OUTPUT_PATH="/tmp/output"
EXTRACT_SRT_BIND_MOUNT_DIRECTORY="/vobsub_srt_out"
EXTRACT_USE_INTERACTIVE_DOCKER=false

usage_help() {
  cat <<'USAGE'
Usage:
  run.sh list_titles DISC_ROOT
  run.sh list_chapters DISC_ROOT TITLE_NUMBER
  run.sh list_subtitles DISC_ROOT TITLE_NUMBER
  run.sh extract DISC_ROOT TITLE_NUMBER TRACK_NUMBER OUTPUT_SRT_FILEPATH [flags...]

Bind-mount disc_root (read-only) using the same absolute host path inside the
container. Extract writes SubRip to stdout inside the container; run.sh redirects
that stream to OUTPUT_SRT_FILEPATH. Extract always receives
--output-path /tmp/output inside the container. When run.sh gets --output-path
HOST_DIR, it creates HOST_DIR (and HOST_DIR/per_vob) on the host and bind-mounts
HOST_DIR to /tmp/output.
Builds the Docker image on demand when it is missing or when project source is
newer than the local image.

Force a rebuild anytime: ./script/build.sh

  -h, --help         Show this help
USAGE
}

extract_usage_help() {
  cat <<'USAGE' >&2
Usage:
  run.sh extract DISC_ROOT TITLE_NUMBER TRACK_NUMBER OUTPUT_SRT_FILEPATH [flags...]

Arguments:
  DISC_ROOT              DVD/Blu-ray rip directory or disc image (bind-mounted read-only)
  TITLE_NUMBER           Title or playlist index from list_titles; NULL to choose interactively
  TRACK_NUMBER           Subtitle-only track number from list_subtitles (0-based); NULL to choose interactively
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

extract_requires_interactive_prompt() {
  local TITLE_NUMBER="$1"
  local TRACK_NUMBER="$2"

  [[ "$TITLE_NUMBER" == "NULL" || "$TRACK_NUMBER" == "NULL" ]]
}

build_extract_interactive_docker_flags() {
  local TITLE_NUMBER="$1"
  local TRACK_NUMBER="$2"

  if ! extract_requires_interactive_prompt "$TITLE_NUMBER" "$TRACK_NUMBER"; then
    EXTRACT_USE_INTERACTIVE_DOCKER=false
    return 0
  fi

  if [[ ! -t 0 ]]; then
    die "extract with NULL TITLE_NUMBER or TRACK_NUMBER requires a terminal on stdin; run ./script/run.sh extract from an interactive shell"
  fi

  EXTRACT_USE_INTERACTIVE_DOCKER=true
  echo "interactive extract: menus on stderr; type your choice at each prompt (SubRip written inside the container to the bind-mounted output path, not via shell stdout redirect)" >&2

  DOCKER_INTERACTIVE_FLAGS=(-i -e PYTHONUNBUFFERED=1)
}

quote_for_sh() {
  printf '%q' "$1"
}

build_interactive_extract_shell_command() {
  local DISC_ROOT="$1"
  local TITLE_NUMBER="$2"
  local TRACK_NUMBER="$3"
  local OUTPUT_SRT_BASENAME="$4"
  shift 4
  local -a EXTRACT_CONTAINER_FLAGS=("$@")

  local CONTAINER_SRT_FILEPATH="${EXTRACT_SRT_BIND_MOUNT_DIRECTORY}/${OUTPUT_SRT_BASENAME}"
  local COMMAND_TEXT="vob_subtitle_extractor"

  COMMAND_TEXT+=" $(quote_for_sh extract)"
  COMMAND_TEXT+=" $(quote_for_sh "$DISC_ROOT")"
  COMMAND_TEXT+=" $(quote_for_sh "$TITLE_NUMBER")"
  COMMAND_TEXT+=" $(quote_for_sh "$TRACK_NUMBER")"

  local EXTRACT_CONTAINER_FLAG
  for EXTRACT_CONTAINER_FLAG in "${EXTRACT_CONTAINER_FLAGS[@]}"; do
    COMMAND_TEXT+=" $(quote_for_sh "$EXTRACT_CONTAINER_FLAG")"
  done

  COMMAND_TEXT+=" > $(quote_for_sh "$CONTAINER_SRT_FILEPATH")"
  printf '%s' "$COMMAND_TEXT"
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
    list_titles | list_chapters | list_subtitles | extract)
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
    TRACK_NUMBER="$3"
    OUTPUT_SRT_FILEPATH="$(resolve_output_srt_filepath "$4")"
    shift 4

    DOCKER_INTERACTIVE_FLAGS=()
    build_extract_interactive_docker_flags \
      "$TITLE_NUMBER" \
      "$TRACK_NUMBER"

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

    if [[ "$EXTRACT_USE_INTERACTIVE_DOCKER" == true ]]; then
      OUTPUT_SRT_DIRECTORY_PATH="$(dirname "$OUTPUT_SRT_FILEPATH")"
      OUTPUT_SRT_BASENAME="$(basename "$OUTPUT_SRT_FILEPATH")"

      EXTRACT_DOCKER_VOLUME_ARGUMENTS+=(
        -v "${OUTPUT_SRT_DIRECTORY_PATH}:${EXTRACT_SRT_BIND_MOUNT_DIRECTORY}:rw"
      )

      INTERACTIVE_EXTRACT_SHELL_COMMAND="$(
        build_interactive_extract_shell_command \
          "$DISC_ROOT" \
          "$TITLE_NUMBER" \
          "$TRACK_NUMBER" \
          "$OUTPUT_SRT_BASENAME" \
          "${EXTRACT_CONTAINER_FLAGS[@]}")"

      run_docker \
        "${DOCKER_INTERACTIVE_FLAGS[@]}" \
        "${EXTRACT_DOCKER_VOLUME_ARGUMENTS[@]}" \
        --entrypoint /bin/sh \
        "$IMAGE_TAG" \
        -c "$INTERACTIVE_EXTRACT_SHELL_COMMAND"
    else
      run_docker \
        "${DOCKER_INTERACTIVE_FLAGS[@]}" \
        "${EXTRACT_DOCKER_VOLUME_ARGUMENTS[@]}" \
        "$IMAGE_TAG" \
        extract "$DISC_ROOT" "$TITLE_NUMBER" "$TRACK_NUMBER" \
        "${EXTRACT_CONTAINER_FLAGS[@]}" \
        > "$OUTPUT_SRT_FILEPATH"
    fi

    echo "wrote ${OUTPUT_SRT_FILEPATH}" >&2
    if [[ "$EXTRACT_HOST_OUTPUT_DIRECTORY_PATH" != "" ]]; then
      echo "wrote per-VOB SRT files under ${EXTRACT_HOST_OUTPUT_DIRECTORY_PATH}/per_vob" >&2
    fi
    ;;

  *)
    die "unknown subcommand: ${SUBCOMMAND} (expected list_titles, list_chapters, list_subtitles, or extract)"
    ;;
esac
