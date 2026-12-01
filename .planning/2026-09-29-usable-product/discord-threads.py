"""Read or archive Discord threads with the relay's bot token (read from .env, never printed).

Usage:
  discord-threads.py state ID [ID ...]   -> JSON {id: {"exists", "archived", "locked", "name"}}
  discord-threads.py archive ID           -> archives one thread, prints its new state
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ENV = Path("/home/drewp/main-projects/ebi-agent-chat-relay/.env")
API = "https://discord.com/api/v10/channels/"


def _token() -> str:
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if line.startswith("DISCORD_BOT_TOKEN="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("DISCORD_BOT_TOKEN missing from .env")


def _call(thread_id: str, method: str = "GET", body: dict | None = None) -> dict | None:
    if not thread_id.isdigit():
        raise SystemExit(f"not a thread id: {thread_id!r}")
    request = urllib.request.Request(
        API + thread_id,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bot {_token()}",
            "Content-Type": "application/json",
            "User-Agent": "DiscordBot (https://github.com/ebi-agent-chat-relay, 1.0)",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise SystemExit(f"Discord {method} {thread_id} failed: HTTP {error.code}") from None


def _state(data: dict | None) -> dict:
    if data is None:
        return {"exists": False, "archived": None, "locked": None, "name": None}
    meta = data.get("thread_metadata") or {}
    return {
        "exists": True,
        "archived": meta.get("archived"),
        "locked": meta.get("locked"),
        "name": data.get("name"),
    }


def main(argv: list[str]) -> None:
    if len(argv) < 2 or argv[0] not in {"state", "archive"}:
        raise SystemExit(__doc__)
    if argv[0] == "state":
        print(json.dumps({tid: _state(_call(tid)) for tid in argv[1:]}, ensure_ascii=False, indent=1))
        return
    print(json.dumps({argv[1]: _state(_call(argv[1], "PATCH", {"archived": True}))}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
