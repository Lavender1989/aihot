#!/usr/bin/env bash
# ============================================================================
# run_once.sh
#
# Full pipeline: generate the daily report + push the card to Feishu.
# Use this for manual testing or as the single cron entry point.
#
# Usage:
#   ./scripts/run_once.sh
# ============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Force Beijing time
export TZ=Asia/Shanghai

echo "========================================="
echo "  AIHOT Daily Pipeline"
echo "  $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "========================================="
echo ""

# ---------------------------------------------------------------
# Load .env
# ---------------------------------------------------------------
if [ -f "${PROJECT_DIR}/.env" ]; then
    source "${PROJECT_DIR}/.env"
    echo "[OK] .env loaded"
else
    echo "[WARN] .env not found — push step may fail"
fi

# ---------------------------------------------------------------
# Step 1: Generate Markdown + Card JSON
# ---------------------------------------------------------------
echo ""
echo "--- Step 1: Generate ---"
bash "${SCRIPT_DIR}/run_agent_daily.sh"
echo "[OK] Generation complete"

# ---------------------------------------------------------------
# Step 2: Push card to Feishu
# ---------------------------------------------------------------
echo ""
echo "--- Step 2: Push to Feishu ---"
bash "${SCRIPT_DIR}/push_feishu.sh"
echo "[OK] Push complete"

echo ""
echo "========================================="
echo "  Pipeline finished successfully"
echo "========================================="
