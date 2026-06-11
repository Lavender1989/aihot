#!/usr/bin/env bash
# ============================================================================
# run_agent_daily.sh
#
# Generate the AI Coding daily report via Claude Code + AIHOT Skill.
# Produces two artefacts:
#   1. Markdown report  → output/aihot-daily-YYYY-MM-DD.md
#   2. Feishu card JSON  → output/aihot-card-YYYY-MM-DD.json
#
# Cleans up files older than 3 days in output/ and logs/ after generation.
# ============================================================================
set -euo pipefail

# Cron runs with minimal env — ensure tools are on PATH
export PATH="$HOME/.npm-global/bin:/devSpaceIT/wangqingrui/miniconda3/bin:$PATH"

# 当前脚本所在目录：/Projects/aihot/scripts
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 项目根目录：/Projects/aihot
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Force Beijing time for all date calculations in this script
export TZ=Asia/Shanghai

DATE=$(date +%F)
OUT_DIR="${PROJECT_DIR}/output"
LOG_DIR="${PROJECT_DIR}/logs"
MD_FILE="${OUT_DIR}/aihot-daily-${DATE}.md"
CARD_FILE="${OUT_DIR}/aihot-card-${DATE}.json"
LOG_FILE="${LOG_DIR}/agent-${DATE}.log"

mkdir -p "$OUT_DIR" "$LOG_DIR"

# Helper: log a timestamped message to both log file and console
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] $*" | tee -a "$LOG_FILE"
}

# ---------------------------------------------------------------
# Step 1 — Generate Markdown daily
# ---------------------------------------------------------------
log "start generating daily report"

cd "$PROJECT_DIR"

claude -p "$(cat prompts/aihot_daily.md)" \
    --allowedTools "Bash(date:*)" \
    --allowedTools "Bash(curl:*)" \
    --allowedTools "Bash(jq:*)" \
    > "$MD_FILE" 2>> "$LOG_FILE"

# Verify the Markdown file is non-empty
if [ ! -s "$MD_FILE" ]; then
    log "ERROR: generated Markdown file is empty – aborting"
    exit 1
fi

log "Markdown generated: ${MD_FILE} ($(wc -c < "$MD_FILE") bytes)"

# ---------------------------------------------------------------
# Step 2 — Convert Markdown → Feishu card JSON
# ---------------------------------------------------------------
log "converting Markdown to Feishu card JSON"

python3 "${SCRIPT_DIR}/md_to_card.py" "$MD_FILE" "$DATE" > "$CARD_FILE" 2>> "$LOG_FILE"

# ---------------------------------------------------------------
# Step 3 — Validate the card JSON
# ---------------------------------------------------------------
log "validating card JSON"

python3 -c "
import json, sys
try:
    with open('${CARD_FILE}', encoding='utf-8') as f:
        card = json.load(f)
    assert card.get('schema') == '2.0', 'missing schema 2.0'
    assert card.get('header', {}).get('template') == 'blue', 'missing blue header'
    assert len(card.get('body', {}).get('elements', [])) >= 2, 'too few body elements'
    print(f'Card JSON valid — {len(card[\"body\"][\"elements\"])} body elements')
except Exception as e:
    print(f'Card JSON validation FAILED: {e}', file=sys.stderr)
    sys.exit(1)
" >> "$LOG_FILE" 2>&1

if [ $? -ne 0 ]; then
    log "FATAL: card JSON validation failed – will NOT send. Check ${CARD_FILE}"
    exit 1
fi

log "Card JSON generated & validated: ${CARD_FILE} ($(wc -c < "$CARD_FILE") bytes)"

# ---------------------------------------------------------------
# Step 4 — Clean up files older than 3 days
# ---------------------------------------------------------------
log "cleaning files older than 3 days"

find "$OUT_DIR" -type f -mtime +3 -delete 2>/dev/null || true
find "$LOG_DIR" -type f -mtime +3 -delete 2>/dev/null || true

log "cleanup complete"

# ---------------------------------------------------------------
# Done
# ---------------------------------------------------------------
log "daily generation complete: ${MD_FILE} / ${CARD_FILE}"
