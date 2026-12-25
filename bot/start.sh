#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="/home/container"
BOT_DIR="${ROOT_DIR}/bot"
PYTHON="/usr/local/bin/python"
REQUIREMENTS="${BOT_DIR}/requirements.txt"

cd "${BOT_DIR}"
export PIP_NO_CACHE_DIR=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PYTHONDONTWRITEBYTECODE=1

printf '\n[ZEINX] Disk space before dependency check:\n'
df -h "${ROOT_DIR}" || true

# Clear only pip's disposable download cache; do not touch bot databases or user data.
"${PYTHON}" -m pip cache purge >/dev/null 2>&1 || true

if [[ -f "${REQUIREMENTS}" ]]; then
    "${PYTHON}" -m pip install --disable-pip-version-check --no-cache-dir --no-compile --prefer-binary --prefix "${ROOT_DIR}/.local" -r "${REQUIREMENTS}"
fi

exec "${PYTHON}" "${BOT_DIR}/CodeX.py"
