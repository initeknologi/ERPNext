#!/usr/bin/env bash
# Install or update CryoCord CRM on an existing bench site.

set -euo pipefail

SITE_NAME="${1:-cryocord.localhost}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! command -v bench >/dev/null 2>&1; then
	echo "Run this script from an active bench directory or ensure bench is in PATH." >&2
	exit 1
fi

APP_LINK="apps/cryocord_crm"
if [[ ! -d "${APP_LINK}" ]]; then
	ln -s "${REPO_ROOT}" "${APP_LINK}"
fi

bench --site "${SITE_NAME}" install-app cryocord_crm || true
bench --site "${SITE_NAME}" migrate
bench build --app cryocord_crm

echo "CryoCord CRM installed on ${SITE_NAME}."
