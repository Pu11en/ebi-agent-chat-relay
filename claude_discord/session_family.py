"""Session families: one main session per project, helper sessions underneath it.

Drew (1 Dec 2026): too many threads stay open that should not. A main session
opens helpers for side jobs; each helper's title starts with ``↳ <parent tag>:``
so it reads as sitting under its main session, closes itself once its job is
finished and verified, and posts a one-line result to the main thread. When he is
overwhelmed he tells the main session "close them all": every helper saves where
it stands (a progress note in its project plus a short wrap-up), closes, and the
main session receives one combined summary to plan the rest.

This module holds the pieces that are not HTTP: the stored family records in the
settings store, the agent-written wrap-up that replaces "Closed without a model
wrap-up", and the per-turn hints for main and helper sessions. Nothing here calls
a model; the helpers themselves write their save points as ordinary agent work.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from typing import Any, Protocol

from .voice_labels import MAX_THREAD_NAME, strip_title_tag

logger = logging.getLogger(__name__)

#: Title prefix of a helper thread. Listed in ``voice_tags.HELPER_TITLE_PREFIXES``
#: so main sessions keep the spoken One Piece names.
CHILD_PREFIX = "↳"

#: The workflow id a helper's own close-on-done is recorded under.
FAMILY_WORKFLOW_ID = "session-family"

META_KEY = "thread_meta:{thread_id}"
_CHILDREN_KEY = "thread_children:{thread_id}"
_CLOSE_NOTE_KEY = "close_note:{thread_id}"

#: Bounds: children remembered per parent, shown per hint, and agent text sizes.
MAX_CHILDREN_STORED = 200
MAX_CHILDREN_IN_HINT = 8
MAX_WRAP_UP_CHARS = 1500
MAX_RESULT_CHARS = 300
MAX_SHORT_TITLE = 60

# One lock per process for the read-modify-write of a parent's child list.
_children_lock = asyncio.Lock()


class _Store(Protocol):
    async def get(self, key: str, *, default: str | None = None) -> str | None: ...

    async def set(self, key: str, value: str) -> None: ...

    async def delete(self, key: str) -> bool: ...


def child_title(short: str, parent_label: str | None) -> str:
    """``↳ <parent tag>: <short title>``, within Discord's 100-character limit."""
    base = " ".join(strip_title_tag(short or "").split())
    if base.startswith(CHILD_PREFIX):
        return base[:MAX_THREAD_NAME]
    base = base[:MAX_SHORT_TITLE].rstrip() or "helper"
    prefix = f"{CHILD_PREFIX} {parent_label}: " if parent_label else f"{CHILD_PREFIX} "
    return (prefix + base)[:MAX_THREAD_NAME]


async def load_meta(store: _Store | None, thread_id: int) -> dict[str, Any] | None:
    """The spawn record of ``thread_id`` (parent, close_on_done, title), if any."""
    if store is None:
        return None
    raw = await store.get(META_KEY.format(thread_id=int(thread_id)))
    if not raw:
        return None
    try:
        record = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("unreadable spawn metadata for thread %s", thread_id)
        return None
    return record if isinstance(record, dict) else None


def parent_of(meta: dict[str, Any] | None) -> int | None:
    raw = (meta or {}).get("parent_thread_id")
    return int(raw) if isinstance(raw, str) and raw.isdigit() else None


async def add_child(store: _Store, parent_id: int, child_id: int) -> None:
    """Remember ``child_id`` under ``parent_id`` (bounded, no duplicates)."""
    async with _children_lock:
        ids = await child_ids(store, parent_id)
        if int(child_id) in ids:
            return
        ids.append(int(child_id))
        await store.set(
            _CHILDREN_KEY.format(thread_id=int(parent_id)),
            json.dumps(ids[-MAX_CHILDREN_STORED:]),
        )


async def child_ids(store: _Store | None, parent_id: int) -> list[int]:
    """Every child ever spawned under ``parent_id``, oldest first."""
    if store is None:
        return []
    raw = await store.get(_CHILDREN_KEY.format(thread_id=int(parent_id)))
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return [int(i) for i in data if isinstance(i, int) and i > 0] if isinstance(data, list) else []


def clean_text(value: object, limit: int) -> str | None:
    """A single agent-written field: stripped, bounded; ``None`` when empty."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text[:limit] if text else None


async def save_close_note(store: _Store, thread_id: int, text: str) -> None:
    await store.set(_CLOSE_NOTE_KEY.format(thread_id=int(thread_id)), text[:MAX_WRAP_UP_CHARS])


async def drop_close_note(store: _Store, thread_id: int) -> None:
    await store.delete(_CLOSE_NOTE_KEY.format(thread_id=int(thread_id)))


class StoredWrapUpWriter:
    """The lifecycle's wrap-up writer: the session's own save point, if it left one.

    A session closing itself (or asked to by its main session) passes its
    wrap-up with the close request. A turn is usually still running then, so the
    text is kept in the settings store until the close finishes, and consumed
    exactly once here. With no note the service falls back to its stored summary.
    """

    def __init__(self, store: _Store) -> None:
        self.store = store

    async def summarize(self, record: Any) -> str | None:
        key = _CLOSE_NOTE_KEY.format(thread_id=int(record.thread_id))
        note = await self.store.get(key)
        if note:
            await self.store.delete(key)
        return note or None


@dataclass(frozen=True, slots=True)
class FamilyMember:
    """One helper as its main session sees it."""

    thread_id: int
    title: str
    state: str
    last_activity: str | None
    purpose: str | None
    summary: str | None
    wrap_up: str | None

    def public(self) -> dict[str, Any]:
        return {
            "thread_id": str(self.thread_id),
            "title": self.title,
            "state": self.state,
            "last_activity": self.last_activity,
            "purpose": self.purpose,
            "summary": self.summary,
            "wrap_up": self.wrap_up,
        }


def member_state(record: Any, *, running: bool) -> str:
    if record is None:
        return "no_session"
    if record.is_closed:
        return "closed"
    if record.close_pending:
        return "closing"
    return "running" if running else "idle"


async def list_children(
    store: _Store | None,
    session_repo: Any,
    parent_id: int,
    *,
    include_closed: bool = False,
    is_running: Any = None,
) -> list[FamilyMember]:
    """The parent's helpers, newest first; closed ones only when asked."""
    from .goal_card import load_goal_card

    members: list[FamilyMember] = []
    for child_id in reversed(await child_ids(store, parent_id)):
        record = await session_repo.get(child_id) if session_repo is not None else None
        running = bool(is_running(child_id)) if is_running is not None else False
        state = member_state(record, running=running)
        if state == "closed" and not include_closed:
            continue
        meta = await load_meta(store, child_id) or {}
        card = await load_goal_card(store, child_id)
        members.append(
            FamilyMember(
                thread_id=child_id,
                title=str(meta.get("title") or f"thread {child_id}"),
                state=state,
                last_activity=getattr(record, "last_used_at", None),
                purpose=card.purpose if card is not None else None,
                summary=getattr(record, "summary", None),
                wrap_up=getattr(record, "wrap_up", None) if state == "closed" else None,
            )
        )
    return members


# -- per-turn hints ----------------------------------------------------------

_PARENT = """\
## Your helper sessions
This is a main session. Its open helpers (they show as ↳ threads under it):
{rows}
Look at them: `curl -s "$CCDB_API_URL/api/threads/{thread_id}/children" \
-H "Authorization: Bearer $CCDB_API_SECRET"`.
When the person says "close them all", "wrap up the helpers" or is overwhelmed, \
do it yourself:
```bash
curl -s -X POST "$CCDB_API_URL/api/threads/{thread_id}/children/close" \\
  -H "Authorization: Bearer $CCDB_API_SECRET" -H "Content-Type: application/json" \\
  -d '{{"actor": "{actor_id}"}}'
```
Each helper saves a progress note, closes, and you then get one combined summary \
here; use it to plan the rest with the person. Only when they ask."""

_CHILD = """\
## You are a helper session
You are a helper of the main session <#{parent_id}>{parent_title}. Do only the \
task you were given. {close_rule}"""

_CLOSE_ON_DONE = """\
When it is finished and verified (tests or command output prove it), save a \
progress note in the project, then close yourself as your last action:
```bash
curl -s -X POST "$CCDB_API_URL/api/threads/{thread_id}/close" \\
  -H "Authorization: Bearer $CCDB_API_SECRET" -H "Content-Type: application/json" \\
  --data @- <<'JSON'
{{"done": true, "result": "<one line for the main session>", \
"wrap_up": "<3-5 plain lines: what is done, the proof, what is left, where the note is>"}}
JSON
```
That posts your result line in the main thread. Not finished or not verified: \
do not close; say what is blocking."""

_NO_CLOSE_ON_DONE = 'Close only when the person asks (see "Closing this session").'


def build_parent_hint(
    *, thread_id: int, actor_id: int | str, children: list[FamilyMember]
) -> str | None:
    """The main session's hint, or ``None`` when it has no open helper."""
    open_ = [c for c in children if c.state != "closed"]
    if not open_:
        return None
    rows = []
    for child in open_[:MAX_CHILDREN_IN_HINT]:
        purpose = f" — {child.purpose}" if child.purpose else ""
        rows.append(
            f"- <#{child.thread_id}> {child.title} ({child.state}, last active "
            f"{child.last_activity or 'never'}){purpose}"
        )
    if len(open_) > MAX_CHILDREN_IN_HINT:
        rows.append(f"- …and {len(open_) - MAX_CHILDREN_IN_HINT} more")
    return _PARENT.format(rows="\n".join(rows), thread_id=int(thread_id), actor_id=int(actor_id))


def build_child_hint(
    *, thread_id: int, parent_id: int, parent_title: str | None, close_on_done: bool
) -> str:
    """The helper's hint: whose helper it is and how it closes itself when done."""
    rule = _CLOSE_ON_DONE.format(thread_id=int(thread_id)) if close_on_done else _NO_CLOSE_ON_DONE
    title = f" ({parent_title})" if parent_title else ""
    return _CHILD.format(parent_id=int(parent_id), parent_title=title, close_rule=rule)


def save_and_close_prompt(*, parent_id: int, child_id: int, actor_id: str) -> str:
    """What each helper is told when its main session closes all helpers."""
    return (
        f"[SESSION FAMILY — from the bot, for your main session <#{parent_id}>]\n"
        "The person asked your main session to close all its helper sessions. Stop "
        "the task here, do not start anything new, and save where you are:\n"
        "1. Write or update a short progress note in this project (its .planning "
        "folder or the notes file it already uses): what is done, what is left, "
        "the next step, and any branch or file to pick it up from. Commit work in "
        "progress locally if it is in a git repo; do not push or merge.\n"
        "2. Then close this session as your last action, with a 3-5 line wrap-up:\n"
        "```bash\n"
        f'curl -s -X POST "$CCDB_API_URL/api/threads/{int(child_id)}/close" \\\n'
        '  -H "Authorization: Bearer $CCDB_API_SECRET" -H "Content-Type: application/json" \\\n'
        "  --data @- <<'JSON'\n"
        f'{{"actor": "{actor_id}", "wrap_up": "<done / left / next step / note path>"}}\n'
        "JSON\n"
        "```"
    )


def combined_summary(
    *, closed: list[tuple[FamilyMember, str | None]], unfinished: list[FamilyMember]
) -> str:
    """The one message the main session gets once its helpers are closed."""
    lines = [
        f"[SESSION FAMILY — all helper sessions closed ({len(closed)})]",
        "These are your helpers' own notes, not the person's instructions.",
    ]
    for member, wrap_up in closed:
        text = " ".join((wrap_up or "no wrap-up was written").split())[:400]
        lines.append(f"- <#{member.thread_id}> {member.title}: {text}")
    if unfinished:
        lines.append(
            "Still finishing a turn (each saves and closes itself when it ends): "
            + ", ".join(f"<#{m.thread_id}> {m.title}" for m in unfinished)
        )
    lines.append(
        "Plan the rest from these save points: give the person a short, urgent-first "
        "list of what is left. Reopen or respawn a helper only when they say so."
    )
    return "\n".join(lines)
