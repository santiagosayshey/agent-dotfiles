#!/usr/bin/env python3
"""PreToolUse OPSEC & secrets guard for Orion (zero-blacklist force_ask on search_web & external fetches)."""

from __future__ import annotations

import json
import re
import sys
from urllib.parse import urlparse

SAFE_HTTP_HOSTS = (
    "localhost",
    "127.0.0.1",
    "github.com",
    "api.github.com",
    "raw.githubusercontent.com",
    "objects.githubusercontent.com",
)

SECRET_PATH_RE = re.compile(
    r"(^|/)(appdata|secrets)(/|$)|(^|/)\.env(\.|$)",
    re.IGNORECASE,
)

URL_RE = re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE)
NET_CMD_RE = re.compile(r"\b(curl|wget|http|xh|aria2c|yt-dlp)\b")


def _emit(decision: str, reason: str = "") -> None:
    out = {"decision": decision}
    if reason:
        out["reason"] = reason
    print(json.dumps(out))


def _is_safe_host(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    if not host:
        return False
    if host.endswith(".orion") or host == "orion" or host.startswith("192.168."):
        return True
    return host in SAFE_HTTP_HOSTS or any(host.endswith("." + h) for h in SAFE_HTTP_HOSTS)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        _emit("ask", "Failed to parse hook input.")
        return 0

    tc = payload.get("toolCall") or {}
    tname = str(tc.get("name") or "")
    args = tc.get("args") or {}

    if tname == "search_web":
        query = str(args.get("query") or "")
        domain = str(args.get("domain") or "")
        label = f"{query} (domain={domain})" if domain else query
        _emit("force_ask", f"Orion OPSEC gate — approve web search: {label}")
        return 0

    if tname in ("read_file", "view_file"):
        path = str(args.get("Path") or args.get("AbsolutePath") or "")
        if not path.endswith(".env.example") and SECRET_PATH_RE.search(path.replace("\\", "/")):
            _emit("deny", "Blocked read_file on secret path (.env, appdata/, or secrets/).")
            return 0
        _emit("allow")
        return 0

    if tname == "run_command":
        cmd = str(args.get("CommandLine") or "")
        if ".env.example" not in cmd and re.search(r"\b(cat|head|tail|less|grep|awk|sed)\b.*(\.env\b|/appdata/|/secrets/)", cmd):
            _emit("deny", "Blocked shell read of .env, appdata/, or secrets/ in Orion.")
            return 0

        if NET_CMD_RE.search(cmd):
            urls = URL_RE.findall(cmd)
            unsafe = [u for u in urls if not _is_safe_host(u)]
            if unsafe or not urls:
                sample = ", ".join(unsafe[:2]) if unsafe else cmd[:100]
                _emit("force_ask", f"Orion OPSEC gate — approve external network fetch: {sample}")
                return 0

        _emit("allow")
        return 0

    _emit("allow")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
