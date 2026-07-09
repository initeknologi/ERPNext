#!/usr/bin/env bash
# Bootstrap a Frappe bench with ERPNext v15 and CryoCord CRM for local development.
# Tested on Ubuntu 22.04+ / WSL2. Requires sudo for system packages.

set -euo pipefail

BENCH_NAME="${BENCH_NAME:-frappe-bench}"
SITE_NAME="${SITE_NAME:-cryocord.localhost}"
FRAPPE_BRANCH="${FRAPPE_BRANCH:-version-15}"
ERP_BRANCH="${ERP_BRANCH:-version-15}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin}"

log() { echo "[setup-bench] $*"; }

if ! command -v python3 >/dev/null 2>&1; then
	echo "python3 is required." >&2
	exit 1
fi

if [[ "$(uname -s)" == "Linux" ]] && ! command -v bench >/dev/null 2>&1; then
	log "Installing bench CLI..."
	pip3 install --user frappe-bench
	export PATH="${HOME}/.local/bin:${PATH}"
fi

if ! command -v bench >/dev/null 2>&1; then
	echo "bench CLI not found. Install frappe-bench first: pip install frappe-bench" >&2
	exit 1
fi

BENCH_DIR="${HOME}/${BENCH_NAME}"

if [[ ! -d "${BENCH_DIR}" ]]; then
	log "Initializing bench at ${BENCH_DIR} (Frappe ${FRAPPE_BRANCH})..."
	bench init "${BENCH_DIR}" --frappe-branch "${FRAPPE_BRANCH}" --skip-redis-config-generation
fi

cd "${BENCH_DIR}"

if [[ ! -d "apps/erpnext" ]]; then
	log "Fetching ERPNext ${ERP_BRANCH}..."
	bench get-app erpnext --branch "${ERP_BRANCH}"
fi

APP_LINK="apps/cryocord_crm"
if [[ ! -d "${APP_LINK}" ]]; then
	log "Linking CryoCord CRM from ${REPO_ROOT}..."
	ln -s "${REPO_ROOT}" "${APP_LINK}"
fi

if ! bench --site "${SITE_NAME}" list-apps >/dev/null 2>&1; then
	log "Creating site ${SITE_NAME}..."
	bench new-site "${SITE_NAME}" \
		--admin-password "${ADMIN_PASSWORD}" \
		--mariadb-root-password "${DB_ROOT_PASSWORD:-}" \
		--install-app erpnext \
		--install-app cryocord_crm
else
	log "Site ${SITE_NAME} exists — running migrate..."
	bench --site "${SITE_NAME}" migrate
fi

log "Done. Start the dev server with:"
echo "  cd ${BENCH_DIR} && bench start"
echo "  Login: http://${SITE_NAME}:8000 (Administrator / ${ADMIN_PASSWORD})"
