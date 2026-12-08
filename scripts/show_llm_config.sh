#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

source "${ROOT_DIR}/scripts/env_helpers.sh"
ENV_PATH="$(resolve_env_file "${ROOT_DIR}")"
load_env_file "${ENV_PATH}"

cat <<EOF
CONFIG_FILE=${ENV_PATH}
CS329Z_OPENAI_BASE_URL=${CS329Z_OPENAI_BASE_URL:-${OPENAI_BASE_URL:-}}
CS329Z_OPENAI_API_KEY=${CS329Z_OPENAI_API_KEY:-${OPENAI_API_KEY:-${API_KEY:-}}}
CS329Z_GRADING_MODEL=${CS329Z_GRADING_MODEL:-}
OPENROUTER_API_KEY=${OPENROUTER_API_KEY:-}
EOF
