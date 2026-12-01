"""TaskLoopCog — run a plan one task at a time, a fresh session per task.

The Discord side of :mod:`claude_code_core.task_loop`. A planner (a person with
``/gowork``, or a planner session via ``POST /api/loops`` after the
person said yes) points it at a plan file. The cog opens one worker thread next
to the planner and runs rounds there: each round is a new session on whatever
harness the thread uses, so the loop works the same on Claude Code, Codex and
DSH. Progress lines go back to where the loop was started.

Nothing here uses buttons. Every question is a plain message, and whatever the
person types next in that channel or thread is the answer — Drew answers in his
own words ("claude sonnet", "yes", "what does that mean"), and the flow adapts
to that rather than the other way round. Typing in a worker thread while a task
runs is passed to the next task as a note instead of starting a side chat.
"""

from __future__ import annotations

import asyncio
import contextlib
import datetime
import logging
import os
import re
import shlex
import shutil
import tempfile
import time
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

import discord
from discord import app_commands
from discord.ext import commands

from claude_code_core.build_queue import BuildQueue, QueueItem, morning_summary
from claude_code_core.capacity import BackendFailure, classify_failure
from claude_code_core.capacity_policy import FallbackTarget, RecoveryStatus, RecoveryTracker
from claude_code_core.child_env import strip_transport_credentials
from claude_code_core.escalation import CONSULT_DISALLOWED_TOOLS
from claude_code_core.gowork_blockers import BlockerLedger
from claude_code_core.gowork_friction import FrictionEvent, append_friction
from claude_code_core.gowork_handoff import (
    build_handoff,
    persist_handoff,
    render_worker_prompt,
)
from claude_code_core.gowork_plan import (
    PlanTree,
    PlanValidationError,
    has_manifest,
    load_plan_tree,
)
from claude_code_core.gowork_records import (
    append_record,
    lessons_prompt,
    read_records,
    track_record,
)
from claude_code_core.gowork_report import render_blocker_question
from claude_code_core.gowork_schedule import ReadyTask
from claude_code_core.gowork_state import StaleAttemptError, open_build_state
from claude_code_core.loop_store import LoopRecord, LoopStore
from claude_code_core.session_repo import CloseAuthority
from claude_code_core.task_loop import (
    LoopOutcome,
    ManifestResult,
    Status,
    TaskContext,
    TaskLoop,
    _is_repairable,
    append_fix_task,
    append_tasks,
    checker_prompt,
    clear_reply,
    constrain_groups,
    contexts_for_steps,
    count_tasks,
    finished_checks,
    first_unchecked,
    goal_interview_prompt,
    group_prompt,
    hard_step_prompt,
    interview_plan_filename,
    is_looks_good,
    list_plans,
    list_plans_across,
    merge_open_tasks,
    missing_steps_prompt,
    needs_you,
    open_task_contexts,
    open_tasks,
    parallel_prompt,
    parked_choice,
    parse_check_results,
    parse_groups,
    parse_hard,
    parse_interview_plan,
    parse_new_steps,
    parse_pick,
    parse_review,
    parse_review_verdict,
    parse_status,
    plan_check_command,
    plan_goal,
    plan_interview_prompt,
    project_for_thread,
    project_of,
    review_step_prompt,
    run_check,
    short_label,
    skip_task,
    split_prompt,
    step_ai_prompt,
    take_snapshot,
    tick_task,
)
from claude_code_core.work_copy import (
    DEFAULT_ROOT,
    WorkCopy,
    WorkCopyError,
    commit_all,
    create_project_copy,
    create_side_copy,
    create_work_copy,
    head_commit,
    integrate_build,
    is_gowork_branch,
    is_under_work_root,
    keep_work,
    merge_side_copy,
    remove_side_copy,
    remove_work_copy,
    side_copy_for,
    side_has_new_work,
    side_is_merged,
)
from claude_code_core.work_copy import (
    _git as _wc_git,
)

from ..backend_settings import ALL_BACKENDS
from ..lifecycle_adapters import build_lifecycle_service
from ..project_creation import ProjectRoots, configured_root_list
from ..session_lifecycle import CloseAuthorization, CloseState, SessionLifecycleService
from ..thread_policy import may_post_unsolicited, thread_is_archived
from ..voice_tags import VoiceTagger
from ._run_helper import capacity_coordinator, parallel_limit, run_capacity_ticks

if TYPE_CHECKING:
    from .claude_chat import ClaudeChatCog

logger = logging.getLogger(__name__)

#: How long a question waits for a typed reply before the loop pauses.
ASK_TIMEOUT_SECONDS = 12 * 60 * 60
#: A finished build waits for "looks good" as long as it takes; this is how
#: often it reminds the person that it is still waiting.
VERDICT_REMIND_SECONDS = 24 * 60 * 60
#: How long starting a new plan waits for the project's open build to close.
SWITCH_TIMEOUT_SECONDS = 45 * 60
#: How long cog_unload waits for running builds to stop before moving on.
UNLOAD_TIMEOUT_SECONDS = 10
#: How often the adaptive capacity re-measures the host.
CAPACITY_TICK_SECONDS = 15
#: How long starting a build waits for the harness/model or plan reply.
PICK_TIMEOUT_SECONDS = 12 * 60 * 60
_NOT_PICKED = "Not started: you didn't pick an AI in time. Say go work again when you're ready."
#: After "wait" on a usage limit, try the same AI again this much later.
LIMIT_WAIT_SECONDS = 30 * 60
#: The start list's first choice: a quick AI picks the AI for each step.
PER_STEP = "per-step"
#: A model word meaning "the best model of this AI for each step" ("codex auto").
_EACH_STEP_MODELS = {"auto", "per-step", "each-step"}
_EACH_STEP_RE = re.compile(r"\b(each|every|per) step\b|\bauto\b")
#: A family this small is offered whole to the per-step picker (Codex's list is
#: curated); bigger ones (Claude lists every old Opus) get one model per level.
ALL_MODELS_UP_TO = 6
#: How long the quick step-AI picker may take before the build keeps its AI.
PICK_AI_TIMEOUT_SECONDS = 60
#: The build queue's morning summary posts after this hour (local time).
MORNING_HOUR = 8
#: When the goal isn't met, add the missing steps and keep going this many times.
GOAL_AUTO_ROUNDS = 3
#: One goal-interview turn (a one-shot AI reading the project) may take this long.
INTERVIEW_TIMEOUT_SECONDS = 240
#: The goal interview: up to 5 questions, the approval, and a couple of changes.
GOAL_INTERVIEW_ROUNDS = 9
#: The build interview (/build): up to 7 questions, the draft, a few changes.
PLAN_INTERVIEW_ROUNDS = 14
#: Words that end the build interview without a plan.
_STOP_INTERVIEW_RE = re.compile(r"^\s*(stop|cancel|never ?mind|quit)\b[\s!.]*$", re.I)
#: Replies to a usage limit that mean "wait for it to reset".
_WAIT_WORDS = {"wait", "a", "wait for it", "wait for reset", "same", "later"}

#: Report lines that need the person: a question, a stop, the end. Progress
#: ("✅ Task 3 of 9 done") posts quietly — Drew chose pings only when needed.
_PING_PREFIXES = ("❓", "🛑", "🏁", "⏸️", "💥")

#: Words that name a harness in a typed reply.
_HARNESS_WORDS = {
    "claude": "claude",
    "codex": "codex",
    "dsh": "dsh",
    "deepseek": "dsh",
    "local": "local",
    "ollama": "local",
    "agui": "agui",
}
_SAME_WORDS = {"same", "current", "default", "whatever"}
#: Typed where a build was started, ends that channel's chat session.
_CLOSE_WORDS = {"close", "close session", "close this session"}
_FILLER = {"use", "with", "please", "the", "model", "and", "on", "a", "it", "for", "harness"}
_WORD_RE = re.compile(r"[a-z0-9][a-z0-9._:/-]*")


def parse_harness_reply(text: str, current: str | None) -> tuple[str, str | None] | None:
    """Read "claude sonnet", "dsh deepseek-pro", "codex" or "same" from a typed reply."""
    words = _WORD_RE.findall(text.lower())
    if words and words[0] in _SAME_WORDS and current:
        return current, None
    for i, word in enumerate(words):
        backend = _HARNESS_WORDS.get(word)
        if backend is None or backend not in ALL_BACKENDS:
            continue
        rest = [w for w in words[i + 1 :] if w not in _FILLER]
        return backend, (rest[0] if rest else None)
    return None


def split_per_step(harness: str | None, model: str | None) -> tuple[str | None, str | None, bool]:
    """A pick as (harness, model) → (harness, model, per_step).

    ``(PER_STEP, "codex")`` and ``("codex", "auto")`` both mean: the best Codex
    model for each step. ``(PER_STEP, None)`` keeps the thread's own AI family.
    """
    if harness == PER_STEP:
        return model, None, True
    if harness and (model or "").lower() in _EACH_STEP_MODELS:
        return harness, None, True
    return harness, model, False


def _family_named(text: str, current: str | None) -> str | None:
    """The AI family a typed reply names, when it isn't the thread's own."""
    for word in _WORD_RE.findall(text.lower()):
        backend = _HARNESS_WORDS.get(word)
        if backend in ALL_BACKENDS and backend != current:
            return backend
    return None


class PickDeclinedError(Exception):
    """The person typed something other than a choice, so the normal chat answers it."""


def choice_letter(i: int) -> str:
    """0 → A, 25 → Z, 26 → AA … — however many choices there are."""
    letters = ""
    i += 1
    while i:
        i, rem = divmod(i - 1, 26)
        letters = chr(ord("A") + rem) + letters
    return letters


_LETTER_REPLY_RE = re.compile(r"^\s*(?:option\s+)?\(?([a-z]{1,2})\)?[\s.!)]*$", re.IGNORECASE)


def parse_plan_reply(text: str, plans: list[Path]) -> Path | None:
    """A typed letter ("B", "b)", "option c") → that plan."""
    m = _LETTER_REPLY_RE.match(text or "")
    if not m:
        return None
    wanted = m.group(1).upper()
    for i, plan in enumerate(plans):
        if choice_letter(i) == wanted:
            return plan
    return None


def _chunks(lines: list[str], limit: int = 1900) -> list[str]:
    """Split a long list into Discord-sized messages without breaking a line."""
    out: list[str] = []
    current = ""
    for line in lines:
        if current and len(current) + len(line) + 1 > limit:
            out.append(current)
            current = ""
        current = f"{current}\n{line}" if current else line
    if current:
        out.append(current)
    return out


_BLUE, _GREEN, _AMBER = 0x2D6A86, 0x2F7D4F, 0xE8A317
_MARK = {"pass": "✅", "fail": "❌", "skip": "⚪"}
_FIX_WORDS = {"fix", "fix it", "fix them", "fix those", "fix that"}
_ADD_WORDS = {"add them", "add", "add those", "add these", "yes add them", "add the steps"}
#: "Keep it anyway": on a clash, the build's version of the clashing files wins.
_TAKE_BUILD_WORDS = {
    "use the build's version",
    "use the builds version",
    "take the build's version",
    "take the builds version",
    "the build wins",
    "keep it anyway",
}


_STOP_WORDS = {
    "close",
    "close it",
    "close this",
    "stop",
    "stop it",
    "wrap up",
    "wrap it up",
    "end it",
    "save and close",
    "save and stop",
}


#: Where a build sits between cost and quality (Drew's pick: balanced by default).
MODES = ("cheap", "balanced", "careful")
_MODE_NOTES = {
    "cheap": "no reviews, no strongest-AI retries",
    "balanced": "hard steps reviewed; say cheap or careful to change",
    "careful": "every step reviewed, the strongest AI when stuck",
}


_CHEAP_WORDS = ("haiku", "flash", "mini", "turbo", "nano", "fastest", "cheapest", "affordable")
# "pro" only as its own word: Codex's gpt-5.5 note says "Proven …", which isn't "pro".
_STRONG_RE = re.compile(r"opus|fable|astra|most capable|strongest|(?:^|[\s-])pro\b")


def model_tier(model: str, note: str = "") -> int:
    """0 = fast and cheap, 1 = mid-level, 2 = strongest — from the model's name and note.

    Live catalogs rarely say "most capable", so the name decides; the note only helps.
    """
    text = f" {model} {note}".lower()
    if any(w in text for w in _CHEAP_WORDS):
        return 0
    if _STRONG_RE.search(text):
        return 2
    return 1


def parse_mode(text: str | None) -> str | None:
    """ "go work, cheap" / "careful" → the mode named in the words, or None."""
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    for mode in ("cheap", "careful"):
        if mode in words:
            return mode
    return None


def wants_close(text: str) -> bool:
    """Typed in a build's thread: keep the finished steps and end the build.

    Only the bare command counts. A longer sentence ("save what you have and
    close") goes to the AI, which saves and ends with PAUSE.
    """
    return clear_reply(text) in _STOP_WORDS


def _match_ai(
    reply: str, options: list[tuple[str, str, str]], current: str | None, first: int = 1
) -> tuple[str, str | None] | None:
    """A lettered choice from *options* (letter *first* is the first) or a typed AI name."""
    m = _LETTER_REPLY_RE.match(reply)
    if m is not None:
        wanted = m.group(1).upper()
        for i, (harness, model, _note) in enumerate(options, start=first):
            if choice_letter(i) == wanted:
                return harness, model
    picked = parse_harness_reply(reply, current)
    if picked is None:
        return None
    harness, model = picked
    if model and not any(h == harness and m == model for h, m, _n in options):
        model = None  # a word that isn't a real model (this made "claude · each")
    return harness, model


def plan_card(
    plan_text: str,
    plan_name: str,
    harness: str | None,
    model: str | None,
    groups: list[list[str]] | None = None,
    mode: str = "balanced",
) -> Any:
    """The "here's what I'm going to do" card: every step left, in plain words."""
    ai = " · ".join(x for x in (harness, model) if x) or "the thread's usual AI"
    lines = [
        f"**Plan:** {plan_name}",
        f"**AI doing the work:** {ai}",
        f"**Mode:** {mode} — " + _MODE_NOTES.get(mode, ""),
        "",
    ]
    for task in open_tasks(plan_text):
        dot = "🟡" if needs_you(task) else "🟢"
        tail = " — I'll ask you first" if dot == "🟡" else ""
        lines.append(f"{dot} **{short_label(task)}**{tail}")
    together = [g for g in groups or [] if len(g) > 1]
    if together:
        lines += ["", "⚡ **Built at the same time:**"]
        lines += [f"• {' + '.join(short_label(s, 40) for s in g)}" for g in together]
    lines += ["", "🟢 I do it by myself   🟡 I stop and ask you"]
    return discord.Embed(
        title="📋 Here's what I'm going to do",
        description=_fit("\n".join(lines)),
        color=_BLUE,
    )


def finished_card(
    name: str,
    done: int,
    recaps: list[str],
    results: list[tuple[str, str]],
    proposed: list[str] | None = None,
    lessons: list[str] | None = None,
) -> Any:
    """The last card: what got done, what the bot checked itself, what to type."""
    fails = [r for r in results if r[0] == "fail"]
    lines = [f"**All {done} steps are done.**"]
    if recaps:
        lines += ["", "**What got done**", *[f"• {r}" for r in recaps[-10:]]]
    if results:
        lines += ["", "**What I checked myself**"]
        lines += [f"{_MARK.get(kind, '⚪')} {what}" for kind, what in results]
    if lessons:
        lines += ["", "**Next time**", *[f"• {b}" for b in lessons]]
    lines.append("")
    if proposed:
        lines += [
            "🎯 **The goal isn't met yet.** These steps would get there:",
            *[f"• {step}" for step in proposed],
            "Type **add them** to add these steps and keep going.",
            "",
        ]
    if fails:
        lines.append(
            f"**{len(fails)} check{'s' if len(fails) > 1 else ''} failed.** Type **fix** and "
            "I'll fix it, or **looks good** to keep it anyway."
        )
    else:
        lines.append("Type **looks good** to keep it.")
    lines.append(
        "Type **looks good** here to keep it. The build's own thread is a normal chat now: "
        "ask it anything or test it there."
    )
    return discord.Embed(
        title=f"🏁 {name} is finished",
        description=_fit("\n".join(lines)),
        color=_AMBER if fails else _GREEN,
    )


def _fit(text: str, limit: int = 4000) -> str:
    """Embeds hold 4,096 characters; cut at a line, never mid-word."""
    if len(text) <= limit:
        return text
    return text[: text.rfind("\n", 0, limit - 2)] + "\n…"


def _check_argv(command: str) -> list[str]:
    """A task's acceptance check as an argv (no shell), or [] when there is none."""
    text = command.strip()
    if not text or text.lower() in ("none", "n/a", "-"):
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return []


def _is_interrupted(reason: str) -> bool:
    return "interrupted by a restart" in reason.lower()


def _helper_env(runner: Any) -> dict[str, str]:
    """The environment for a one-shot helper CLI call (E2).

    The runner's own environment when it has one (same keys and overlay as a real
    session); otherwise the bot's environment with every transport credential
    removed. Never ``None`` — that would hand the child ``DISCORD_BOT_TOKEN`` and
    ``CCDB_API_SECRET`` whenever the runner is missing or its ``_build_env`` fails.
    """
    if runner is not None:
        try:
            env = runner._build_env()
        except Exception:
            logger.warning("gowork: falling back to a stripped environment", exc_info=True)
        else:
            if isinstance(env, dict):
                return env
    return strip_transport_credentials(dict(os.environ))


def _same_or_inside(path: Path, root: Path) -> bool:
    """Whether *path* is *root* or beneath it, after symlinks and case are settled."""
    inner = Path(os.path.normcase(os.path.realpath(path)))
    outer = Path(os.path.normcase(os.path.realpath(root)))
    return inner == outer or outer in inner.parents


def _repo_check(tree: PlanTree, repo: Path) -> list[str] | None:
    """The ``check`` a secondary repository's plan declares, as an argv, or None.

    A repository is only integrated with a check of its own (E2); a plan whose
    project sits in *repo* and names one supplies it. Several plans in one
    repository must agree — differing checks are treated as none, and reported.
    """
    found: list[list[str]] = []
    for plan in tree.plans:
        if plan.check is None or not _same_or_inside(plan.project_path, repo):
            continue
        argv = _check_argv(plan.check)
        if argv and argv not in found:
            found.append(argv)
    return found[0] if len(found) == 1 else None


def _side_name(task_id: str, attempt: int) -> str:
    """One side copy per attempt, so a repair never destroys the clashing version it fixes."""
    return f"{task_id}-a{attempt}"


def _plan_text_of(copy: WorkCopy) -> str:
    try:
        return copy.plan_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


class BuildAlreadyRunningError(ValueError):
    """The plan is already being built; here is that build, do not open another."""

    def __init__(self, running: _Running) -> None:
        super().__init__(
            f"`{running.copy.plan_path.name if running.copy else 'this plan'}` is already "
            f"running in {running.thread.mention if running.thread else 'its thread'}"
        )
        self.thread = running.thread
        self.build_id = running.build_id
        self.thread_id = running.worker_thread_id


_STATUS_VALUES = frozenset(status.value for status in Status)


@dataclass
class _Running:
    loop: TaskLoop
    repo_dir: Path
    worker_thread_id: int
    report_channel_id: int
    #: Stable identity in the LoopStore (several builds may share one project).
    build_id: str = ""
    resume_wait: LoopRecord | None = None
    #: A manifest build's work copies of its other projects, by repository root.
    project_copies: dict[Path, WorkCopy] | None = None
    #: Git touches one copy at a time: side copies are made and merged under this.
    git_lock: asyncio.Lock | None = None
    copy: WorkCopy | None = None
    task: asyncio.Task[LoopOutcome] | None = None
    thread: Any = None
    report_target: Any = None
    report: Any = None
    notify_user_id: int | None = None
    #: One plain-English line per finished task, for the summary at the end.
    recaps: list[str] | None = None
    #: Runs one fresh session in the worker thread (used for the bot's own check).
    run_session: Any = None
    #: True while the finished card waits for "looks good" or a fix.
    in_review: bool = False
    #: A new plan was started in this project: close this build by itself,
    #: keeping its finished steps, instead of asking.
    auto_finish: bool = False
    #: Wakes a stopped build that is waiting for the person (see auto_finish).
    wake: asyncio.Event | None = None
    #: Agree a goal with the person first when the plan has none.
    ask_goal: bool = False
    #: A quick AI picks the AI for every step.
    per_step_ai: bool = False
    #: The AI family the build stays in (the thread's backend when it started).
    family: str | None = None
    #: AIs that hit a usage limit during this build; the picker skips them.
    limited: set[str] = field(default_factory=set)
    #: Steps judged hard (the picker chose the strongest AI, or Haiku said so).
    hard_steps: set[str] = field(default_factory=set)
    #: How far unsticking went per step: 1 = stronger AI tried, 2 = split tried.
    unstuck: dict[str, int] = field(default_factory=dict)
    #: (step, harness, model) while a stuck step runs on a stronger AI.
    boosted: tuple[str, str, str | None] | None = None
    #: Started from the build queue; True while it waits for the person.
    queued: bool = False
    waiting_for_person: bool = False
    #: True while the build sits in _park waiting for the person (T21 wakes it).
    parked: bool = False
    #: The backup AI was switched to once already (it may not run out again).
    fallback_used: bool = False
    #: The build reached its finished card: the thread is a normal chat now.
    finished: bool = False
    #: "cheap", "balanced" or "careful" (see MODES).
    mode: str = "balanced"
    #: Rounds of missing steps added by themselves when the goal wasn't met.
    goal_rounds: int = 0
    #: This build's step records, and when the current round started and on which AI.
    records: list[dict[str, Any]] = field(default_factory=list)
    round_started: tuple[float, str] | None = None
    #: The step groups the quick AI made (labels), for parallel steps.
    groups: list[list[str]] = field(default_factory=list)
    #: On a usage limit, switch to this AI by itself instead of asking.
    fallback: tuple[str, str | None] | None = None


@dataclass
class _CapacityWait:
    """A build's live capacity recovery: the tracker and the one status message."""

    tracker: RecoveryTracker
    message: discord.Message | None = None


def _recap_line(text: str | None) -> str | None:
    """ "Task 3: CLI — What happened: …" from a worker's plain-English recap."""
    title = happened = None
    for line in (text or "").splitlines():
        clean = line.strip().strip("*").strip()
        if title is None and clean.lower().startswith("task "):
            title = clean.split("—")[0].strip()
        if happened is None and clean.lower().startswith("what happened:"):
            happened = clean.split(":", 1)[1].strip()
    if not (title or happened):
        return None
    return (f"{title}: {happened}" if title and happened else title or happened or "")[:200]


async def _restore_tracked(path: Path) -> None:
    """Throw away edits to tracked files in the build's own copy (never the project)."""
    proc = await asyncio.create_subprocess_exec(
        "git",
        "-C",
        str(path),
        "checkout",
        "--",
        ".",
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await proc.wait()


async def resolve_repo(plan_path: Path) -> Path:
    """Validate *plan_path* and return the git repository that contains it."""
    if not plan_path.is_absolute():
        raise ValueError("plan_path must be an absolute path")
    if plan_path.suffix.lower() != ".md" or not plan_path.is_file():
        raise ValueError(f"plan file not found (must be a .md file): {plan_path}")
    proc = await asyncio.create_subprocess_exec(
        "git",
        "-C",
        str(plan_path.parent),
        "rev-parse",
        "--show-toplevel",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    out, _ = await proc.communicate()
    if proc.returncode != 0 or not out.strip():
        raise ValueError(f"the plan must live inside a git repository: {plan_path}")
    return Path(out.decode().strip())


async def git_toplevel(path: Path) -> Path | None:
    """The git repository containing *path*, or None (not a folder, or no git)."""
    if not path.is_dir():
        return None
    proc = await asyncio.create_subprocess_exec(
        "git",
        "-C",
        str(path),
        "rev-parse",
        "--show-toplevel",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    out, _ = await proc.communicate()
    if proc.returncode != 0 or not out.strip():
        return None
    return Path(out.decode().strip())


class TaskLoopCog(commands.Cog):
    """``/gowork`` / ``/stopwork`` and the engine behind ``POST /api/loops``."""

    def __init__(
        self,
        bot: commands.Bot,
        *,
        allowed_user_ids: set[int] | None = None,
        work_root: Path | None = None,
        store: LoopStore | None = None,
        project_roots: Sequence[Path] | None = None,
    ) -> None:
        self.bot = bot
        self._allowed_user_ids = allowed_user_ids
        #: Where each build's own copy of the project is made (None = default).
        self._work_root = work_root
        #: Where a manifest may point a secondary plan (E2). None = read
        #: ``CCDB_PROJECT_ROOTS`` on each use, else the master repository's parent.
        self._project_roots = project_roots
        #: Every build in flight, by build id (several may share one project).
        self._running: dict[str, _Running] = {}
        #: Running builds on disk, so a bot restart resumes them.
        self._store = store or LoopStore()
        if self._store.work_root is None:  # records name copies to remove: confine them
            self._store.work_root = work_root or DEFAULT_ROOT
        self._project_copy_lock = asyncio.Lock()
        #: Every build's open questions (T20), beside the loop store.
        self._blockers = BlockerLedger(self._store.path.with_name("gowork-blockers.json"))
        #: Channels/threads waiting for the person's next typed message.
        self._waiters: dict[int, asyncio.Future[str]] = {}
        #: Waiters that only take a matching reply; anything else goes to the chat.
        self._accepts: dict[int, Any] = {}
        #: A stuck step tries a stronger AI, then smaller steps, before asking (idea 4).
        self.smart_unstick = True
        #: A different AI reviews every finished step before it counts (idea 5).
        self.smart_review = True
        #: Every step of every build, for the picker's track record (idea 7).
        self._records_path = (work_root or DEFAULT_ROOT) / "step-records.jsonl"
        #: Builds waiting in line (idea 6), and where each asked to be reported.
        self._queue = BuildQueue((work_root or DEFAULT_ROOT) / "queue.json")
        self._queue_reports: dict[int, Any] = {}
        self._queue_lock = asyncio.Lock()
        #: Projects whose build is being set up (copy, thread) or asking which AI to use.
        #: (project, plan file name) pairs whose thread is being opened right now.
        self._starting: set[tuple[Path, str]] = set()
        self._asking: set[Path] = set()

    def _chat(self) -> ClaudeChatCog:
        cog: Any = self.bot.cogs.get("ClaudeChatCog")
        if cog is None:
            raise RuntimeError("ClaudeChatCog is not loaded")
        return cog

    def _session_repo(self) -> Any | None:
        """The chat cog's session store, or None when it isn't loaded (never raises)."""
        return getattr(self.bot.cogs.get("ClaudeChatCog"), "repo", None)

    async def _may_post(self, target: Any, what: str) -> bool:
        """Whether an unprompted *what* may go to *target* (see ``thread_policy``).

        A thread that has been put away is left alone and the skip is logged, not
        queued: a person's own message is the only thing that reopens a thread.
        """
        if await may_post_unsolicited(await self._as_shown_now(target), self._session_repo()):
            return True
        logger.info(
            "gowork: not posting %s: %s is archived or closed", what, getattr(target, "id", target)
        )
        return False

    async def _as_shown_now(self, target: Any) -> Any:
        """*target* as Discord shows it now, when the object in hand may be out of date.

        discord.py stops updating a thread object once its thread is archived: it
        drops that object from its cache and makes a new one when the thread comes
        back. A build keeps the object it started with, so once its finish put the
        thread away and "fix" brought it back, that object would still say archived
        and every later report would be skipped. Only an object that says archived
        is looked at again — the bot's cache first, then one fetch — and a look that
        fails keeps the object as it is.
        """
        if not isinstance(target, discord.Thread) or not thread_is_archived(target):
            return target
        live = self.bot.get_channel(target.id)
        if isinstance(live, discord.Thread):
            return live
        try:
            fetched = await self.bot.fetch_channel(target.id)
        except Exception:
            return target
        return fetched if isinstance(fetched, discord.Thread) else target

    @property
    def running(self) -> list[_Running]:
        return list(self._running.values())

    def _running_in(self, repo_dir: Path) -> list[_Running]:
        return [r for r in self._running.values() if r.repo_dir == repo_dir]

    def _running_plan(self, repo_dir: Path, plan_name: str) -> _Running | None:
        for running in self._running_in(repo_dir):
            if running.copy is not None and running.copy.plan_path.name == plan_name:
                return running
        return None

    async def find_running(self, plan_path: str) -> _Running | None:
        """The build already working on *plan_path*, if any (for start adapters)."""
        plan = Path(plan_path).expanduser()
        try:
            repo_dir = await resolve_repo(plan)
        except (ValueError, OSError):
            return None
        return self._running_plan(repo_dir, plan.name)

    async def _reply(self, interaction: Any, text: str, **kwargs: Any) -> None:
        """Answer a slash command; after long waits its token has expired, so use the channel."""
        try:
            await interaction.followup.send(text, **kwargs)
        except (discord.NotFound, discord.HTTPException):
            channel = getattr(interaction, "channel", None)
            if channel is not None:
                with contextlib.suppress(Exception):
                    await channel.send(text, **kwargs)

    def _busy(self, repo_dir: Path, plan_name: str, *, manifest: bool) -> bool:
        """Is a start for this plan blocked by builds already in flight?"""
        if manifest:
            return self._running_plan(repo_dir, plan_name) is not None or (
                (repo_dir, plan_name) in self._starting
            )
        return bool(self._running_in(repo_dir)) or any(r == repo_dir for r, _ in self._starting)

    async def wait_for_reply(
        self, channel_id: int, *, timeout: float, accept: Any = None, release: bool = True
    ) -> str | None:
        """Wait for the next message typed in *channel_id* (see take_message).

        With *accept*, a reply it rejects is left for the normal chat. With
        *release* (a picker), rejecting also ends this wait with PickDeclinedError;
        without it (a build waiting for an answer) the question keeps waiting.
        """
        future: asyncio.Future[str] = asyncio.get_running_loop().create_future()
        self._waiters[channel_id] = future
        if accept is not None:
            self._accepts[channel_id] = (accept, release)
        try:
            return await asyncio.wait_for(future, timeout)
        except TimeoutError:
            return None
        finally:
            if self._waiters.get(channel_id) is future:
                self._waiters.pop(channel_id, None)
                self._accepts.pop(channel_id, None)

    def take_message(self, message: Any) -> bool:
        """Claim a typed message for /gowork. True means the chat cog must ignore it.

        A pending question takes it as the answer. In a worker thread with no
        question pending, it becomes a note for the next task, so it never starts
        a side chat that races the loop.
        """
        channel_id = getattr(message.channel, "id", None)
        text = (getattr(message, "content", "") or "").strip()
        if channel_id is None or not text:
            return False
        claimed = self._take_blocker_reply(message, channel_id, text)
        if claimed is not None:
            return claimed
        for running in self._running.values():
            if (
                running.worker_thread_id == channel_id
                and not running.finished
                and wants_close(text)
            ):
                self._close_build(running)
                return True
        future = self._waiters.get(channel_id)
        if future is not None and not future.done():
            accept, release = self._accepts.get(channel_id) or (None, True)
            if accept is not None and not accept(text):
                if release:
                    future.set_exception(PickDeclinedError(text))
                return False  # not an answer: the normal chat takes it
            future.set_result(text)
            return True
        for running in self._running.values():
            if running.worker_thread_id == channel_id:
                running.loop.add_note(text)
                with contextlib.suppress(Exception):
                    asyncio.get_running_loop().create_task(
                        message.channel.send("-# 📝 Got it, I'll pass that to the next task.")
                    )
                return True
            if running.report_channel_id == channel_id and text.lower() in _CLOSE_WORDS:
                # "close" where the build was started ends that chat session, so
                # it stops chiming in; the build keeps going in its own thread.
                with contextlib.suppress(Exception):
                    asyncio.get_running_loop().create_task(
                        self._chat().close_session(message.channel)
                    )
                return True
        return False

    def _close_build(self, running: _Running) -> None:
        """ "close" in the build's thread: finish the round, keep what's done, end."""
        running.auto_finish = True
        running.loop.request_stop()
        running.wake = running.wake or asyncio.Event()
        running.wake.set()
        with contextlib.suppress(Exception):
            asyncio.get_running_loop().create_task(
                running.thread.send(
                    "-# 🗂️ Closing: I'll keep the finished steps in the project and end "
                    "this build once the current step stops."
                )
            )

    async def start_loop(
        self,
        channel: discord.TextChannel,
        plan_path: str,
        *,
        report_to: discord.abc.Messageable | None = None,
        notify_user_id: int | None = None,
        harness: str | None = None,
        model: str | None = None,
        fallback_harness: str | None = None,
        fallback_model: str | None = None,
        ask_goal: bool = False,
        per_step_ai: bool = False,
        queued: bool = False,
        mode: str | None = None,
    ) -> discord.Thread:
        """Open the worker thread and start the loop in the background."""
        plan = Path(plan_path).expanduser()
        repo_dir = await resolve_repo(plan)
        manifest = has_manifest(plan.read_text(encoding="utf-8", errors="replace"))
        same = self._running_plan(repo_dir, plan.name)
        if same is not None:
            raise BuildAlreadyRunningError(same)
        if self._busy(repo_dir, plan.name, manifest=manifest):
            raise ValueError(f"a task loop is already running in {repo_dir}")
        starting_key = (repo_dir, plan.name)
        self._starting.add(starting_key)  # a queued build must not start here meanwhile
        try:
            chat = self._chat()
            snap = await take_snapshot(repo_dir, plan)
            if snap.checked + snap.unchecked == 0 and not manifest:
                raise ValueError("the plan has no `- [ ]` tasks to work through")

            # The build works in its own copy: the real project is untouched until
            # Drew has tried the result, and other sessions in the same folder
            # can't collide with it.
            try:
                copy = await create_work_copy(repo_dir, plan, root=self._work_root)
            except WorkCopyError as exc:
                raise ValueError(f"couldn't make a separate copy of the project: {exc}") from exc
            work_dir = copy.path
            if ask_goal:
                # Everything before the build happens where it was planned (Drew's
                # pick): the goal is agreed there, then the build's thread opens.
                await self._goal_interview_first(
                    copy, report_to or channel, notify_user_id or self._only_user()
                )

            thread = await chat.spawn_session(
                channel,
                f"🔁 **Task loop** for `{plan}`\n"
                f"{snap.unchecked} of {snap.checked + snap.unchecked} tasks left. "
                "Each task runs in a fresh session on a separate copy of the project; "
                "I'll ask here if I need you; just type your answer.",
                thread_name=f"🔁 Task loop · {repo_dir.name}",
                auto_start=False,
                working_dir=str(work_dir),
                voice_addressable=False,
            )
            # The harness and model picked at start stick to the worker thread for
            # every round (per-thread settings, so other threads are unaffected).
            settings = getattr(chat, "_backend_settings", None)
            if settings is not None and harness:
                await settings.set_backend(harness, thread_id=thread.id)
                if model:
                    await settings.set_model(harness, model, thread_id=thread.id)
            report_target: discord.abc.Messageable = report_to or channel
            record = LoopRecord(
                repo_dir=str(repo_dir),
                plan_path=str(plan),
                copy_path=str(copy.path),
                copy_plan=str(copy.plan_path),
                branch=copy.branch,
                worker_thread_id=thread.id,
                report_channel_id=getattr(report_target, "id", channel.id),
                notify_user_id=notify_user_id,
                harness=harness,
                model=model,
                fallback_harness=fallback_harness,
                fallback_model=fallback_model,
                ask_goal=ask_goal,
                per_step_ai=per_step_ai,
                queued=queued,
                mode=mode if mode in MODES else "balanced",
                checkpoints=True,
            )
            self._store.save(record)
            plan_text = copy.plan_path.read_text(encoding="utf-8", errors="replace")
            groups = await self._groups_for(open_tasks(plan_text), open_task_contexts(plan_text))
            self._launch(record, thread, report_target)
            self._running[record.build_id].groups = groups  # set before the loop's first step
            with contextlib.suppress(discord.HTTPException):
                await report_target.send(
                    f"▶️ Started. Everything about this build happens in {thread.mention}: each "
                    "step, and any question for you (I'll ping you there). This channel only "
                    "gets the final result.",
                    embed=plan_card(
                        plan_text,
                        plan.name,
                        (
                            f"the best {harness + ' ' if harness else ''}AI for each step"
                            if per_step_ai
                            else harness
                        ),
                        model,
                        groups,
                        record.mode,
                    ),
                )
            return thread
        finally:
            self._starting.discard(starting_key)

    def _quiet(self, thread_id: int) -> None:
        """Worker threads get no start-fresh nudge and no reply-needed ping."""
        chat: Any = self.bot.cogs.get("ClaudeChatCog")
        nudger = getattr(chat, "context_nudger", None)
        if nudger is not None:
            nudger.skip_thread_ids.add(thread_id)
        dashboard = None
        with contextlib.suppress(Exception):
            dashboard = chat._get_dashboard()
        if dashboard is not None:
            dashboard.quiet_thread_ids.add(thread_id)

    def _launch(self, record: LoopRecord, thread: Any, report_target: Any) -> Any:
        """Run *record*'s loop in *thread*. Returns the report function."""
        chat = self._chat()
        work_dir, work_plan = Path(record.copy_path), Path(record.copy_plan)
        notify_user_id = record.notify_user_id or self._only_user()

        async def report(text: str) -> None:
            if not await self._may_post(thread, "a build report"):
                return
            ping = (
                f" <@{notify_user_id}>"
                if notify_user_id and text.startswith(_PING_PREFIXES)
                else ""
            )
            # Everything about the build is said in the build's own thread; the
            # starting channel only gets the start and the final result.
            with contextlib.suppress(discord.HTTPException):
                await thread.send(f"{text}{ping}")

        rounds = 0
        recaps: list[str] = []

        async def run_round(prompt: str) -> tuple[str | None, str | None]:
            nonlocal rounds
            rounds += 1
            now = await take_snapshot(work_dir, work_plan)
            boosted = holder[0].boosted if holder else None
            keep_strong = bool(boosted and boosted[0] == now.next_task)  # a stuck-step retry
            if holder and holder[0].per_step_ai and now.next_task and not keep_strong:
                await self._pick_step_ai(holder[0], now.next_task)
            if holder:
                holder[0].round_started = (time.monotonic(), await self._ai_label(holder[0]))
            seed = await thread.send(f"-# 🔁 Round {rounds} · next task: {now.next_task}")
            result: dict[str, str | None] = {}

            async def sink(text: str | None, error: str | None) -> None:
                result["text"], result["error"] = text, error

            await chat.run_fresh_turn(
                seed,
                thread,
                prompt,
                working_dir=str(work_dir),
                result_sink=sink,
                slot_kind="task",
                slot_build_id=record.build_id,
            )
            if not result:
                return None, "the session ended without a result"
            recap = _recap_line(result.get("text"))
            if recap:
                recaps.append(recap)
            if parse_status(result.get("text"))[0] == Status.DONE:
                # The bot's own check can take a while; say so, so it never looks stuck.
                with contextlib.suppress(discord.HTTPException):
                    await thread.send("-# 🔎 Checking the work, then I'll start the next step…")
            return result.get("text"), result.get("error")

        async def run_session(prompt: str, label: str) -> tuple[str | None, str | None]:
            seed = await thread.send(f"-# {label}")
            result: dict[str, str | None] = {}

            async def sink(text: str | None, error: str | None) -> None:
                result["text"], result["error"] = text, error

            await chat.run_fresh_turn(
                seed,
                thread,
                prompt,
                working_dir=str(work_dir),
                result_sink=sink,
                slot_kind="review",
                slot_build_id=record.build_id,
            )
            return result.get("text"), result.get("error") or (
                None if result else "the session ended without a result"
            )

        holder: list[_Running] = []

        async def ask(question: str) -> str | None:
            mention = f"<@{notify_user_id}> " if notify_user_id else ""
            with contextlib.suppress(discord.HTTPException):
                await thread.send(f"❓ {mention}{question}\n-# Just type your answer here.")
            if not holder:
                return await self.wait_for_reply(thread.id, timeout=ASK_TIMEOUT_SECONDS)
            self._queue_waiting(holder[0], f"waiting for your answer: {question[:150]}")
            reply, _woken = await self._wait_or_wake(holder[0], thread.id, ASK_TIMEOUT_SECONDS)
            holder[0].waiting_for_person = False
            self._queue_note(holder[0], "running")
            return reply  # None when a new plan closes this build

        real_plan = Path(record.plan_path)

        def read_real() -> str | None:
            try:
                return real_plan.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return None

        last_seen = [read_real()]

        async def pull_plan_changes() -> None:
            """The planning session edits the real plan; bring its open steps across."""
            if holder:
                await self._end_boost(holder[0])
            real_text = read_real()
            if real_text is None or real_text == last_seen[0]:
                return
            old_real, last_seen[0] = last_seen[0] or "", real_text
            copy_text = work_plan.read_text(encoding="utf-8", errors="replace")
            merged = merge_open_tasks(copy_text, old_real, real_text)
            if merged is None:
                return
            work_plan.write_text(merged, encoding="utf-8")
            await commit_all(work_dir, "gowork: plan changes from the planning session")
            with contextlib.suppress(discord.HTTPException):
                await thread.send("-# 📝 Picked up changes to the steps from the planning session.")

        async def on_limit(message: str) -> bool:
            return await self._limit_hit(holder[0], message) if holder else False

        loop = TaskLoop(
            plan_path=work_plan,
            repo_dir=work_dir,
            run_round=run_round,
            ask=ask,
            report=report,
            on_limit=on_limit,
            before_round=pull_plan_changes,
            next_group=lambda steps: self._next_group(holder[0], steps),
            on_result=lambda step, result, detail: self._record(holder[0], step, result, detail),
            review=lambda step, base: self._review_step(holder[0], step, base),
            run_group=lambda steps: self._run_group(holder[0], steps),
            max_parallel=parallel_limit,
            friction_path=self._store.path.with_name("gowork-friction.jsonl"),
            manifest_worker=lambda task: self._run_manifest_task(holder[0], task),
            after_manifest_result=lambda result: self._after_manifest_result(holder[0], result),
            reconcile=lambda state: self._reconcile_interrupted(holder[0], state),
            state_path=self._store.path.with_name("builds") / f"{record.build_id}.json",
            build_id=record.build_id,
            plan_roots=self._plan_roots(Path(record.repo_dir)),
        )
        repo_dir = Path(record.repo_dir)
        copy = WorkCopy(
            source_repo=repo_dir, path=work_dir, branch=record.branch, plan_path=work_plan
        )
        running = _Running(
            loop,
            repo_dir,
            thread.id,
            record.report_channel_id,
            build_id=record.build_id,
            copy=copy,
            resume_wait=record if record.waiting_status else None,
            thread=thread,
            report_target=report_target,
            report=report,
            notify_user_id=notify_user_id,
            recaps=recaps,
            run_session=run_session,
            ask_goal=record.ask_goal,
            per_step_ai=record.per_step_ai,
            queued=record.queued,
            mode=record.mode,
            fallback=(
                (record.fallback_harness, record.fallback_model)
                if record.fallback_harness
                else None
            ),
        )
        holder.append(running)
        self._running[record.build_id] = running
        self._quiet(thread.id)
        running.task = asyncio.create_task(self._drive(running, report))
        return report

    async def resume_all(self) -> int:
        """Pick up every build that was running when the bot stopped."""
        resumed = 0
        self._store.migrate()
        for record in self._store.all():
            repo_dir = Path(record.repo_dir)
            if record.build_id in self._running:
                continue
            session = await self._chat().repo.get(record.worker_thread_id)
            loop_closed = (
                session is not None
                and session.is_closed
                and session.close_authority == CloseAuthority.WORKFLOW_CLOSE_ON_DONE.value
            )
            if session is not None and session.is_closed and not loop_closed:
                logger.info("gowork: not resuming explicitly closed build %s", record.build_id)
                self._store.remove(record.build_id)
                continue
            thread: Any = self.bot.get_channel(record.worker_thread_id)
            if thread is None:
                try:
                    thread = await self.bot.fetch_channel(record.worker_thread_id)
                except discord.NotFound:
                    # Deleted by a person or by Discord: a closed session. Dropped
                    # without a word anywhere — a restart never posts on its own.
                    logger.info("gowork: dropping build %s: its thread is gone", record.build_id)
                    self._store.remove(record.build_id)
                    continue
                except Exception:
                    thread = None
            if thread_is_archived(thread) and not loop_closed:
                # Archived by a person, or by Discord's sweep, and not by the loop
                # itself: whoever put it away closed the session. A finished build
                # the loop put away (workflow close) still resumes its wait below.
                logger.info(
                    "gowork: dropping build %s: its thread was put away outside the build",
                    record.build_id,
                )
                self._store.remove(record.build_id)
                continue
            if thread is None or not Path(record.copy_plan).is_file():
                logger.warning("gowork: can't resume %s (thread or copy gone)", repo_dir)
                self._store.remove(record.build_id)
                if Path(record.copy_plan).is_file():
                    await self._tell_orphaned(record)
                continue
            report_target: Any = (
                self.bot.get_channel(record.report_channel_id)
                or getattr(thread, "parent", None)
                or thread
            )
            snap = await take_snapshot(Path(record.copy_path), Path(record.copy_plan))
            total = snap.checked + snap.unchecked
            if record.waiting_status is not None and record.waiting_status not in _STATUS_VALUES:
                # An unreadable saved wait is ambiguous, not a reason to crash or forget.
                record = self._restore_legacy_wait(
                    record,
                    finished=False,
                    detail=(
                        "The bot restarted and couldn't read what this build was waiting "
                        "for. Say **keep going** to carry on."
                    ),
                )
            elif not record.checkpoints and record.waiting_status is None:
                finished = snap.unchecked == 0
                # A manifest build's ledger is evidence of what each task was doing
                # (T17 reconciles it); a plain plan has none, so it waits.
                evidenced = has_manifest(
                    Path(record.copy_plan).read_text(encoding="utf-8", errors="replace")
                )
                if finished or not evidenced:
                    record = self._restore_legacy_wait(record, finished=finished)
            report = self._launch(record, thread, report_target)
            if record.waiting_status == Status.COMPLETE.value:
                await report(
                    "🔁 Back after a restart: this build is finished and waiting for your "
                    "**looks good** (its checks were not run again)."
                )
            else:
                await report(
                    f"🔁 Resuming after a restart: Task {min(snap.checked + 1, total)} of {total}"
                )
            resumed += 1
            running = self._running.get(record.build_id)
            if running is not None and has_manifest(
                Path(record.copy_plan).read_text(encoding="utf-8", errors="replace")
            ):
                with contextlib.suppress(Exception):
                    await self.retry_archives(running)
                with contextlib.suppress(Exception):
                    await self.repost_blockers(running)
        return resumed

    def _restore_legacy_wait(
        self, record: LoopRecord, *, finished: bool, detail: str | None = None
    ) -> LoopRecord:
        """A record from before saved waits: wait for the person, spend nothing (4.3).

        It may have been waiting for a verdict or an answer when it was stored, so
        resuming it could repeat paid checks or a step the person had paused. A
        finished plan waits for its verdict without rerunning the checks; an
        unfinished plain-plan build is parked until the person says to carry on.
        """
        if finished:
            status, detail = Status.COMPLETE.value, "restored after a restart"
        else:
            status = Status.PAUSE.value
            detail = detail or (
                "The bot restarted and this build's saved state predates checkpoints, "
                "so I'm not sure it was meant to be running. Say **keep going** to "
                "carry on."
            )
        logger.info("gowork: legacy build %s restored as waiting (%s)", record.build_id, status)
        restored = replace(record, waiting_status=status, waiting_detail=detail, checkpoints=True)
        self._store.save(restored)
        return restored

    async def _tell_orphaned(self, record: LoopRecord) -> None:
        """The build's thread is gone but its copy isn't: say where the finished work is."""
        checked, unchecked = count_tasks(
            Path(record.copy_plan).read_text(encoding="utf-8", errors="replace")
        )
        report: Any = self.bot.get_channel(record.report_channel_id)
        if report is None:
            with contextlib.suppress(Exception):
                report = await self.bot.fetch_channel(record.report_channel_id)
        if report is None or not await self._may_post(report, "the orphaned-build note"):
            return
        with contextlib.suppress(discord.HTTPException):
            await report.send(
                f"⚠️ The thread for the `{Path(record.plan_path).name}` build is gone, so I "
                f"stopped it. Its {checked} finished step{'s' if checked != 1 else ''} "
                f"({unchecked} not done) are safe on branch `{record.branch}`, and nothing "
                "was added to your project. Ask me to add them or throw them away."
            )

    async def cog_load(self) -> None:
        async def resume_when_ready() -> None:
            with contextlib.suppress(Exception):
                await self.bot.wait_until_ready()
                await self.resume_all()
                await self._advance_queue()
            while True:  # the morning summary
                await asyncio.sleep(300)
                with contextlib.suppress(Exception):
                    await self._maybe_morning_summary(datetime.datetime.now())

        self._resume_task = asyncio.create_task(resume_when_ready())
        # Adaptive capacity (T10): re-measure the host regularly; a no-op when an
        # explicit session limit is configured.
        self._capacity_task = asyncio.create_task(
            run_capacity_ticks(CAPACITY_TICK_SECONDS), name="gowork-capacity"
        )

    async def cog_unload(self) -> None:
        tasks = [
            t
            for t in (getattr(self, "_capacity_task", None), getattr(self, "_resume_task", None))
            if t
        ]
        # Running builds must not be left for asyncio.run's cancel-everything
        # teardown: on Python 3.12 that can cancel a build mid-subprocess-spawn
        # and hang the shutdown. Stop each one here, where the cancellation is
        # delivered alone and the record is kept for startup resume.
        for running in list(self._running.values()):
            running.auto_finish = True
            running.loop.request_stop()
            if running.wake is None:
                running.wake = asyncio.Event()
            running.wake.set()
            if running.task is not None:
                tasks.append(running.task)
        for task in tasks:
            task.cancel()
        if tasks:
            # Bounded: a task stuck in a stubborn subprocess teardown must not
            # stop the rest of the shutdown.
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(
                    asyncio.gather(*tasks, return_exceptions=True),
                    UNLOAD_TIMEOUT_SECONDS,
                )

    async def _drive(self, running: _Running, report: Any) -> LoopOutcome:
        try:
            checkpoint = running.resume_wait
            running.resume_wait = None
            if checkpoint is not None:
                if checkpoint.waiting_status == Status.COMPLETE.value:
                    outcome = LoopOutcome(Status.COMPLETE, checkpoint.waiting_detail)
                    decision = await self._wait_verdict(
                        running, checkpoint.waiting_fails, checkpoint.waiting_proposed
                    )
                    ended = decision != "fix"
                else:
                    outcome = LoopOutcome(
                        Status(checkpoint.waiting_status), checkpoint.waiting_detail
                    )
                    ended = await self._park(running, outcome) == "gone"
                if ended:
                    self._store.remove(running.build_id)
                    return outcome
            while True:
                outcome = await running.loop.run()
                if outcome.status == Status.COMPLETE:
                    if await self._wrap_up(running) == "fix":
                        continue
                    break
                # Stuck, paused or stopped: the build waits instead of being
                # forgotten, so "keep going" picks up where it left off.
                handled, outcome = await self._unstick(running, outcome)
                if handled:
                    continue
                if await self._park(running, outcome) == "gone":
                    break
            self._store.remove(running.build_id)
            return outcome
        except asyncio.CancelledError:
            # Bot shutting down: keep the record so startup resumes this build.
            raise
        except (WorkCopyError, FileNotFoundError, NotADirectoryError):
            # The build's copy was deleted while it worked: stop, don't crash.
            logger.info("gowork: the copy of %s is gone; stopping", running.repo_dir)
            self._store.remove(running.build_id)
            with contextlib.suppress(Exception):
                await running.report_target.send(
                    f"⚠️ {running.repo_dir.name}'s build copy is gone from this computer, so I "
                    "stopped it. Nothing was added to your project."
                )
            return LoopOutcome(Status.NONE, "the build's copy is gone")
        except discord.NotFound:
            # The worker thread was deleted: end here, keeping the finished steps.
            logger.info("gowork: worker thread gone for %s, wrapping up", running.repo_dir)
            running.auto_finish = True
            with contextlib.suppress(Exception):
                await self._finish_early(running)
            self._store.remove(running.build_id)
            return LoopOutcome(Status.NONE, "worker thread deleted")
        except Exception as exc:
            logger.exception("task loop crashed in %s", running.repo_dir)
            self._store.remove(running.build_id)
            with contextlib.suppress(Exception):
                await running.report_target.send(f"💥 The build crashed: {exc}")
            raise
        finally:
            self._running.pop(running.build_id, None)
            if running.queued:
                asyncio.get_running_loop().create_task(self._advance_queue())

    async def _interview_ai(self, prompt: str, cwd: Path, *, research: bool = False) -> str | None:
        """One goal-interview turn: a mid-level Claude reading the build's copy.

        A one-shot CLI call, not a thread session, so the planning thread's own
        session is never touched. None when Claude isn't available.
        """
        command = shutil.which("claude")
        if command is None:
            return None
        runner: Any = getattr(self._chat(), "runner", None)
        # The interview reads the build's copy (the plan, the log, `git log`), so it
        # keeps its tools; it must not keep the bot's credentials (E2).
        env = _helper_env(runner)
        try:
            proc = await asyncio.create_subprocess_exec(
                command,
                "-p",
                "--model",
                "sonnet",
                # The build interview may look up the best-proven way to build it.
                # Web pages can carry instructions, so that run can never edit files
                # or run commands, whatever the machine's permission mode says.
                *(
                    [
                        "--allowedTools",
                        "WebSearch,WebFetch",
                        "--disallowedTools",
                        "Bash,Edit,Write,NotebookEdit",
                    ]
                    if research
                    else []
                ),
                "--",
                prompt,
                cwd=str(cwd),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )
            try:
                limit = INTERVIEW_TIMEOUT_SECONDS * (2 if research else 1)
                out, _err = await asyncio.wait_for(proc.communicate(), limit)
            except TimeoutError:
                proc.kill()
                await proc.communicate()
                return None
        except Exception:
            logger.warning("gowork: the goal interview couldn't run", exc_info=True)
            return None
        return out.decode(errors="replace").strip() if proc.returncode == 0 else None

    async def _goal_interview_first(
        self, copy: WorkCopy, report_to: Any, notify_user_id: int | None
    ) -> None:
        """A plan with no goal: agree one in the planning thread before the build starts.

        Each round is a fresh one-shot AI that asks one lettered question; the answers
        so far travel in the prompt. The approved lines are written into the build's
        plan by the bot. No answer, or no AI: the build starts without a goal.
        """
        plan = copy.plan_path

        def goal_now() -> str | None:
            return plan_goal(plan.read_text(encoding="utf-8", errors="replace"))[0]

        if goal_now():
            return
        progress = plan.with_name(f"{plan.stem}.progress.md")
        channel_id = getattr(report_to, "id", 0)
        mention = f"<@{notify_user_id}> " if notify_user_id else ""
        history: list[tuple[str, str]] = []
        nudged = False
        with contextlib.suppress(discord.HTTPException):
            await report_to.send("-# 🎯 Before the build starts, let's agree its goal…")
        for _ in range(GOAL_INTERVIEW_ROUNDS):
            text = await self._interview_ai(
                goal_interview_prompt(plan, progress, history), copy.path
            )
            if not text:
                return
            status, detail = parse_status(text)
            goal, done = plan_goal(text)
            if status == Status.DONE and goal:
                lines = plan.read_text(encoding="utf-8").splitlines(keepends=True)
                at = 1 if lines and lines[0].startswith("#") else 0
                lines[at:at] = [f"Goal: {goal}\n", f"Done when: {done or '—'}\n"]
                plan.write_text("".join(lines), encoding="utf-8")
                await commit_all(copy.path, "gowork: the build's goal")
                with contextlib.suppress(discord.HTTPException):
                    await report_to.send(
                        f"🎯 **Goal:** {goal}\n**Done when:** {done or '—'}\n-# Starting the build."
                    )
                return
            if status != Status.ASK or not detail:
                if nudged:
                    return  # the interview didn't work out; build without a goal
                nudged = True
                history.append(
                    (
                        "(your last reply didn't end with an ASK line)",
                        "Ask your question now, with lettered choices, and end with `ASK: …`.",
                    )
                )
                continue
            question = text[: text.rfind("ASK:")].strip()
            body = f"{question}\n\n**{detail}**" if question else f"**{detail}**"
            with contextlib.suppress(discord.HTTPException):
                await report_to.send(f"{mention}{body}"[:1900])
            reply = await self.wait_for_reply(channel_id, timeout=ASK_TIMEOUT_SECONDS)
            if reply is None:
                return
            history.append((detail, reply))

    async def _plan_interview(
        self, channel: Any, project: Path, idea: str, notify_user_id: int | None
    ) -> Path | None:
        """/build: interview the person until a plan is approved, then save it.

        Each round is a fresh one-shot AI (like the goal interview) that reads the
        project and asks one lettered question; the conversation travels in the
        prompt. The approved plan goes to ``docs/plans/`` in the project, untracked:
        the build copies it into its own work copy. None when the person stops,
        stops answering, or the AI can't produce a plan.
        """
        channel_id = getattr(channel, "id", 0)
        mention = f"<@{notify_user_id}> " if notify_user_id else ""
        history: list[tuple[str, str]] = []
        nudged = False
        for _ in range(PLAN_INTERVIEW_ROUNDS):
            text = await self._interview_ai(
                plan_interview_prompt(project, idea, history), project, research=True
            )
            if not text:
                with contextlib.suppress(discord.HTTPException):
                    await channel.send("-# ⚠️ The interviewer AI didn't answer; no plan yet.")
                return None
            plan_text = parse_interview_plan(text)
            if plan_text is not None:
                plans_dir = project / "docs" / "plans"
                plans_dir.mkdir(parents=True, exist_ok=True)
                today = datetime.date.today().isoformat()
                path = plans_dir / interview_plan_filename(plan_text, today)
                if path.exists():
                    path = path.with_name(f"{path.stem}-{len(history)}{path.suffix}")
                path.write_text(plan_text, encoding="utf-8")
                _done, todo = count_tasks(plan_text)
                with contextlib.suppress(discord.HTTPException):
                    await channel.send(
                        f"📋 Plan saved: `{path.relative_to(project)}` · {todo} steps."
                    )
                return path
            status, detail = parse_status(text)
            if status != Status.ASK or not detail:
                if nudged:
                    with contextlib.suppress(discord.HTTPException):
                        await channel.send("-# ⚠️ The interview got stuck; no plan yet.")
                    return None
                nudged = True
                history.append(
                    (
                        "(your last reply had neither an ASK line nor a PLAN-START plan)",
                        "Ask your next question with lettered choices and end with `ASK: …`, "
                        "or give the approved plan.",
                    )
                )
                continue
            question = text[: text.rfind("ASK:")].strip()
            body = f"{question}\n\n**{detail}**" if question else f"**{detail}**"
            chunks = _chunks(f"{mention}{body}".splitlines())
            for chunk in chunks:
                with contextlib.suppress(discord.HTTPException):
                    await channel.send(chunk)
            reply = await self.wait_for_reply(channel_id, timeout=ASK_TIMEOUT_SECONDS)
            if reply is None:
                return None
            if _STOP_INTERVIEW_RE.match(reply):
                with contextlib.suppress(discord.HTTPException):
                    await channel.send("-# Okay, stopped. No plan was saved.")
                return None
            # The next round is a fresh AI: it needs the draft it showed, not just the
            # question line, to write the same plan on approval.
            history.append((body[:3000], reply))
        with contextlib.suppress(discord.HTTPException):
            await channel.send("-# ⚠️ That took too many rounds; no plan was saved.")
        return None

    async def _missing_steps(self, running: _Running, fails: list[str]) -> list[str]:
        """When the goal's done test failed, ask a fresh session which steps are missing."""
        assert running.copy is not None
        why = next((f for f in fails if f.lower().startswith("the goal is met")), None)
        if why is None or running.run_session is None:
            return []
        try:
            text, _error = await running.run_session(
                missing_steps_prompt(running.copy.plan_path, why),
                "🎯 The goal isn't met yet; working out what's missing…",
            )
        except Exception:
            logger.warning("gowork: couldn't work out the missing steps", exc_info=True)
            return []
        return parse_new_steps(text)[:5]

    async def _wrap_up(self, running: _Running) -> str | None:
        """The ending: the bot checks the work itself, posts one card, waits for a verdict.

        Nothing to open: the card says what got done and what passed. "looks good"
        adds the work to the project on this computer (never GitHub); "fix" turns
        failed checks into a fix step. Anything else is a normal chat in the thread,
        working on the build's copy. Returns "kept" or "fix".
        """
        assert running.copy is not None
        if not running.copy.path.exists():
            with contextlib.suppress(discord.HTTPException):
                await running.report_target.send(
                    f"⚠️ {running.repo_dir.name}'s build copy is gone from this computer, so I "
                    "stopped it. Nothing was added to your project."
                )
            return "kept"
        # The card and the "looks good?" wait live in the build's own thread; the
        # starting channel only gets a pointer, and the result once the thread is gone.
        target, here = running.report_target, running.thread
        plan_text = running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
        checked, _ = count_tasks(plan_text)
        mention = f" <@{running.notify_user_id}>" if running.notify_user_id else ""

        results = await self._check_it_myself(running, plan_text)
        fails = [what for kind, what in results if kind == "fail"]
        proposed = await self._missing_steps(running, fails)
        auto_rounds = 0 if running.mode == "cheap" else GOAL_AUTO_ROUNDS
        if proposed and running.goal_rounds < auto_rounds:
            # Drew's pick: add the missing steps and keep going, a few rounds at most.
            running.goal_rounds += 1
            append_tasks(running.copy.plan_path, proposed)
            await commit_all(running.copy.path, "gowork: steps toward the goal")
            with contextlib.suppress(discord.HTTPException):
                await here.send(
                    f"🎯 The goal isn't met yet, so I'm adding {len(proposed)} "
                    f"step{'s' if len(proposed) != 1 else ''} and keeping going "
                    f"(round {running.goal_rounds} of {GOAL_AUTO_ROUNDS}):\n"
                    + "\n".join(f"• {short_label(p)}" for p in proposed)
                )
            return "fix"
        lessons = await self._lessons(running)
        friction = running.loop.friction_lines()
        if lessons or friction:
            progress = running.copy.plan_path.with_name(
                f"{running.copy.plan_path.stem}.progress.md"
            )
            with progress.open("a", encoding="utf-8") as fh:
                if lessons:
                    fh.write("\n## Next time (from how this build went)\n")
                    fh.writelines(f"- {b}\n" for b in lessons)
                if friction:
                    # T25: counted from this build's own records — a note in the plan's
                    # progress file, never an edit to anyone's planning instructions.
                    fh.write("\n## What slowed this build down\n")
                    fh.writelines(f"- {line}\n" for line in friction)
            await commit_all(running.copy.path, "gowork: what to do differently next time")
        with contextlib.suppress(discord.HTTPException):
            await here.send(
                "-# 🏁 Finished. The card and the **looks good** question are back in the "
                "thread you started this from; ask me anything here."
            )
        summary = running.loop.manifest_summary()
        with contextlib.suppress(discord.HTTPException):
            if summary is not None:
                # A manifest build's card comes from its ledger (T22): what got done,
                # what it delivers, how it was checked, what is worth knowing.
                await target.send(
                    f"🏁 **{running.repo_dir.name} is finished**{mention}\n{summary}"[:1900],
                    embed=finished_card(
                        running.repo_dir.name, checked, [], results, proposed, lessons
                    ),
                )
            else:
                await target.send(
                    f"🏁 **{running.repo_dir.name} is finished**{mention}",
                    embed=finished_card(
                        running.repo_dir.name,
                        checked,
                        running.recaps or [],
                        results,
                        proposed,
                        lessons,
                    ),
                )
        await self._archive_finished_worker_thread(running)
        if summary is not None:
            # Worker threads settled outside the after-result hook (work salvaged by a
            # restart, T17) are still open: archive them now, never delete (T14).
            with contextlib.suppress(Exception):
                await self.retry_archives(running)

        if summary is not None and not fails and not proposed:
            # T24: a manifest build whose own checks passed does not wait for
            # "looks good" — it lands in the project now, or says exactly why not.
            outcome = await self._auto_integrate(running, target, mention)
            if outcome is not None:
                return outcome

        return await self._wait_verdict(running, fails, proposed)

    def _save_wait(
        self,
        running: _Running,
        status: str | None,
        detail: str = "",
        *,
        fails: list[str] | None = None,
        proposed: list[str] | None = None,
    ) -> None:
        record = self._store.get(running.build_id)
        if record is not None:
            self._store.save(
                replace(
                    record,
                    waiting_status=status,
                    waiting_detail=detail,
                    waiting_fails=list(fails or ()),
                    waiting_proposed=list(proposed or ()),
                )
            )

    async def _wait_verdict(self, running: _Running, fails: list[str], proposed: list[str]) -> str:
        """Wait on the saved result; restarting does not repeat its checks or AI turns."""
        assert running.copy is not None
        target, report = running.report_target, running.report
        mention = f" <@{running.notify_user_id}>" if running.notify_user_id else ""
        self._save_wait(running, Status.COMPLETE.value, fails=fails, proposed=proposed)

        def is_verdict(text: str) -> bool:
            """Keep, throw away or a bare "fix". Anything else is a normal chat."""
            return (
                is_looks_good(text)
                or parked_choice(text) in ("throw", "finish")
                or clear_reply(text) in _FIX_WORDS
                or clear_reply(text) in _TAKE_BUILD_WORDS
                or (bool(proposed) and clear_reply(text) in _ADD_WORDS)
            )

        running.finished = True
        self._queue_waiting(
            running,
            "finished — waiting for your **looks good**"
            + (" (the goal isn't met yet)" if proposed else ""),
        )
        running.in_review = True
        tried_keep = False
        try:
            while True:
                try:
                    reply, woken = await self._wait_or_wake(
                        running,
                        [running.report_channel_id, running.worker_thread_id],
                        VERDICT_REMIND_SECONDS,
                        is_verdict,
                    )
                except PickDeclinedError:
                    continue  # a normal chat message; the chat answers it in this thread
                if woken:
                    reply = "looks good"  # a new plan was started: keep this finished one
                    if tried_keep:
                        # It already failed once and nobody is watching this build any
                        # more: stop here instead of trying again and again.
                        with contextlib.suppress(discord.HTTPException):
                            await target.send(
                                f"⚠️ {running.repo_dir.name}'s work still doesn't combine with "
                                f"your project. It's safe on branch `{running.copy.branch}`; "
                                "sort the clash out, then ask me to add it."
                            )
                        return "kept"
                if reply is None:
                    if await self._may_post(target, "the looks-good reminder"):
                        with contextlib.suppress(discord.HTTPException):
                            await target.send(
                                f"⏰ Still waiting: {running.repo_dir.name} is finished. Type "
                                f"**looks good** to keep it, or ask me in its thread.{mention}"
                            )
                    continue
                verdict = parked_choice(reply)
                if verdict == "throw":
                    await remove_work_copy(running.copy)
                    await self._remove_project_copies(running)
                    with contextlib.suppress(discord.HTTPException):
                        await target.send("🗑️ Thrown away. Your real project was never touched.")
                    self._queue_note(running, "thrown away 🗑️")
                    with contextlib.suppress(Exception):
                        await running.thread.delete()
                    return "kept"
                if proposed and clear_reply(reply) in _ADD_WORDS:
                    append_tasks(running.copy.plan_path, proposed)
                    await commit_all(running.copy.path, "gowork: steps toward the goal")
                    await self._back_to_work(running)
                    await report(f"🎯 Added {len(proposed)} steps toward the goal. Keeping going.")
                    return "fix"
                if clear_reply(reply) in _FIX_WORDS:
                    what = (
                        "make these checks pass: " + "; ".join(fails)
                        if fails
                        else "fix what the last checks found"
                    )
                    append_fix_task(running.copy.plan_path, what)
                    await commit_all(running.copy.path, f"gowork: fix requested: {what[:60]}")
                    await self._back_to_work(running)
                    await report(f"🔧 Got it, fixing: “{what[:200]}”")
                    return "fix"
                # Changes made while chatting after the build are part of the build.
                await commit_all(running.copy.path, "gowork: changes from the chat afterwards")
                tried_keep = True
                take_build = clear_reply(reply) in _TAKE_BUILD_WORDS
                ok, message = await self._keep_build(running, prefer_build=take_build)
                if not ok:
                    with contextlib.suppress(discord.HTTPException):
                        await target.send(
                            f"⚠️ I couldn't keep it yet: {message}. Your build is safe on branch "
                            f"`{running.copy.branch}`. Type **use the build's version** to keep "
                            "it anyway (the build wins where they clash), or sort the clash out "
                            "and type **looks good** again."
                        )
                    continue
                self._queue_note(running, "kept in your project ✅")
                with contextlib.suppress(discord.HTTPException):
                    await target.send(f"✅ Kept: {message}. The worker conversation is preserved.")
                await self._close_build_threads(running)
                return "kept"
        finally:
            running.in_review = False

    async def _archive_finished_worker_thread(self, running: _Running) -> None:
        """Put the build's thread away once its card is out: row closed, thread archived.

        The same close a finished worker gets (workflow authority: archived, never
        locked or deleted), so the row and the thread agree. Archiving without the
        close made a ghost — a session that read open for a thread nobody could
        see — which the Discord sweep then closed as Discord's own doing, and the
        next restart dropped the build's "looks good" wait with it. The card and
        that wait stay where they are; "fix" brings the thread back through
        `_back_to_work`, and the close on "looks good" repeats harmlessly.
        """
        if not await self._close_worker_thread(running.thread):
            logger.info(
                "gowork: the finished build's thread %s is not put away yet",
                running.worker_thread_id,
            )

    def _note_landed(self, running: _Running, thread_id: int) -> None:
        record = self._store.get(running.build_id)
        if record is not None and thread_id not in record.landed_workers:
            self._store.save(replace(record, landed_workers=[*record.landed_workers, thread_id]))

    async def _close_build_threads(self, running: _Running) -> None:
        """The build was kept: close its landed legacy workers, then its own thread."""
        record = self._store.get(running.build_id)
        for thread_id in record.landed_workers if record is not None else ():
            await self._close_worker_thread(self.bot.get_channel(thread_id) or thread_id)
        await self._close_worker_thread(running.thread)

    async def _close_worker_thread(self, thread: Any) -> bool:
        """Close the stored session and archive its thread; True once both are done.

        Uses the shared lifecycle service, so a failed archive stays pending in the
        session store and startup reconciliation retries it even after this build's
        loop record is gone. Workflow closes archive without locking or deleting.
        Failures are logged, never raised: the build's own result is already kept.
        """
        thread_id = thread if isinstance(thread, int) else thread.id
        try:
            outcome = await self._lifecycle().close(
                thread_id, CloseAuthorization.from_workflow("gowork", close_on_done=True)
            )
            if outcome.state is not CloseState.NO_SESSION and (
                outcome.record is None or not outcome.record.is_closed
            ):
                logger.info("gowork: worker %s is not closed yet; retry later", thread_id)
                return False
            # Only a stored closure gives up the spoken tag.
            tagger = VoiceTagger(self.bot, getattr(self._chat(), "_settings_repo", None))
            async with tagger.lock:
                await tagger.exclude_thread(thread_id)
            if outcome.record is None:  # a legacy thread with no session row to close
                if isinstance(thread, int):
                    return False
                await thread.edit(archived=True)
                return True
            if (
                not isinstance(thread, int)
                and not outcome.archived
                and not outcome.record.archive_pending
                and getattr(thread, "archived", None) is False
            ):
                # Closed once already, then brought back into view by a later post:
                # a question typed in the finished build's thread un-archives it
                # while the row stays closed. The row cannot tell, so Discord is
                # asked — its own word only — and the thread is put away again. A
                # refusal is not worth keeping the worker owed for: the row is
                # closed, and Discord archived the thread once already.
                with contextlib.suppress(discord.HTTPException):
                    await thread.edit(archived=True)
        except Exception:
            logger.warning("gowork: closing worker %s failed; will retry", thread_id, exc_info=True)
            return False
        return not outcome.record.archive_pending

    def _lifecycle(self) -> SessionLifecycleService:
        """The chat cog's lifecycle service, or one built on the same stores."""
        chat = self._chat()
        lifecycle = getattr(chat, "lifecycle", None)
        if isinstance(lifecycle, SessionLifecycleService):
            return lifecycle
        return build_lifecycle_service(self.bot, chat, chat.repo)

    async def _reopen_worker_thread(self, thread_id: int) -> None:
        """Bring a put-away build thread back (row open, thread unarchived) before it is used.

        The same reopen a person's message gets: the stored session id and backend
        come with it, so the build's memory is intact. Nothing to reopen is fine (no
        row, or already open); a failure is logged, and the next round's own post
        brings the thread back on Discord's side regardless.
        """
        try:
            await self._lifecycle().reopen(thread_id)
        except Exception:
            logger.warning(
                "gowork: reopening the build's thread %s failed", thread_id, exc_info=True
            )

    async def _park(self, running: _Running, outcome: LoopOutcome) -> str:
        """A build that stopped short waits for the person. Returns "again" or "gone"."""
        assert running.copy is not None
        target = running.report_target
        mention = f" <@{running.notify_user_id}>" if running.notify_user_id else ""
        if running.auto_finish:
            return await self._finish_early(running)
        why = {
            Status.STUCK: f"🛑 **I'm stuck.** {outcome.detail}",
            Status.ASK: f"⏸️ **Paused, waiting for your answer:** {outcome.detail}",
            Status.PAUSE: f"⏸️ **Paused.** {outcome.detail}",
        }.get(outcome.status, "⏹️ **Stopped.**")
        ask = (
            f"{why}\nNothing is lost: the finished steps are kept.\n"
            "Just tell me what you want in your own words and I'll carry on from there. "
            "Or type **close** to keep what's done and end here, or **throw it away** "
            f"to delete this build.{mention}"
        )
        with contextlib.suppress(discord.HTTPException):
            await running.thread.send(ask[:1900])
        self._save_wait(running, outcome.status.value, outcome.detail)
        self._queue_waiting(running, why.splitlines()[0].replace("**", "")[:200])
        running.parked = True
        try:
            reply = await self._wait_parked(running, ask)
        finally:
            running.parked = False
        self._save_wait(running, None)
        running.waiting_for_person = False
        if reply is None:  # a new plan was started in this project
            return await self._finish_early(running)
        choice = parked_choice(reply)
        if choice == "throw":
            await remove_work_copy(running.copy)
            await self._remove_project_copies(running)
            with contextlib.suppress(discord.HTTPException):
                await target.send(
                    "🗑️ Thrown away. Your real project was never touched, "
                    "and I deleted the worker thread."
                )
            with contextlib.suppress(Exception):
                await running.thread.delete()
            return "gone"
        if choice == "finish":
            return await self._finish_early(running)
        if choice == "skip":
            skip_task(running.copy.plan_path)
            await commit_all(running.copy.path, "gowork: step skipped")
            await running.report("⏭️ Skipped that step, moving on.")
        else:
            if outcome.status == Status.ASK:
                running.loop.add_note(f"Answer to your question ({outcome.detail}): {reply}")
            elif reply.strip().lower().rstrip(".!") not in {"keep going", "try again", "go"}:
                running.loop.add_note(reply)
            await running.report("▶️ Keeping going.")
        running.loop.resume()
        return "again"

    async def _wait_or_wake(
        self,
        running: _Running,
        channel_id: int | list[int],
        timeout: float,
        accept: Any = None,
        accepts: dict[int, Any] | None = None,
    ) -> tuple[str | None, bool]:
        """Wait for a typed reply, or give way when a new plan closes this build.

        Several channels may be watched at once (the finished card is in the planning
        thread, but an answer in the build's own thread counts too).
        Returns (reply, woken). ``woken`` is True when a plan switch interrupted.
        """
        if running.wake is None:
            running.wake = asyncio.Event()
        if running.auto_finish:
            return None, True
        ids = [channel_id] if isinstance(channel_id, int) else list(dict.fromkeys(channel_id))
        reply_tasks = [
            asyncio.ensure_future(
                self.wait_for_reply(
                    cid,
                    timeout=timeout,
                    accept=(accepts or {}).get(cid, accept),
                    release=False,  # a build's question waits; other talk goes to the chat
                )
            )
            for cid in ids
        ]
        wake_task = asyncio.ensure_future(running.wake.wait())
        done, _pending = await asyncio.wait(
            {*reply_tasks, wake_task}, return_when=asyncio.FIRST_COMPLETED
        )
        wake_task.cancel()
        answered = [t for t in reply_tasks if t in done]
        for task in reply_tasks:
            if task not in answered:
                task.cancel()
        if not answered:
            return None, True
        first = answered[0]
        for other in answered[1:]:
            with contextlib.suppress(Exception):
                other.result()  # the same reply can't arrive twice; drop any second
        return first.result(), False

    async def _wait_parked(self, running: _Running, ask: str) -> str | None:
        """Wait for keep going / skip / wrap up / throw it away.

        The question is in the build's own thread, but an answer typed where the build
        was started counts too: a word that isn't a choice is a hint, and means keep
        going. Returns None when a new plan in this project closes the build.
        """
        running.wake = running.wake or asyncio.Event()
        running.in_review = True

        def channel_accepts(text: str) -> bool:
            # In the build's thread anything is for the build; where it was planned,
            # only a real choice is (the rest is normal chat). While questions are open
            # (T21), "retry"/"skip" must be replies to one question, so only ending
            # the build counts here.
            choice = parked_choice(text)
            if self._blockers.unresolved(build_id=running.build_id):
                return choice in ("throw", "finish")
            return choice is not None

        try:
            while not running.auto_finish:
                try:
                    reply, woken = await self._wait_or_wake(
                        running,
                        [running.worker_thread_id, running.report_channel_id],
                        VERDICT_REMIND_SECONDS,
                        accepts={running.report_channel_id: channel_accepts},
                    )
                except PickDeclinedError:
                    continue  # the chat answers it; still waiting
                if woken:
                    break
                if reply is not None:
                    return reply
                if await self._may_post(running.thread, "the still-waiting reminder"):
                    with contextlib.suppress(discord.HTTPException):
                        await running.thread.send(
                            f"⏰ Still waiting on {running.repo_dir.name}.\n{ask}"[:1900]
                        )
            return None
        finally:
            running.in_review = False

    async def _auto_integrate(self, running: _Running, target: Any, mention: str) -> str | None:
        """Integrate a verified manifest build without a looks-good gate (T24).

        Returns "kept" when it landed; None when it could not (the caller then waits
        for the person as before, with the reason already posted). Idempotent: a build
        the ledger says was integrated is never integrated, reposted or reopened again.
        """
        assert running.copy is not None
        try:
            state = self._build_state(running)
        except Exception:
            return None
        if state.integrated_commit:
            await self._close_build_threads(running)
            return "kept"
        ok, message = await self._keep_build(running)
        if not ok:
            with contextlib.suppress(discord.HTTPException):
                await target.send(
                    f"⚠️ I couldn't add {running.repo_dir.name} to your project yet: {message}\n"
                    f"The build is safe on branch `{running.copy.branch}`. Sort that out and "
                    "type **looks good**, or **throw it away**."
                )
            return None
        with contextlib.suppress(Exception):
            state.mark_integrated(message)
        self._queue_note(running, "kept in your project ✅")
        with contextlib.suppress(discord.HTTPException):
            await target.send(f"✅ Kept{mention}: {message}. The worker conversation is preserved.")
        await self._close_build_threads(running)
        return "kept"

    async def _keep_build(
        self, running: _Running, *, prefer_build: bool = False
    ) -> tuple[bool, str]:
        """Put the build into the project. Manifest builds integrate the exact combined
        result under the project's lock with the plan's check (T23); checkbox builds keep
        the old merge."""
        assert running.copy is not None
        plan_text = running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
        if not has_manifest(plan_text) or prefer_build:
            return await keep_work(running.copy, prefer_build=prefer_build)
        check = plan_check_command(plan_text)
        # Other repositories first: the master's copy holds the plan, so it goes last
        # and the build is only "kept" once every project landed. A repository is
        # only moved forward when its plan declares its own check and that check
        # passes on the merged result (E2); otherwise its copy stays on its branch.
        tree = load_plan_tree(running.copy.plan_path, roots=self._plan_roots(running.repo_dir))
        by_hand: list[str] = []
        left: dict[Path, WorkCopy] = {}
        for copy in self._all_project_copies(running):
            other_check = _repo_check(tree, copy.source_repo)
            if other_check is None:
                left[copy.source_repo] = copy
                by_hand.append(
                    f"left on branch `{copy.branch}` in {copy.source_repo.as_posix()}: "
                    "no check defined, merge by hand"
                )
                continue
            other = await integrate_build(copy, check=other_check)
            if not other.ok:
                message = f"{copy.source_repo.name}: {other.message}"
                if other.check_output:
                    fence = "```"
                    message += f"\n{fence}\n{other.check_output[-600:]}\n{fence}"
                return False, message
            with contextlib.suppress(Exception):
                self._build_state(running).forget_project_copy(str(copy.source_repo))
        running.project_copies = left
        result = await integrate_build(running.copy, check=check)
        message = result.message
        if not result.ok and result.check_output:
            fence = "```"
            message += f"\n{fence}\n{result.check_output[-600:]}\n{fence}"
        if result.ok and by_hand:
            message += "; " + "; ".join(by_hand)
        return result.ok, message

    async def _finish_early(self, running: _Running) -> str:
        """Keep the finished steps in the project and end the build ("wrap up")."""
        assert running.copy is not None
        target = running.report_target
        checked, unchecked = count_tasks(
            running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
        )
        ok, message = await self._keep_build(running)
        if not ok:
            running.auto_finish = False
            running.wake = asyncio.Event()  # a stale wake-up would re-enter this at once
            with contextlib.suppress(discord.HTTPException):
                await target.send(
                    f"⚠️ I couldn't keep {running.repo_dir.name}'s finished steps yet: {message}. "
                    "The build is safe. Type **wrap up** again once that's sorted, or "
                    "**throw it away**."
                )
            return await self._park(running, LoopOutcome(Status.NONE, "stopped"))
        self._queue_note(running, f"wrapped up: kept {checked} finished steps")
        with contextlib.suppress(discord.HTTPException):
            await target.send(
                f"✅ Wrapped up: kept {checked} finished step{'s' if checked != 1 else ''} in "
                f"the project ({unchecked} not done). The worker conversation is preserved."
            )
        await self._close_build_threads(running)
        return "gone"

    async def _close_for_switch(self, plan_path: str, report_to: Any) -> None:
        """Starting a new plan closes the project's open build, keeping its finished steps.

        No stopping by hand: the open build finishes the step it is on, its finished
        steps go into the project, and then the new plan starts.
        """
        with contextlib.suppress(ValueError, OSError):
            new_plan = Path(plan_path).expanduser()
            repo_dir = await resolve_repo(new_plan)
            if has_manifest(new_plan.read_text(encoding="utf-8", errors="replace")):
                return  # manifest plans run beside other builds; nothing to close
            existing = next(
                (
                    r
                    for r in self._running_in(repo_dir)
                    if r.copy is not None
                    and not has_manifest(
                        r.copy.plan_path.read_text(encoding="utf-8", errors="replace")
                    )
                ),
                None,
            )
            if existing is None or existing.copy is None:
                return
            if existing.copy.plan_path.name == new_plan.name and not existing.in_review:
                return  # the same plan is already running; start_loop will say so
            old = existing.copy.plan_path.name
            with contextlib.suppress(discord.HTTPException):
                await report_to.send(
                    f"🔀 Switching to `{Path(plan_path).name}`: I'm closing the `{old}` build "
                    "first (it finishes the step it's on), keeping its finished steps in the "
                    "project. Nothing for you to do."
                )
            existing.auto_finish = True
            existing.loop.request_stop()
            if existing.wake is None:
                existing.wake = asyncio.Event()
            existing.wake.set()
            if existing.task is not None:
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(asyncio.shield(existing.task), SWITCH_TIMEOUT_SECONDS)

    async def _check_it_myself(self, running: _Running, plan_text: str) -> list[tuple[str, str]]:
        """Run the plan's test, then have a fresh session do the "How to try it" checks."""
        assert running.copy is not None
        results: list[tuple[str, str]] = []
        argv = plan_check_command(plan_text)
        if argv is not None:
            ok, tail = await run_check(running.copy.path, argv)
            last = tail.strip().splitlines()[-1] if tail.strip() else ""
            results.append(
                ("pass", "The plan's own test passes")
                if ok
                else ("fail", f"The plan's own test fails: {last[:150]}")
            )
        checks = finished_checks(plan_text)
        if not checks or running.run_session is None:
            return results
        text, error = await running.run_session(
            checker_prompt(running.copy.plan_path, checks), "🔎 Checking the finished work"
        )
        found = parse_check_results(text)
        if not found:
            reason = error or "the check session didn't report back"
            results.append(("skip", f"I couldn't do the checks myself ({reason[:150]})"))
        results += found
        # The checker must not change anything; undo it if it did.
        await _restore_tracked(running.copy.path)
        return results

    @commands.Cog.listener()
    async def on_session_stopped(self, channel_id: int) -> None:
        """The Stop button or /stop in a build's worker thread stops the whole build.

        Otherwise the loop sees a step that didn't finish, calls it a failure and
        runs it again — the person pressed Stop to stop, not to retry.
        """
        for running in self._running.values():
            if running.worker_thread_id == channel_id:
                running.loop.request_stop()

    def is_worker_thread(self, channel_id: int) -> bool:
        """True when *channel_id* is the thread a running build works in."""
        return any(r.worker_thread_id == channel_id for r in self._running.values())

    def stop_for(self, channel_id: int) -> _Running | None:
        """Ask the loop tied to *channel_id* (worker or report channel) to stop."""
        for running in self._running.values():
            if channel_id in (running.worker_thread_id, running.report_channel_id):
                running.loop.request_stop()
                return running
        return None

    def _only_user(self) -> int | None:
        """The one person allowed to use the bot — who to ping when nobody was named."""
        users = self._allowed_user_ids or set()
        return next(iter(users)) if len(users) == 1 else None

    def _authorized(self, user_id: int) -> bool:
        return self._allowed_user_ids is None or user_id in self._allowed_user_ids

    async def _thread_project(self, channel: Any) -> Path | None:
        """The project this thread works in — even after its session was cleared.

        Clearing a session forgets its folder, so fall back to the thread's own
        session copy, ``<project>/.worktrees/wt-<thread id>``.
        """
        chat = self._chat()
        record = None
        with contextlib.suppress(Exception):
            record = await chat.repo.get(channel.id)
        if record is not None and record.working_dir:
            return project_of(Path(record.working_dir))
        root_dir = getattr(chat.runner, "working_dir", None)
        if not isinstance(root_dir, str) or not root_dir:
            return None
        return project_for_thread(Path(root_dir), channel.id)

    async def _pick_plan(self, channel: Any) -> str | None:
        """Every plan this thread's project could run, as lettered text choices.

        One plan is used directly. When the thread's project can't be told (or has
        no open plan), the unfinished plans of all projects are listed instead.
        The person types a letter — no buttons, no paths.
        """
        project = await self._thread_project(channel)
        base = project
        plans = list_plans(project) if project is not None else []
        if not plans:
            root_dir = getattr(self._chat().runner, "working_dir", None)
            if isinstance(root_dir, str) and root_dir:
                base = Path(root_dir)
                plans = list_plans_across(base)
        if not plans:
            return None
        if len(plans) == 1:
            return str(plans[0])
        lines = ["Which plan should I run? Just type its letter:"]
        for i, plan in enumerate(plans):
            try:
                checked, unchecked = count_tasks(plan.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                checked, unchecked = 0, 0
            try:
                name = str(plan.relative_to(base)) if base is not None else plan.name
            except ValueError:
                name = plan.name
            lines.append(
                f"**{choice_letter(i)})** `{name}` · {unchecked} of {checked + unchecked} left"
            )
        for chunk in _chunks(lines):
            await channel.send(chunk)
        try:
            reply = await self.wait_for_reply(
                channel.id,
                timeout=PICK_TIMEOUT_SECONDS,
                accept=lambda text: parse_plan_reply(text, plans) is not None,
            )
        except PickDeclinedError:
            with contextlib.suppress(discord.HTTPException):
                await channel.send("-# Okay, no build for now. Answering that instead.")
            raise
        picked = parse_plan_reply(reply or "", plans)
        return str(picked) if picked is not None else None

    async def start_asking(
        self,
        report_to: Any,
        plan_path: str,
        *,
        notify_user_id: int | None = None,
        harness: str | None = None,
        model: str | None = None,
        fallback_harness: str | None = None,
        fallback_model: str | None = None,
        mode: str | None = None,
    ) -> discord.Thread | None:
        """Start a build from outside a slash command (the REST API, a planner).

        When no harness was given, ask in *report_to* in plain words and wait
        for the typed reply, exactly like ``/gowork`` does.
        """
        asking: Path | None = None
        with contextlib.suppress(ValueError, OSError):
            asking = await resolve_repo(Path(plan_path).expanduser())
        if asking is not None:
            self._asking.add(asking)  # the queue waits while this build is being set up
        try:
            parent: Any = report_to.parent if isinstance(report_to, discord.Thread) else report_to
            await self._close_for_switch(plan_path, report_to)
            if harness in _SAME_WORDS:
                # "Use whatever this thread uses" — started by words, no model named.
                settings = getattr(self._chat(), "_backend_settings", None)
                current = (
                    await settings.current_backend(getattr(parent, "id", None))
                    if settings
                    else None
                )
                harness, model = current or "claude", None
            if harness is None:
                settings = getattr(self._chat(), "_backend_settings", None)
                current = (
                    await settings.current_backend(getattr(parent, "id", None))
                    if settings
                    else None
                )
                with contextlib.suppress(discord.HTTPException):
                    await report_to.send(f"📋 Ready to build `{plan_path}`.")
                picked = await self._ask_harness(report_to, current)
                if picked is None:
                    with contextlib.suppress(discord.HTTPException):
                        await report_to.send(_NOT_PICKED)
                    return None
                harness, model = picked
            harness, model, per_step = split_per_step(harness, model)
            try:
                return await self.start_loop(
                    parent,
                    plan_path,
                    report_to=report_to,
                    notify_user_id=notify_user_id,
                    harness=harness,
                    model=model,
                    fallback_harness=fallback_harness,
                    fallback_model=fallback_model,
                    ask_goal=True,
                    per_step_ai=per_step,
                    mode=mode,
                )
            except BuildAlreadyRunningError as exc:
                with contextlib.suppress(discord.HTTPException):
                    await report_to.send(f"ℹ️ {exc} — nothing new was started.")
                return exc.thread
            except (ValueError, RuntimeError) as exc:
                with contextlib.suppress(discord.HTTPException):
                    await report_to.send(f"Could not start: {exc}")
                return None
        finally:
            if asking is not None:
                self._asking.discard(asking)

    async def _ai_choices(self) -> list[tuple[str, str, str]]:
        """Every AI and model the bot can run: (harness, model, short note).

        The same catalog as ``/switch`` when that cog is loaded (live model
        lists), otherwise the built-in suggestions.
        """
        backend_cog: Any = self.bot.cogs.get("BackendCommandCog")
        catalog: dict[str, list[tuple[str, str]]] = {}
        loader = getattr(backend_cog, "_switch_catalog", None)
        if loader is not None:
            with contextlib.suppress(Exception):
                catalog = await loader()
        if not catalog:
            from .backend_command import SUGGESTED_MODELS

            catalog = {k: v for k, v in SUGGESTED_MODELS.items() if k in ALL_BACKENDS}
        return [
            (harness, model, note) for harness, models in catalog.items() for model, note in models
        ]

    async def _ask_harness(
        self, channel: Any, current: str | None
    ) -> tuple[str, str | None] | None:
        """List every AI and model as lettered choices; the person types a letter.

        Typing a name ("claude sonnet", "codex") still works too.
        """
        options = await self._ai_choices()
        lines = ["Which AI should do the work? Just type its letter:"]
        lines.append(
            f"**A)** Let the bot pick the best {current or 'thread'} model for each step: "
            "fast and cheap for easy steps, the strongest for hard ones (recommended)"
        )
        lines.append(f"**B)** Same as this thread ({current or 'its usual AI'})")
        for i, (harness, model, note) in enumerate(options, start=2):
            tail = f" — {note}" if note else ""
            lines.append(f"**{choice_letter(i)})** {harness} · `{model}`{tail}")
        others = sorted({h for h, _m, _n in options if h != current and h != "local"})
        if others:
            lines.append(
                f"Or type e.g. `{others[0]} each step`: the bot picks the best "
                f"{others[0]} model for each step."
            )
        for chunk in _chunks(lines):
            await channel.send(chunk)
        for _ in range(2):
            reply = await self.wait_for_reply(channel.id, timeout=PICK_TIMEOUT_SECONDS)
            if reply is None:
                return None
            m = _LETTER_REPLY_RE.match(reply)
            said = reply.lower()
            family = _family_named(said, current)
            if (
                (m is not None and m.group(1).upper() == "A")
                or _EACH_STEP_RE.search(said)
                or (family and said.split()[0] == "a")
            ):
                return PER_STEP, family
            if m is not None and m.group(1).upper() == "B" and current:
                return current, None
            picked = _match_ai(reply, options, current, first=2)
            if picked:
                return picked
            with contextlib.suppress(discord.HTTPException):
                await channel.send("Just type the letter of the AI you want, e.g. `B`.")
        return None

    async def _quick_ai(self, prompt: str) -> str | None:
        """One short answer from a fast, cheap Claude — the per-step AI picker.

        Never raises: any failure is None, and the build keeps the AI it has.
        """
        runner: Any = getattr(self._chat(), "runner", None)
        # Always the Claude CLI itself: the bot's default backend may be Codex or
        # DSH, whose command doesn't take `-p --model haiku` (measured: every call
        # failed quietly with CCDB_BACKEND=codex). No Claude on this machine → None.
        command = shutil.which("claude")
        if command is None:
            return None
        env = _helper_env(runner)  # the same keys and overlay as real sessions, never None
        # Text in, text out: no settings, no tools, no MCP servers, an empty folder —
        # the same isolation an escalation gets (E2). A picker that could read the
        # bot's files or the project would be a second, unguarded agent.
        workdir = tempfile.mkdtemp(prefix="ccdb-gowork-pick-")
        try:
            proc = await asyncio.create_subprocess_exec(
                command,
                "-p",
                "--model",
                "haiku",
                "--setting-sources",
                "",
                "--tools",
                "",
                "--strict-mcp-config",
                "--disallowedTools",
                *CONSULT_DISALLOWED_TOOLS,
                "--",
                prompt,
                cwd=workdir,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )
            try:
                out, _err = await asyncio.wait_for(proc.communicate(), PICK_AI_TIMEOUT_SECONDS)
            except TimeoutError:
                proc.kill()
                await proc.communicate()
                return None
        except Exception:
            logger.warning("gowork: the step-AI picker couldn't run", exc_info=True)
            return None
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
        if proc.returncode != 0:
            return None
        return out.decode(errors="replace").strip() or None

    async def _family_options(self, running: _Running) -> list[tuple[str, str, str]]:
        """The build's AI family only (Drew's pick) — one model per level, newest first.

        The family is whatever the build's thread uses when it starts (Claude today,
        Codex tomorrow), so switching plans needs no change here.
        """
        settings = getattr(self._chat(), "_backend_settings", None)
        if running.family is None and settings is not None:
            with contextlib.suppress(Exception):
                running.family = await settings.current_backend(running.worker_thread_id)
        usable = [
            (h, m, note)
            for h, m, note in await self._ai_choices()
            if not (running.family and h != running.family)
            and "vision" not in m
            and h not in running.limited
            and not (h == "local" and running.family != "local")
        ]
        if len(usable) <= ALL_MODELS_UP_TO:
            # Every model competes for each step (Drew: "all codex models"),
            # cheapest level first so the picker reads them in cost order.
            return sorted(usable, key=lambda o: model_tier(o[1], o[2]))
        best: dict[int, tuple[str, str, str]] = {}
        for h, m, note in usable:
            best.setdefault(model_tier(m, note), (h, m, note))
        return [best[t] for t in sorted(best)]

    async def _pick_step_ai(self, running: _Running, step: str) -> None:
        """Before a step: a quick AI picks which AI does it, and the thread switches."""
        assert running.copy is not None
        settings = getattr(self._chat(), "_backend_settings", None)
        options = await self._family_options(running)
        if not options:
            return
        goal, _done = plan_goal(
            running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
        )
        track = track_record(read_records(self._records_path))
        reply = await self._quick_ai(step_ai_prompt(step, goal, options, track))
        index = parse_pick(reply, len(options))
        if index is None:
            return  # keep the AI the build has
        harness, model, note = options[index]
        if model_tier(model, note) == 2:
            running.hard_steps.add(step)  # it needed the strongest AI: worth a review
        if settings is not None:
            await settings.set_backend(harness, thread_id=running.worker_thread_id)
            await settings.set_model(harness, model, thread_id=running.worker_thread_id)
        why = re.sub(r"^\W*[A-Za-z]\W*", "", (reply or "").splitlines()[0]).strip()
        with contextlib.suppress(discord.HTTPException):
            await running.thread.send(
                f"-# 🤖 This step: {harness} · {model}" + (f" — {why[:120]}" if why else "")
            )

    async def _strongest(self, running: _Running) -> tuple[str, str] | None:
        """The most capable AI to bring in, the same kind as the build's if possible."""
        settings = getattr(self._chat(), "_backend_settings", None)
        if settings is None:
            return None
        harness = await settings.current_backend(running.worker_thread_id)
        model = await settings.current_model(harness, running.worker_thread_id)
        strong = [
            (h, m) for h, m, note in await self._family_options(running) if model_tier(m, note) == 2
        ]
        for h, m in strong:
            if (h, m) != (harness, model):
                return h, m
        return None

    async def _unstick(self, running: _Running, outcome: LoopOutcome) -> tuple[bool, LoopOutcome]:
        """Before asking the person about a stuck step: a stronger AI, then smaller steps.

        Returns (handled, outcome). Not handled means ask the person — with the
        outcome saying what was already tried.
        """
        if not self.smart_unstick:
            return False, outcome
        try:
            return await self._try_unstick(running, outcome)
        except Exception:
            logger.warning("gowork: unsticking failed; asking the person", exc_info=True)
            return False, outcome

    async def _try_unstick(
        self, running: _Running, outcome: LoopOutcome
    ) -> tuple[bool, LoopOutcome]:
        assert running.copy is not None
        if outcome.status != Status.STUCK or outcome.detail == "round limit reached":
            return False, outcome
        plan = running.copy.plan_path
        before = plan.read_text(encoding="utf-8", errors="replace")
        step = first_unchecked(before)
        if step is None:
            return False, outcome
        settings = getattr(self._chat(), "_backend_settings", None)
        tries = running.unstuck.get(step, 0)
        if tries == 0 and running.mode == "cheap":
            tries = 1  # cheap: no strongest-AI retry, straight to smaller steps
        if tries == 0:
            running.unstuck[step] = 1
            strong = await self._strongest(running)
            if strong is not None and settings is not None:
                harness = await settings.current_backend(running.worker_thread_id)
                model = await settings.current_model(harness, running.worker_thread_id)
                running.boosted = running.boosted or (step, harness, model)
                await settings.set_backend(strong[0], thread_id=running.worker_thread_id)
                await settings.set_model(strong[0], strong[1], thread_id=running.worker_thread_id)
                running.loop.add_note(
                    f"The last try at this step got stuck: {outcome.detail}. You're a "
                    "stronger AI brought in to finish it — take a different approach."
                )
                with contextlib.suppress(discord.HTTPException):
                    await running.thread.send(
                        f"-# 💪 That step got stuck, so I'm trying it again on "
                        f"{strong[0]} · {strong[1]}."
                    )
                running.loop.resume()
                return True, outcome
            tries = 1
        if tries == 1 and running.run_session is not None:
            running.unstuck[step] = 2
            text, _error = await running.run_session(
                split_prompt(plan, step, outcome.detail), "✂️ Splitting the stuck step…"
            )
            after = plan.read_text(encoding="utf-8", errors="replace")
            if parse_status(text)[0] == Status.PLAN and step not in open_tasks(after):
                await commit_all(running.copy.path, "gowork: split a stuck step")
                for new in set(open_tasks(after)) - set(open_tasks(before)):
                    running.unstuck[new] = 2  # a part that gets stuck goes to the person
                await self._end_boost(running, force=True)
                with contextlib.suppress(discord.HTTPException):
                    await running.thread.send(
                        "-# ✂️ Split the stuck step into smaller ones and carrying on."
                    )
                running.loop.resume()
                return True, outcome
        return False, LoopOutcome(
            outcome.status,
            f"{outcome.detail} (I already tried a stronger AI and splitting it into "
            "smaller steps.)",
            outcome.rounds,
        )

    async def _end_boost(self, running: _Running, *, force: bool = False) -> None:
        """Once the stuck step is done (or split), the build goes back to its usual AI."""
        if running.boosted is None or running.copy is None:
            return
        step, harness, model = running.boosted
        now = first_unchecked(running.copy.plan_path.read_text(encoding="utf-8", errors="replace"))
        if now == step and not force:
            return
        running.boosted = None
        settings = getattr(self._chat(), "_backend_settings", None)
        if settings is None:
            return
        await settings.set_backend(harness, thread_id=running.worker_thread_id)
        if model:
            await settings.set_model(harness, model, thread_id=running.worker_thread_id)

    # -- the build queue (idea 6) ------------------------------------------------

    async def enqueue(
        self,
        report_to: Any,
        plan_path: str,
        *,
        notify_user_id: int | None = None,
        harness: str | None = None,
        model: str | None = None,
        mode: str | None = None,
        fallback_harness: str | None = None,
        fallback_model: str | None = None,
    ) -> int:
        """ "Queue it": put a plan in line. It starts when the builds ahead are done or waiting."""
        item = QueueItem(
            plan_path=plan_path,
            report_id=getattr(report_to, "id", 0),
            notify_user_id=notify_user_id,
            harness=harness,
            model=model,
            mode=mode,
            fallback_harness=fallback_harness,
            fallback_model=fallback_model,
        )
        self._queue_reports[item.report_id] = report_to
        place = self._queue.add(item)
        with contextlib.suppress(discord.HTTPException):
            await report_to.send(
                f"📥 Queued `{Path(plan_path).name}`: number {place} in line. It starts when "
                "the builds ahead of it are done or waiting for you, and you'll get a summary "
                "at 8 am."
            )
        await self._advance_queue()
        return place

    async def _queue_report(self, report_id: int) -> Any:
        report: Any = self._queue_reports.get(report_id) or self.bot.get_channel(report_id)
        if report is None:
            with contextlib.suppress(Exception):
                report = await self.bot.fetch_channel(report_id)
        return report

    async def _advance_queue(self) -> None:
        """Start the next queued build unless a queued one is still busy working."""
        async with self._queue_lock:
            if any(r.queued and not r.waiting_for_person for r in self._running.values()):
                return
            for item in list(self._queue.state.waiting):
                try:
                    repo = await resolve_repo(Path(item.plan_path).expanduser())
                except ValueError:
                    self._queue.take(item)
                    continue
                if (
                    self._running_in(repo)
                    or any(r == repo for r, _ in self._starting)
                    or repo in self._asking
                ):
                    continue  # that project already has a build open; try the next one
                report = await self._queue_report(item.report_id)
                if report is None:
                    self._queue.take(item)
                    continue
                parent: Any = report.parent if isinstance(report, discord.Thread) else report
                harness, model, per_step = split_per_step(item.harness, item.model)
                try:
                    thread = await self.start_loop(
                        parent,
                        item.plan_path,
                        report_to=report,
                        notify_user_id=item.notify_user_id,
                        harness=harness,
                        model=model,
                        per_step_ai=per_step or harness is None,
                        queued=True,
                        mode=item.mode,
                        fallback_harness=item.fallback_harness,
                        fallback_model=item.fallback_model,
                    )
                except (ValueError, RuntimeError) as exc:
                    # The plan itself can't be built (no tasks, not a repo): drop it.
                    self._queue.take(item)
                    with contextlib.suppress(discord.HTTPException):
                        await report.send(
                            f"Couldn't start queued `{Path(item.plan_path).name}`: {exc}"
                        )
                    continue
                except Exception:
                    # Discord hiccuped: keep it in line for the next try, lose nothing.
                    logger.warning("gowork: couldn't start a queued build", exc_info=True)
                    return
                self._queue.take(item)
                self._queue.started(item, repo.name, thread.id)
                return

    async def _back_to_work(self, running: _Running) -> None:
        """The finished build got more steps: it's building again, not waiting.

        Its thread was put away with the card (row closed, thread archived), so it
        is brought back first: the next round posts there, and a report into a
        closed session is dropped.
        """
        self._save_wait(running, None)
        running.finished = False
        running.waiting_for_person = False
        self._queue_note(running, "running")
        await self._reopen_worker_thread(running.worker_thread_id)

    def _queue_note(self, running: _Running, state: str) -> None:
        if running.queued:
            self._queue.note(running.worker_thread_id, state)

    def _queue_waiting(self, running: _Running, state: str) -> None:
        """A queued build now waits for the person: note why and let the line move on."""
        if not running.queued:
            return
        running.waiting_for_person = True
        self._queue.note(running.worker_thread_id, state)
        with contextlib.suppress(RuntimeError):
            asyncio.get_running_loop().create_task(self._advance_queue())

    async def _maybe_morning_summary(self, now: datetime.datetime) -> None:
        """At 8 am, once a day: what the queue did, posted where builds were queued."""
        today = now.date().isoformat()
        if now.hour < MORNING_HOUR or self._queue.state.last_summary == today:
            return
        morning = now.replace(hour=MORNING_HOUR, minute=0, second=0, microsecond=0)
        entries = [
            e for e in self._queue.unreported() if str(e.get("started", "")) < morning.isoformat()
        ]
        if not entries:
            return  # nothing ran overnight; afternoon builds wait for tomorrow
        text = morning_summary(entries, len(self._queue.state.waiting))
        report = await self._queue_report(int(entries[-1].get("report_id") or 0))
        if report is not None and await self._may_post(report, "the morning summary"):
            with contextlib.suppress(discord.HTTPException):
                await report.send(text)
        self._queue.mark_reported(today, entries)

    async def _reviewer_for(self, running: _Running) -> tuple[str, str] | None:
        """A different AI than the builder: another kind if possible, the strongest first."""
        settings = getattr(self._chat(), "_backend_settings", None)
        if settings is None:
            return None
        harness = await settings.current_backend(running.worker_thread_id)
        model = await settings.current_model(harness, running.worker_thread_id)
        options = await self._family_options(running)

        def rank(o: tuple[str, str, str]) -> tuple[bool, bool]:
            # A mid-level model of the same family, not the builder's own model;
            # careful mode takes the strongest.
            tier = model_tier(o[1], o[2])
            if running.mode == "careful":
                return (tier != 2, tier == 0)
            return (tier != 1, tier == 0)  # mid-level first, never weaker than needed

        for h, m, _note in sorted(options, key=rank):
            if (h, m) != (harness, model):
                return h, m
        return None

    async def _is_hard(self, running: _Running, step: str) -> bool:
        """Worth a review: the picker chose the strongest AI, it got stuck, or Haiku says so."""
        if step in running.hard_steps or running.unstuck.get(step):
            return True
        assert running.copy is not None
        goal, _done = plan_goal(
            running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
        )
        hard = parse_hard(await self._quick_ai(hard_step_prompt(step, goal)))
        if hard:
            running.hard_steps.add(step)
        return hard

    async def _review_step(self, running: _Running, step: str, base: str | None) -> str | None:
        """A second AI reviews a finished step. None = approved (or no review possible)."""
        if not self.smart_review or running.copy is None or running.run_session is None:
            return None
        if running.mode == "cheap":
            return None
        if running.mode != "careful" and not await self._is_hard(running, step):
            return None  # Drew's pick: only hard steps get a second AI (cost)
        settings = getattr(self._chat(), "_backend_settings", None)
        reviewer = await self._reviewer_for(running)
        if reviewer is None or settings is None:
            return None
        tid = running.worker_thread_id
        harness = await settings.current_backend(tid)
        model = await settings.current_model(harness, tid)
        await settings.set_backend(reviewer[0], thread_id=tid)
        await settings.set_model(reviewer[0], reviewer[1], thread_id=tid)
        try:
            text, _error = await running.run_session(
                review_step_prompt(running.copy.plan_path, step, base),
                f"🔍 A second AI ({reviewer[0]} · {reviewer[1]}) is reviewing this step…",
            )
        finally:
            await settings.set_backend(harness, thread_id=tid)
            if model:
                await settings.set_model(harness, model, thread_id=tid)
        return parse_review(text)

    async def _ai_label(self, running: _Running, thread_id: int | None = None) -> str:
        """ "harness · model" the thread runs on, for the records."""
        settings = getattr(self._chat(), "_backend_settings", None)
        if settings is None:
            return "the thread's AI"
        try:
            tid = thread_id or running.worker_thread_id
            harness = await settings.current_backend(tid)
            model = await settings.current_model(harness, tid)
        except Exception:
            return "the thread's AI"
        return " · ".join(str(x) for x in (harness, model) if x) or "the thread's AI"

    async def _record(
        self,
        running: _Running,
        step: str,
        result: str,
        detail: str,
        *,
        ai: str | None = None,
        seconds: float | None = None,
    ) -> None:
        """Save how one step went — kept across builds for the picker and the lessons."""
        started = running.round_started
        record = {
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "repo": running.repo_dir.name,
            "build": running.build_id,
            "plan": running.copy.plan_path.name if running.copy else "",
            "step": step,
            "ai": ai or (started[1] if started else "the thread's AI"),
            "seconds": round(
                seconds
                if seconds is not None
                else (time.monotonic() - started[0] if started else 0)
            ),
            "result": result,
            "detail": detail[:200],
        }
        running.records.append(record)
        append_record(self._records_path, record)

    async def _lessons(self, running: _Running) -> list[str]:
        """2–3 "next time" bullets from this build's records, by a quick AI."""
        if not running.records:
            return []
        reply = await self._quick_ai(lessons_prompt(running.records, running.recaps or []))
        bullets = [
            line.strip()[2:].strip()
            for line in (reply or "").splitlines()
            if line.strip().startswith(("- ", "• "))
        ]
        return [b for b in bullets if b][:3]

    async def _groups_for(
        self, steps: list[str], contexts: list[TaskContext] | None = None
    ) -> list[list[str]]:
        """Ask the quick AI which of *steps* can be built at the same time.

        With *contexts* (T28) the AI sees each step's prerequisites, inputs and
        ownership, and its answer is constrained by them before it is kept.
        """
        if len(steps) < 2:
            return [[s] for s in steps]
        reply = await self._quick_ai(group_prompt(steps, contexts))
        groups = [[steps[i] for i in g] for g in parse_groups(reply, len(steps))]
        return constrain_groups(groups, contexts) if contexts else groups

    @staticmethod
    def _contexts(running: _Running) -> list[TaskContext]:
        """The open tasks of the build's plan with their details (T28); [] on any trouble."""
        if running.copy is None:
            return []
        try:
            return open_task_contexts(running.copy.plan_path.read_text(encoding="utf-8"))
        except OSError:
            return []

    async def _next_group(self, running: _Running, steps: list[str]) -> list[str]:
        """The group the first open step belongs to (asks again after plan changes)."""
        for group in running.groups:
            if group and group[0] == steps[0] and all(s in steps for s in group):
                return group
        running.groups = await self._groups_for(steps, self._contexts(running))
        return next((g for g in running.groups if g and g[0] == steps[0]), steps[:1])

    async def _project_copy(self, running: _Running, project_path: Path) -> tuple[WorkCopy, Path]:
        """The build's work copy for *project_path*'s repository (made on first use), and
        where that project sits inside it."""
        assert running.copy is not None
        self._assert_approved(running, project_path)
        top = Path((await _wc_git(project_path, "rev-parse", "--show-toplevel")).strip()).resolve()
        rel = project_path.resolve().relative_to(top)
        # The plan is read from the build's own copy (a worktree), so its projects
        # resolve under that copy: that is this build's copy, not another repository.
        if top in (running.copy.source_repo, running.copy.path.resolve()):
            return running.copy, rel
        if running.project_copies is None:
            running.project_copies = {}
        async with self._project_copy_lock:
            copy = running.project_copies.get(top)
            if copy is None:
                copy = self._remembered_project_copy(running, top)
            if copy is None:
                copy = await create_project_copy(top, label=top.name, root=self._work_root)
                with contextlib.suppress(Exception):
                    self._build_state(running).note_project_copy(
                        str(top), path=str(copy.path), branch=copy.branch
                    )
            running.project_copies[top] = copy
        return copy, rel

    def _plan_roots(self, repo_dir: Path) -> tuple[Path, ...]:
        """Where a manifest may point a secondary plan (E2).

        The configured ``CCDB_PROJECT_ROOTS`` when the operator set any (an entry that
        does not exist approves nothing); otherwise the parent folder of the master
        plan's repository. The pure plan module never reads the environment — this is
        the one place the roots are decided.
        """
        if self._project_roots is not None:
            return tuple(self._project_roots)
        configured = configured_root_list(os.environ)
        if configured:
            return ProjectRoots.from_paths(configured).paths
        return (repo_dir.resolve().parent,)

    def _assert_approved(self, running: _Running, project_path: Path) -> None:
        """Refuse a project outside the build's own copy and every approved root
        before any git command touches it."""
        assert running.copy is not None
        own = (running.copy.path, running.copy.source_repo)
        if any(_same_or_inside(project_path, root) for root in own):
            return
        roots = self._plan_roots(running.repo_dir)
        if any(_same_or_inside(project_path, root) for root in roots):
            return
        raise PlanValidationError(
            f"project '{project_path.as_posix()}' is outside the approved project roots "
            f"({', '.join(r.as_posix() for r in roots) or 'none configured'})"
        )

    def _remembered_project_copy(self, running: _Running, top: Path) -> WorkCopy | None:
        """A copy of another repository made before a restart, if it still exists."""
        try:
            remembered = self._build_state(running).project_copies().get(str(top))
        except Exception:
            return None
        if not remembered:
            return None
        return self._trusted_copy(top, remembered)

    def _trusted_copy(self, top: Path, remembered: dict[str, str]) -> WorkCopy | None:
        """A remembered copy as a ``WorkCopy`` — only when it is a gowork branch on a
        folder inside this cog's work-copy area (E2). The ledger is data; a record that
        named the person's project would otherwise reach ``git worktree remove --force``."""
        path = Path(remembered.get("path", ""))
        branch = remembered.get("branch", "")
        if not is_gowork_branch(branch) or not is_under_work_root(path, self._work_area):
            # The ledger is local data, but its keys are arbitrary strings a hand-edited
            # build state could set; only the validation outcome is logged, never the
            # raw entry, so no ledger-sourced text can reach the log (CodeQL: clear-text
            # logging of sensitive data).
            reason = (
                "not a gowork branch"
                if not is_gowork_branch(branch)
                else "outside the work-copy area"
            )
            logger.warning("gowork: ignoring untrusted remembered copy (%s)", reason)
            return None
        if not path.is_dir():
            return None
        return WorkCopy(source_repo=top, path=path, branch=branch, plan_path=path)

    @property
    def _work_area(self) -> Path:
        return self._work_root or DEFAULT_ROOT

    def _all_project_copies(self, running: _Running) -> list[WorkCopy]:
        """Every other-repository copy this build made, in memory or remembered."""
        copies: dict[Path, WorkCopy] = dict(running.project_copies or {})
        try:
            for root, remembered in self._build_state(running).project_copies().items():
                top = Path(root)
                if top in copies:
                    continue
                copy = self._trusted_copy(top, remembered)
                if copy is not None:
                    copies[top] = copy
        except Exception:
            pass
        return list(copies.values())

    async def _remove_project_copies(self, running: _Running) -> None:
        for copy in self._all_project_copies(running):
            with contextlib.suppress(Exception):
                await remove_work_copy(copy)
            with contextlib.suppress(Exception):
                self._build_state(running).forget_project_copy(str(copy.source_repo))
        running.project_copies = {}

    def _build_state(self, running: _Running):  # noqa: ANN202
        assert running.copy is not None
        builds = self._store.path.with_name("builds")
        plan_path = running.copy.plan_path
        if not plan_path.is_file():  # the copy was integrated and removed: the plan is home
            plan_path = running.copy.source_repo / plan_path.relative_to(running.copy.path)
        tree = load_plan_tree(plan_path, roots=self._plan_roots(running.repo_dir))
        return open_build_state(
            builds / f"{running.build_id}.json", tree, build_id=running.build_id
        )

    def _take_blocker_reply(self, message: Any, channel_id: int, text: str) -> bool | None:
        """A Discord Reply to a blocker question answers exactly that question (T21).

        None: not a reply to any blocker — the normal rules decide. True: claimed (the
        chat must ignore it), whether or not work was dispatched. False: a reply that
        must stay ordinary conversation (wrong channel or an unauthorized user).
        """
        reference = getattr(message, "reference", None)
        ref_id = getattr(reference, "message_id", None) if reference is not None else None
        if not isinstance(ref_id, int):
            return None
        blocker = self._blockers.by_message(ref_id)
        if blocker is None:
            return None
        author_id = getattr(getattr(message, "author", None), "id", None)
        if not isinstance(author_id, int) or not self._authorized(author_id):
            return False
        if blocker.posted_channel_id not in (None, channel_id):
            return False
        running = self._running.get(blocker.build_id)
        note = self._blocker_answer_note(blocker, running)
        if note is not None:
            asyncio.get_running_loop().create_task(self._say(message.channel, note))
            return True
        assert running is not None
        if not self._blockers.resolve(
            blocker.blocker_id, answer=text, by_user_id=author_id, reply_message_id=message.id
        ):
            return True
        asyncio.get_running_loop().create_task(
            self._apply_blocker_answer(running, blocker.task_id, text, message.channel)
        )
        return True

    def _blocker_answer_note(self, blocker: Any, running: _Running | None) -> str | None:
        """Why a reply cannot dispatch work — or None when it can."""
        if blocker.resolved:
            return (
                f"ℹ️ That question was already answered ({blocker.answer!r}); nothing new started."
            )
        if running is None:
            return f"ℹ️ The build that asked about `{blocker.task_id}` is not running any more."
        try:
            current = self._build_state(running)[blocker.task_id]
        except Exception:
            return "ℹ️ I can't find that build's records any more; nothing started."
        if current.attempt_id != blocker.attempt_id:
            return (
                f"ℹ️ `{blocker.task_id}` has moved on since that question (it is on attempt "
                f"{current.attempt} now); reply to its latest question instead."
            )
        return None

    async def _say(self, channel: Any, text: str) -> None:
        with contextlib.suppress(Exception):
            await channel.send(text)

    async def _apply_blocker_answer(
        self, running: _Running, task_id: str, answer: str, channel: Any
    ) -> None:
        """retry / skip / instructions — then wake the build so only that task moves."""
        try:
            state = self._build_state(running)
            choice = answer.strip().lower().rstrip(".!")
            if choice in {"skip", "skip it", "leave it"}:
                state.block(task_id, "skipped on your request; its dependents stay held")
                await self._say(channel, f"⏭️ Skipping `{task_id}`; anything that needs it waits.")
            elif choice in {"retry", "try again", "again", "go", "keep going"}:
                state.retry(task_id)
                await self._say(channel, f"🔁 Trying `{task_id}` again.")
            else:
                state.rework(task_id, f"you said: {answer.strip()[:500]}")
                await self._say(channel, f"📝 Got it — `{task_id}` will try again with that.")
        except Exception as exc:
            await self._say(channel, f"⚠️ Couldn't apply that answer: {exc}")
            return
        # A parked build resumes its loop; a running one picks the task up on its own.
        if not running.parked:
            return
        # Only this build's own thread waiter: the report channel's may belong to
        # another build parked from the same channel.
        future = self._waiters.get(running.worker_thread_id)
        if future is not None and not future.done():
            future.set_result("keep going")

    async def _after_manifest_result(self, running: _Running, result: ManifestResult) -> None:
        """After a result is saved: archive its thread (T14) and, if the task is now a
        blocker, ask the person one durable question (T20)."""
        await self._archive_worker_thread(running, result.task_id)
        with contextlib.suppress(Exception):
            await self._post_blocker_if_stuck(running, result.task_id)

    async def _post_blocker_if_stuck(self, running: _Running, task_id: str) -> None:
        """A task blocked with no automatic repair left is a question for a person."""
        state = self._build_state(running)
        record = state[task_id]
        if record.status.value != "blocked":
            return  # running or accepted
        if state.repairs_left(task_id) > 0 and _is_repairable(record.reason or ""):
            return  # about to be repaired on its own
        goal, _done = plan_goal(
            running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
            if running.copy is not None
            else ""
        )
        question = render_blocker_question(state, task_id, project=running.repo_dir.name, goal=goal)
        blocker = self._blockers.open(
            running.build_id,
            task_id,
            record.attempt_id,
            plan_id=record.plan_id,
            plan_version=record.plan_version,
            channel_id=running.report_channel_id,
            question=question,
        )
        if blocker.message_id is None:
            append_friction(
                self._store.path.with_name("gowork-friction.jsonl"),
                FrictionEvent(
                    kind="question",
                    build_id=running.build_id,
                    task_id=task_id,
                    attempt_id=record.attempt_id,
                    plan_id=record.plan_id,
                    plan_version=record.plan_version,
                    detail=(record.reason or "")[:200],
                ),
            )
            await self._post_blocker(running, blocker.blocker_id, question)

    async def _post_blocker(self, running: _Running, blocker_id: str, question: str) -> None:
        target: Any = running.report_target or self.bot.get_channel(running.report_channel_id)
        if target is None or not await self._may_post(target, "a blocker question"):
            return  # still unposted: a restart's repost asks again once the thread is visible
        try:
            message = await target.send(question)
        except Exception:
            logger.info("gowork: posting a blocker question failed; will retry on resume")
            return
        message_id = getattr(message, "id", None)
        if isinstance(message_id, int):
            self._blockers.note_posted(
                blocker_id, channel_id=running.report_channel_id, message_id=message_id
            )

    async def repost_blockers(self, running: _Running) -> int:
        """After a restart: post every question that never reached Discord (T20)."""
        count = 0
        for blocker in self._blockers.unposted(build_id=running.build_id):
            await self._post_blocker(running, blocker.blocker_id, blocker.question)
            count += 1
        return count

    async def _archive_worker_thread(self, running: _Running, task_id: str) -> None:
        """Archive one task's worker thread after its result is saved (T14). Never delete."""
        try:
            state = self._build_state(running)
        except Exception:
            logger.warning("gowork: can't read the build ledger to archive", exc_info=True)
            return
        # Every thread the task still owes an archive: earlier attempts' (a repair, rework
        # or retry opened a new one) and, once settled, the current attempt's.
        for owed_task, thread_id in state.unarchived_threads():
            if owed_task != task_id or thread_id == running.worker_thread_id:
                continue  # another task, or the build's own thread (never archived)
            thread: Any = self.bot.get_channel(thread_id)
            if thread is None:
                with contextlib.suppress(Exception):
                    thread = await self.bot.fetch_channel(thread_id)
            if thread is None:
                continue  # gone or unreachable: the ledger keeps it for the next try
            if await self._close_worker_thread(thread):
                state.mark_archived(task_id, thread_id=thread_id)

    async def retry_archives(self, running: _Running) -> int:
        """Archive every settled worker thread still open (after a restart, or at the end)."""
        try:
            state = self._build_state(running)
        except Exception:
            return 0
        done = 0
        before = set(state.unarchived_threads())
        for task_id in dict.fromkeys(task_id for task_id, _ in before):
            await self._archive_worker_thread(running, task_id)
        with contextlib.suppress(Exception):
            done = len(before - set(self._build_state(running).unarchived_threads()))
        return done

    async def _combined_checks(
        self, project_copy: WorkCopy, acceptance_check: str, *, cwd: Path
    ) -> tuple[bool, list[str]]:
        """Run the task's acceptance check, then the plan's own check, on the combined copy."""
        results: list[str] = []
        passed = True
        commands = (
            ("acceptance", _check_argv(acceptance_check)),
            ("plan", plan_check_command(_plan_text_of(project_copy))),
        )
        if not any(argv for _label, argv in commands):
            return False, [
                f"no runnable check: the task says {acceptance_check!r} and the plan has no "
                "Check line"
            ]
        for label, argv in commands:
            if not argv:
                continue
            ok, tail = await run_check(cwd if label == "acceptance" else project_copy.path, argv)
            last = tail.strip().splitlines()[-1] if tail.strip() else ""
            results.append(
                f"{label} check {'passed' if ok else 'FAILED'}: {' '.join(argv)}"
                + (f" — {last[:200]}" if not ok and last else "")
            )
            passed = passed and ok
            with contextlib.suppress(Exception):  # the check's own mess is not unsaved work
                await _wc_git(project_copy.path, "checkout", "--", ".")
        return passed, results

    async def _reconcile_interrupted(self, running: _Running, state: Any) -> None:
        """After a restart: keep what interrupted workers had saved, merge what they
        committed, and leave the rest for the loop to block (T17). Never rerun work."""
        assert running.copy is not None
        tree = state.tree
        for record in state.records:
            if record.status.value != "running":
                continue
            assignment = tree.task(record.task_id)
            plan = tree.get(assignment.plan_id)
            try:
                project_copy, rel = await self._project_copy(running, plan.project_path)
            except Exception:
                continue  # no copy to look in: the loop blocks it with the restart reason
            side = side_copy_for(project_copy, _side_name(record.task_id, record.attempt))
            if running.git_lock is None:
                running.git_lock = asyncio.Lock()
            async with running.git_lock:
                merged = await side_is_merged(project_copy, side, base=record.base_commit)
                has_work = merged or (
                    side.path.is_dir() and await side_has_new_work(project_copy, side)
                )
                if not has_work:
                    continue
                if merged:
                    await remove_side_copy(project_copy, side)
                    landed = True
                else:
                    landed = await merge_side_copy(project_copy, side, keep_on_clash=True)
                if not landed:
                    continue
                commit = await head_commit(project_copy.path)
                checks_ok, checks = await self._combined_checks(
                    project_copy, assignment.acceptance_check, cwd=project_copy.path / rel
                )
            state.submit_result(record.task_id, record.attempt_id, commit=commit, checks=checks)
            if checks_ok:
                try:
                    state.accept(record.task_id, record.attempt_id)
                except StaleAttemptError as exc:  # the plan changed while the bot was down
                    state.rework(record.task_id, str(exc))
            else:
                state.block(
                    record.task_id,
                    "combined check failed after merging (saved after a restart): "
                    + "; ".join(checks),
                )

    async def _review_manifest_task(
        self,
        running: _Running,
        outcome: str,
        base: str | None,
        *,
        thread: Any,
        cwd: Path,
    ) -> tuple[str, str]:
        """("skipped" | "approve" | "changes" | "none", detail) for one merged task (T16).

        Cheap mode never reviews; balanced reviews only difficult tasks; careful reviews
        every task. When a review is required, no reviewer or a broken review is "none".
        The review runs in the task's own worker thread on the reviewer AI, so reviews
        running side by side never touch each other's (or the build thread's) settings.
        """
        assert running.copy is not None
        if running.mode == "cheap" or not self.smart_review:
            return "skipped", "no review in this mode"
        if running.mode != "careful" and not await self._is_hard(running, outcome):
            return "skipped", "an ordinary task: checks are the evidence"
        chat = self._chat()
        settings = getattr(chat, "_backend_settings", None)
        reviewer = await self._reviewer_for(running)
        if reviewer is None or settings is None:
            return "none", "a review is required here but no reviewer AI is configured"
        result: dict[str, str | None] = {}

        async def sink(text: str | None, error: str | None) -> None:
            result["text"], result["error"] = text, error

        try:
            await settings.set_backend(reviewer[0], thread_id=thread.id)
            await settings.set_model(reviewer[0], reviewer[1], thread_id=thread.id)
            seed = await thread.send(
                f"-# 🔍 A second AI ({reviewer[0]} · {reviewer[1]}) is reviewing this task…"
            )
            await chat.run_fresh_turn(
                seed,
                thread,
                review_step_prompt(running.copy.plan_path, outcome, base),
                working_dir=str(cwd),
                result_sink=sink,
                slot_kind="review",
                slot_build_id=running.build_id,
            )
        except Exception as exc:
            return "none", f"the review failed to run: {exc}"
        text, error = result.get("text"), result.get("error")
        if error and not text:
            return "none", f"the review failed: {error}"
        return parse_review_verdict(text)

    async def _run_manifest_task(self, running: _Running, task: ReadyTask) -> ManifestResult:
        """Run one manifest task in its own side copy and worker thread (T11b, T13).

        The loop saves the result the moment this returns and starts the next ready
        task while siblings are still working. A worker that fails keeps its side copy
        (uncombined work is retained for repair); a cancelled worker leaves the loop to
        record its attempt as it was.
        """
        assert running.copy is not None
        chat = self._chat()
        settings = getattr(chat, "_backend_settings", None)
        parent: Any = getattr(running.thread, "parent", None) or running.report_target
        plan_text = running.copy.plan_path.read_text(encoding="utf-8", errors="replace")
        tree = load_plan_tree(running.copy.plan_path, roots=self._plan_roots(running.repo_dir))
        builds = self._store.path.with_name("builds")
        state = open_build_state(
            builds / f"{running.build_id}.json", tree, build_id=running.build_id
        )
        handoff_dir = builds / running.build_id / "handoffs"

        async def one(task: ReadyTask) -> ManifestResult:
            assignment = tree.task(task.task_id)
            # The worker's whole briefing is written down first (T12): a restart that
            # delivers this attempt again reads the same file back.
            handoff = build_handoff(state, task.task_id, plan_text=plan_text)
            saved = persist_handoff(handoff_dir, handoff)
            project_copy, rel = await self._project_copy(running, task.project_path)
            if running.git_lock is None:
                running.git_lock = asyncio.Lock()
            async with running.git_lock:
                side = await create_side_copy(
                    project_copy, _side_name(task.task_id, handoff.attempt)
                )
                side_base = await head_commit(side.path)
            cwd = side.path / rel
            sub: Any = await chat.spawn_session(
                parent,
                f"⚡ One task of the {running.repo_dir.name} build, running alongside "
                f"others: {assignment.outcome[:120]}",
                thread_name=f"⚡ {assignment.outcome[:80]}",
                auto_start=False,
                working_dir=str(cwd),
                voice_addressable=False,
            )
            self._quiet(sub.id)
            with contextlib.suppress(Exception):  # the ledger knows where to archive later
                state.note_thread(
                    task.task_id, handoff.attempt_id, thread_id=sub.id, base_commit=side_base
                )
            worker_thread_id = sub.id
            if settings is not None:
                with contextlib.suppress(Exception):
                    harness = await settings.current_backend(running.worker_thread_id)
                    model = await settings.current_model(harness, running.worker_thread_id)
                    await settings.set_backend(harness, thread_id=sub.id)
                    if model:
                        await settings.set_model(harness, model, thread_id=sub.id)
            result: dict[str, str | None] = {}

            async def sink(text: str | None, error: str | None) -> None:
                result["text"], result["error"] = text, error

            ai = await self._ai_label(running, sub.id)
            started = time.monotonic()
            seed = await sub.send(f"-# ⚡ Working on: {assignment.outcome}")
            dependents = sum(task.task_id in t.dependencies for t in tree.tasks)
            await chat.run_fresh_turn(
                seed,
                sub,
                render_worker_prompt(handoff, cwd=cwd, handoff_path=saved),
                working_dir=str(cwd),
                result_sink=sink,
                slot_kind="task",
                slot_build_id=running.build_id,
                slot_unblocks=dependents,
            )
            status, detail = parse_status(result.get("text"))
            ok = status == Status.DONE
            checks: list[str] = []
            checks_ok = True
            # Integration is serialized per build (T15): one merge at a time, in the order
            # results arrive, and the combined check runs before anything is accepted.
            async with running.git_lock:
                base_commit = await head_commit(project_copy.path)
                merged_before = ok and await side_is_merged(project_copy, side, base=side_base)
                has_work = ok and (merged_before or await side_has_new_work(project_copy, side))
                if merged_before:
                    landed = True  # a crash after the merge: reconciled, never merged twice
                    await remove_side_copy(project_copy, side)
                else:
                    landed = has_work and await merge_side_copy(
                        project_copy, side, keep_on_clash=True
                    )
                commit = await head_commit(project_copy.path) if landed else None
                if ok and not has_work:
                    await remove_side_copy(project_copy, side)  # nothing there to keep
                if landed:
                    checks_ok, checks = await self._combined_checks(
                        project_copy, assignment.acceptance_check, cwd=project_copy.path / rel
                    )
            verdict, note = "skipped", ""
            if landed and checks_ok:
                verdict, note = await self._review_manifest_task(
                    running,
                    assignment.outcome,
                    base_commit,
                    thread=sub,
                    cwd=project_copy.path / rel,
                )
                if verdict != "skipped":
                    checks.append(f"review ({verdict}): {note or 'approved'}")
            reason = detail or result.get("error") or ""
            if ok and not has_work:
                reason = reason or "the worker reported DONE but committed no new work"
            elif has_work and not landed:
                reason = (
                    reason or "the work clashed with the build's copy"
                ) + f" (both versions kept: the worker's is on branch {side.branch})"
            elif landed and not checks_ok:
                reason = "combined check failed after merging: " + "; ".join(checks)
            elif landed and verdict == "changes":
                reason = f"the review sent it back: {note}"
            elif landed and verdict == "none":
                reason = f"required review unavailable: {note}"
            elif not ok:
                reason = (
                    reason or "the worker did not finish"
                ) + f" (its work is kept at {side.path})"
            accepted = landed and checks_ok and verdict in ("approve", "skipped")
            await self._record(
                running,
                assignment.outcome,
                "done alongside others" if accepted else "didn't combine",
                reason,
                ai=ai,
                seconds=time.monotonic() - started,
            )
            return ManifestResult(
                task_id=task.task_id,
                ok=accepted,
                detail=reason,
                commit=commit,
                checks=tuple(checks) if landed else (),
                thread_id=worker_thread_id,
            )

        return await one(task)

    async def _run_group(self, running: _Running, steps: list[str]) -> list[tuple[str, bool, str]]:
        """Build *steps* at the same time, each in its own copy and thread, then merge.

        A step that fails or doesn't combine is left unticked, and the loop runs it
        again on its own — parallel is a speed-up, never a new way to fail.
        """
        assert running.copy is not None
        copy = running.copy
        chat = self._chat()
        settings = getattr(chat, "_backend_settings", None)
        parent: Any = getattr(running.thread, "parent", None) or running.report_target
        contexts = contexts_for_steps(self._contexts(running), steps)
        with contextlib.suppress(discord.HTTPException):
            await running.thread.send(
                "-# ⚡ Building these at the same time: " + "; ".join(short_label(s) for s in steps)
            )

        async def one(index: int, step: str) -> tuple[str, bool, str, Any, Any, str, float]:
            # The old p1/p2 names recycled a failed attempt's checkout on retry.
            # Every invocation owns a new copy; unsuccessful evidence stays put.
            side = await create_side_copy(copy, f"p{index + 1}-{uuid.uuid4().hex[:12]}")
            sub: Any = await chat.spawn_session(
                parent,
                f"⚡ One step of the {running.repo_dir.name} build, running alongside "
                f"others: {short_label(step)}",
                thread_name=f"⚡ {short_label(step)[:80]}",
                auto_start=False,
                working_dir=str(side.path),
                voice_addressable=False,
            )
            self._quiet(sub.id)
            if settings is not None:
                with contextlib.suppress(Exception):
                    harness = await settings.current_backend(running.worker_thread_id)
                    model = await settings.current_model(harness, running.worker_thread_id)
                    await settings.set_backend(harness, thread_id=sub.id)
                    if model:
                        await settings.set_model(harness, model, thread_id=sub.id)
            result: dict[str, str | None] = {}

            async def sink(text: str | None, error: str | None) -> None:
                result["text"], result["error"] = text, error

            ai = await self._ai_label(running, sub.id)
            started = time.monotonic()
            seed = await sub.send(f"-# ⚡ Working on: {step}")
            await chat.run_fresh_turn(
                seed,
                sub,
                parallel_prompt(copy.plan_path, step, contexts[index]),
                working_dir=str(side.path),
                result_sink=sink,
                slot_kind="task",
                slot_build_id=running.build_id,
            )
            status, detail = parse_status(result.get("text"))
            ok = status == Status.DONE
            return (
                step,
                ok,
                detail or result.get("error") or "",
                side,
                sub,
                ai,
                time.monotonic() - started,
            )

        outcomes = await asyncio.gather(
            *(one(i, s) for i, s in enumerate(steps)), return_exceptions=True
        )
        results: list[tuple[str, bool, str]] = []
        progress = copy.plan_path.with_name(f"{copy.plan_path.stem}.progress.md")
        for step, outcome in zip(steps, outcomes, strict=True):
            if isinstance(outcome, BaseException):
                logger.warning("gowork: a parallel step failed to run", exc_info=outcome)
                results.append((step, False, "it couldn't start"))
                continue
            _step, ok, detail, side, sub, ai, seconds = outcome
            landed = ok and await side_has_new_work(copy, side)
            landed = landed and await merge_side_copy(copy, side, keep_on_clash=True)
            if not landed:
                detail = (detail or "it didn't combine with the others") + (
                    f" (work kept at {side.path}; thread {sub.jump_url})"
                )
            await self._record(
                running,
                step,
                "done alongside others" if landed else "didn't combine",
                detail,
                ai=ai,
                seconds=seconds,
            )
            if landed and tick_task(copy.plan_path, step):
                with progress.open("a", encoding="utf-8") as fh:
                    fh.write(f"\n## {step} (built alongside other steps)\n- {detail}\n")
                await commit_all(copy.path, f"gowork: {short_label(step)[:60]} (parallel)")
                if running.recaps is not None:
                    running.recaps.append(f"{short_label(step)}: done alongside other steps")
                with contextlib.suppress(discord.HTTPException):
                    await running.thread.send(f"✅ Done alongside others: {short_label(step)}")
                results.append((step, True, detail))
            else:
                results.append((step, False, detail or "it didn't combine with the others"))
            if landed:
                # Merged into the build copy is not accepted: the worker stays open
                # until the build is kept, then closes with the build's own thread.
                self._note_landed(running, sub.id)
            else:
                with contextlib.suppress(discord.HTTPException):
                    await running.thread.send(f"⚠️ {short_label(step)}: {detail}"[:1900])
        return results

    def _capacity_waits(self) -> dict[int, _CapacityWait]:
        """Per-build recovery state, keyed by worker thread (created on first use)."""
        waits: dict[int, _CapacityWait] | None = getattr(self, "_capacity_wait_state", None)
        if waits is None:
            waits = {}
            self._capacity_wait_state = waits
        return waits

    async def _show_capacity_status(self, running: _Running, status: RecoveryStatus) -> None:
        """One live line per build for capacity waits, edited in place (never repeated)."""
        wait = self._capacity_waits().get(running.thread.id)
        if wait is None:
            return
        line = f"-# {status.line}"
        if wait.message is None:
            with contextlib.suppress(discord.HTTPException):
                wait.message = await running.thread.send(line)
            return
        try:
            await wait.message.edit(content=line)
        except discord.HTTPException:
            wait.message = None

    async def _limit_hit(self, running: _Running, message: str) -> bool:
        """The build's AI could not answer: wait, switch, or ask, per the shared policy.

        Temporary saturation and rate limiting go through the same recovery
        rules as an interactive turn (``claude_code_core.capacity_policy``):
        the round waits and runs again, and the build switches only to the
        fallback it was started with. Quota, login and an exhausted budget
        reach the person: the build asks in its thread to switch AI or wait.

        True once another AI is set for the worker thread or the wait is over;
        False when nobody answered (the build then parks like any pause).
        """
        thread = running.thread
        settings = getattr(self._chat(), "_backend_settings", None)
        current = None
        harness: str | None = None
        model: str | None = None
        if settings is not None:
            with contextlib.suppress(Exception):
                harness = await settings.current_backend(thread.id)
                model = await settings.current_model(harness, thread.id)
                current = " · ".join(x for x in (harness, model) if x)
        outcome = classify_failure(
            BackendFailure(error=message, backend=harness or "", model=model or "")
        )
        coordinator = capacity_coordinator()
        if outcome.retryable and coordinator is not None:
            waits = self._capacity_waits()
            wait = waits.get(thread.id)
            if wait is None or wait.tracker.backend != (harness or ""):
                chain: tuple[FallbackTarget, ...] = ()
                fb = running.fallback
                if fb is not None and not running.fallback_used and fb[0] != harness:
                    chain = (FallbackTarget(fb[0], fb[1], authority="task"),)
                wait = waits[thread.id] = _CapacityWait(
                    RecoveryTracker(
                        coordinator.policy, backend=harness or "", model=model, chain=chain
                    )
                )
            decision = wait.tracker.next(outcome)
            logger.info("gowork capacity thread=%s %s", thread.id, decision.status.public_view())
            await self._show_capacity_status(running, decision.status)
            if decision.action == "retry":
                self._queue_waiting(running, "waiting: its AI is at capacity")
                await coordinator.wait(decision.delay_seconds)
                running.waiting_for_person = False
                return True
            if decision.action == "fallback" and decision.target is not None and settings:
                target = decision.target
                running.fallback_used = True  # once: if it runs out too, ask the person
                if harness:
                    running.limited.add(harness)
                await settings.set_backend(target.backend, thread_id=thread.id)
                if target.model:
                    await settings.set_model(target.backend, target.model, thread_id=thread.id)
                waits.pop(thread.id, None)
                return True
            waits.pop(thread.id, None)
            # Exhausted or ambiguous: fall through and ask, like a quota limit.
        if harness:
            running.limited.add(harness)  # the step picker leaves it out from now on
        fb = running.fallback
        if fb is not None and settings is not None:
            fb_label = " · ".join(x for x in fb if x)
            if fb[0] not in running.limited and not running.fallback_used:
                running.fallback_used = True  # once: if it runs out too, ask the person
                await settings.set_backend(fb[0], thread_id=thread.id)
                if fb[1]:
                    await settings.set_model(fb[0], fb[1], thread_id=thread.id)
                with contextlib.suppress(discord.HTTPException):
                    await thread.send(
                        f"-# 🔀 {current or 'The AI'} hit its usage limit; switched to "
                        f"{fb_label} by itself (set when the build started)."
                    )
                return True
        options = await self._ai_choices()
        mention = f" <@{running.notify_user_id}>" if running.notify_user_id else ""
        lines = [
            f"⏳ **{current or 'The AI'} hit its usage limit.**{mention}\n-# {message}",
            "It didn't count as a try. Type a letter to switch AI, or **wait**:",
            "**A)** Wait, and try the same AI again in 30 minutes",
        ]
        for i, (harness_opt, model_opt, note) in enumerate(options, start=1):
            tail = f" — {note}" if note else ""
            lines.append(f"**{choice_letter(i)})** {harness_opt} · `{model_opt}`{tail}")
        for chunk in _chunks(lines):
            with contextlib.suppress(discord.HTTPException):
                await thread.send(chunk)
        self._queue_waiting(running, "waiting: its AI hit a usage limit")
        while True:
            reply, _woken = await self._wait_or_wake(running, thread.id, ASK_TIMEOUT_SECONDS)
            running.waiting_for_person = False
            if reply is None:
                return False
            if reply.strip().lower().rstrip(".!)") in _WAIT_WORDS:
                with contextlib.suppress(discord.HTTPException):
                    await thread.send("-# ⏳ OK, I'll try again in 30 minutes.")
                await asyncio.sleep(LIMIT_WAIT_SECONDS)
                return True
            picked = _match_ai(reply, options, None)
            if picked is None or settings is None:
                with contextlib.suppress(discord.HTTPException):
                    await thread.send("Type **wait**, or the letter of the AI to switch to.")
                continue
            harness_pick, model_pick = picked
            await settings.set_backend(harness_pick, thread_id=thread.id)
            if model_pick:
                await settings.set_model(harness_pick, model_pick, thread_id=thread.id)
            with contextlib.suppress(discord.HTTPException):
                await thread.send(
                    f"-# 🔀 Switched to {harness_pick}{f' · {model_pick}' if model_pick else ''}."
                )
            return True

    @app_commands.command(name="gowork", description="Work through the plan, one task at a time")
    @app_commands.describe(
        plan="Plan .md file (optional — found automatically in this project)",
        mode="cheap, balanced (default) or careful: cost versus quality",
    )
    async def gowork(
        self, interaction: discord.Interaction, plan: str | None = None, mode: str | None = None
    ) -> None:
        if not self._authorized(interaction.user.id):
            await interaction.response.send_message("Not authorized.", ephemeral=True)
            return
        channel = interaction.channel
        parent = channel.parent if isinstance(channel, discord.Thread) else channel
        if not isinstance(parent, discord.TextChannel):
            await interaction.response.send_message(
                "Run this in a text channel or one of its threads.", ephemeral=True
            )
            return
        await interaction.response.defer(thinking=True)
        await self._reply(interaction, "🔁 Getting ready…")
        try:
            plan = plan or await self._pick_plan(channel)
        except PickDeclinedError:
            return
        if not plan:
            await self._reply(
                interaction,
                "I couldn't find a plan with `- [ ]` tasks in this project. "
                "Ask the planner to write one, or give me the file.",
            )
            return
        report_to: Any = channel
        await self._reply(interaction, f"📋 Plan: `{plan}`")
        await self._close_for_switch(plan, report_to)
        settings = getattr(self._chat(), "_backend_settings", None)
        current = await settings.current_backend(parent.id) if settings else None
        picked = await self._ask_harness(report_to, current)
        if picked is None:
            await self._reply(interaction, _NOT_PICKED)
            return
        harness, model, per_step = split_per_step(*picked)
        try:
            thread = await self.start_loop(
                parent,
                plan,
                report_to=report_to,
                notify_user_id=interaction.user.id,
                harness=harness,
                model=model,
                ask_goal=True,
                per_step_ai=per_step,
                mode=parse_mode(mode) or (mode if mode in MODES else None),
            )
        except BuildAlreadyRunningError as exc:
            await self._reply(interaction, f"ℹ️ {exc} — nothing new was started.")
            return
        except (ValueError, RuntimeError) as exc:
            await self._reply(interaction, f"Could not start: {exc}")
            return
        await self._reply(
            interaction,
            f"Working on `{plan}` with "
            + (
                f"the best {harness + ' ' if harness else ''}AI for each step"
                if per_step
                else f"{harness or 'the thread AI'}{f' · {model}' if model else ''}"
            )
            + ". "
            f"Worker thread: {thread.mention}",
        )

    @app_commands.command(
        name="build", description="Tell me what to build: I ask questions, plan it, then build it"
    )
    @app_commands.describe(idea="What you want built, in your own words (optional)")
    async def build(self, interaction: discord.Interaction, idea: str | None = None) -> None:
        if not self._authorized(interaction.user.id):
            await interaction.response.send_message("Not authorized.", ephemeral=True)
            return
        channel = interaction.channel
        parent = channel.parent if isinstance(channel, discord.Thread) else channel
        if not isinstance(parent, discord.TextChannel):
            await interaction.response.send_message(
                "Run this in a text channel or one of its threads.", ephemeral=True
            )
            return
        await interaction.response.defer(thinking=True)
        project = await self._thread_project(channel)
        repo = await git_toplevel(project) if project is not None else None
        if repo is None:
            await self._reply(
                interaction,
                "This thread isn't in a project folder with git yet, so there's nowhere "
                "to build. Start a session in the project first (or `/cd` to it), then "
                "run `/build` there.",
            )
            return
        await self._reply(
            interaction,
            f"🧭 Let's plan it for **{repo.name}**. I'll ask a few quick questions, "
            "one at a time. Type a letter or your own words; type **stop** to end.",
        )
        plan = await self._plan_interview(channel, repo, idea or "", interaction.user.id)
        if plan is None:
            return
        try:
            thread = await self.start_asking(channel, str(plan), notify_user_id=interaction.user.id)
        except BuildAlreadyRunningError as exc:
            await self._reply(interaction, f"ℹ️ {exc}. The plan is saved for later.")
            return
        except (ValueError, RuntimeError) as exc:
            await self._reply(
                interaction, f"The plan is saved, but the build couldn't start: {exc}"
            )
            return
        if thread is not None:
            await self._reply(interaction, f"🔁 Building it. Follow along in {thread.mention}.")

    @app_commands.command(name="stopwork", description="Stop /gowork after the current task")
    async def stopwork(self, interaction: discord.Interaction) -> None:
        if not self._authorized(interaction.user.id):
            await interaction.response.send_message("Not authorized.", ephemeral=True)
            return
        running = self.stop_for(interaction.channel_id or 0)
        if running is None:
            await interaction.response.send_message("Nothing is working here.", ephemeral=True)
            return
        await interaction.response.send_message("Stopping after the current task finishes.")
