#!/usr/bin/env bash
# 定时测试：发送"你好"到飞书群，验证 crontab 在关闭终端后仍能运行
set -euo pipefail

# Cron runs with minimal env — ensure tools are on PATH
export PATH="$HOME/.npm-global/bin:/devSpaceIT/wangqingrui/miniconda3/bin:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Load env
[ -f "${PROJECT_DIR}/.env" ] && source "${PROJECT_DIR}/.env"
: "${FEISHU_RECEIVE_ID_TYPE:=chat_id}"

LOG_FILE="${PROJECT_DIR}/logs/cron.log"
mkdir -p "${PROJECT_DIR}/logs"

echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] crontab test: sending 你好..." | tee -a "$LOG_FILE"

lark-cli api POST /open-apis/im/v1/messages \
    --params "{\"receive_id_type\":\"${FEISHU_RECEIVE_ID_TYPE}\"}" \
    --data "{\"receive_id\":\"${FEISHU_RECEIVE_ID}\",\"msg_type\":\"text\",\"content\":\"{\\\"text\\\":\\\"你好 👋\\\"}\"}" \
    --as bot \
    >> "$LOG_FILE" 2>&1

echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] crontab test: done (exit $?)" | tee -a "$LOG_FILE"
