#!/usr/bin/env bash

resolve_env_file() {
  local root_dir="${1:?root_dir is required}"
  local env_file="${ENV_FILE:-}"
  local profile="${PROFILE:-}"
  local candidate=""

  if [[ -n "${env_file}" ]]; then
    candidate="${env_file}"
  elif [[ -n "${profile}" ]]; then
    candidate="${root_dir}/configs/${profile}.env"
  else
    candidate="${root_dir}/.env"
  fi

  if [[ "${candidate}" != /* ]]; then
    candidate="${root_dir}/${candidate}"
  fi

  printf '%s\n' "${candidate}"
}

load_env_file() {
  local env_file="${1:?env_file is required}"

  if [[ ! -f "${env_file}" ]]; then
    echo "Config file not found: ${env_file}" >&2
    echo "Use .env by default, or pass PROFILE=<name> / ENV_FILE=<path>." >&2
    return 1
  fi

  set -a
  # shellcheck disable=SC1090
  source "${env_file}"
  set +a
}
