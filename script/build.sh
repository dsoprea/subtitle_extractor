#!/usr/bin/env bash

# Build the vob_subtitle_extractor Docker image (Dockerfile at project root).
# Usage: build.sh [image_tag]

set -euo pipefail

SCRIPT_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIRECTORY/.." && pwd)"
SERVER_ROOT="$(cd "$PROJECT_ROOT/../server" && pwd)"
DOCKERFILE_FILEPATH="${PROJECT_ROOT}/Dockerfile"
REQUIREMENTS_FILEPATH="${PROJECT_ROOT}/requirements.docker.txt"
IMAGE_TAG="${1:-vob_subtitle_extractor:latest}"
EXPORT_SCRIPT_FILEPATH="${SERVER_ROOT}/script/support/export_python_requirements.sh"
DOCKER_EXPORT_PYTHON_VERSION="3.12.0"

usage_help() {
  cat <<'USAGE'
Usage: build.sh [image_tag]

Export requirements.docker.txt from an editable install using Python 3.12 (matching
the Docker image), then build with docker build. subtile-ocr is compiled from Rust
in the Dockerfile; pgsocr is installed during the image build.
Default image tag: vob_subtitle_extractor:latest

  -h, --help  Show this help
USAGE
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage_help
  exit 0
fi

if [[ ! -f "$EXPORT_SCRIPT_FILEPATH" ]]; then
  echo "error: export script not found: ${EXPORT_SCRIPT_FILEPATH}" >&2
  exit 1
fi

if command -v pyenv >/dev/null 2>&1; then
  export PYENV_VERSION="$DOCKER_EXPORT_PYTHON_VERSION"
fi

# shellcheck source=../../server/script/support/export_python_requirements.sh
source "$EXPORT_SCRIPT_FILEPATH"

export_editable_project_requirements \
  "$REQUIREMENTS_FILEPATH" \
  "$PROJECT_ROOT" \
  'keybert>=0.8' \
  'better-profanity>=0.7' \
  'google-genai>=1.0'

sed -i \
  -e '/^vob_subtitle_extractor==/d' \
  -e '/^extract_disc_subtitles==/d' \
  "$REQUIREMENTS_FILEPATH"

cd "$PROJECT_ROOT"
docker build -f "$DOCKERFILE_FILEPATH" -t "$IMAGE_TAG" .

echo "Built: ${IMAGE_TAG}" >&2
