#!/usr/bin/env python3
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path


def require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"[ERROR] Missing env: {name}", file=sys.stderr)
        sys.exit(1)
    return value


def post_json(url: str, payload: dict, headers: dict | None = None) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            **(headers or {}),
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    result = post_json(
        url,
        {
            "app_id": app_id,
            "app_secret": app_secret,
        },
    )

    if result.get("code") != 0:
        raise RuntimeError(f"Failed to get tenant_access_token: {result}")

    return result["tenant_access_token"]


def send_text_message(token: str, receive_id: str, receive_id_type: str, text: str) -> dict:
    url = f"https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type={receive_id_type}"

    result = post_json(
        url,
        {
            "receive_id": receive_id,
            "msg_type": "text",
            "content": json.dumps({"text": text}, ensure_ascii=False),
        },
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    if result.get("code") != 0:
        raise RuntimeError(f"Failed to send message: {result}")

    return result


def main() -> None:
    app_id = require_env("FEISHU_APP_ID")
    app_secret = require_env("FEISHU_APP_SECRET")
    receive_id = require_env("FEISHU_RECEIVE_ID")
    receive_id_type = os.environ.get("FEISHU_RECEIVE_ID_TYPE", "chat_id")

    if len(sys.argv) != 2:
        print("Usage: python3 scripts/feishu_send.py <markdown_file>", file=sys.stderr)
        sys.exit(1)

    md_file = Path(sys.argv[1])
    if not md_file.exists() or md_file.stat().st_size == 0:
        print(f"[ERROR] File not found or empty: {md_file}", file=sys.stderr)
        sys.exit(1)

    text = md_file.read_text(encoding="utf-8")

    token = get_tenant_access_token(app_id, app_secret)
    result = send_text_message(
        token=token,
        receive_id=receive_id,
        receive_id_type=receive_id_type,
        text=text,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()