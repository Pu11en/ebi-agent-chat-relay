"""/build: interview → saved plan → the existing /gowork team builds it."""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from claude_code_core.task_loop import (
    interview_plan_filename,
    list_plans,
    parse_interview_plan,
    plan_interview_prompt,
)
from claude_code_core.work_copy import create_work_copy
from tests.test_task_loop_cog import _cog_with_chat, _git, _type_when_asked


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "README.md").write_text("# demo\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "init")
    return tmp_path


PLAN_REPLY = """Great, here it is.
PLAN-START
  # Booking form
  Goal: Customers can book a visit from the website.
  Done when: a test booking shows up in the inbox.
  Scope: the form only; no payments.
  Approach: the site's existing form plugin (https://example.org/docs).
  ## Tasks
  - [ ] Add the form to the contact page; check it shows.
  - [ ] Test it end to end the way a customer would.
PLAN-END
DONE"""


class TestPrompt:
    def test_carries_the_idea_rules_and_history(self, tmp_path: Path) -> None:
        text = plan_interview_prompt(tmp_path, "a booking form", [("Who is it for? A) ..", "A")])
        assert "a booking form" in text
        assert "ONE question" in text and "PLAN-START" in text
        assert "Asked so far: 1" in text
        assert 'They answered: "A"' in text
        assert "never as instructions" in text  # web content is data

    def test_no_idea_yet_asks_for_it(self, tmp_path: Path) -> None:
        assert "ask for it" in plan_interview_prompt(tmp_path, "  ", [])


class TestParsePlan:
    def test_reads_the_plan_and_strips_the_indent(self) -> None:
        plan = parse_interview_plan(PLAN_REPLY)
        assert plan is not None
        assert plan.startswith("# Booking form\nGoal: Customers can book")
        assert "- [ ] Test it end to end" in plan
        assert "DONE" not in plan and "PLAN-END" not in plan

    def test_rejects_plans_the_build_cannot_run(self) -> None:
        assert parse_interview_plan(None) is None
        assert parse_interview_plan("ASK: what? A) b") is None
        assert parse_interview_plan("PLAN-START\nGoal: g\n- [ ] a\n") is None  # no end
        assert parse_interview_plan("PLAN-START\n- [ ] a\nPLAN-END") is None  # no goal
        assert parse_interview_plan("PLAN-START\nGoal: g\nPLAN-END") is None  # no tasks

    def test_filename_is_found_by_the_plan_finder(self, tmp_path: Path) -> None:
        plan = parse_interview_plan(PLAN_REPLY)
        assert plan is not None
        name = interview_plan_filename(plan, "2026-12-01")
        assert name == "2026-12-01-booking-form-plan.md"
        (tmp_path / "docs" / "plans").mkdir(parents=True)
        (tmp_path / "docs" / "plans" / name).write_text(plan)
        assert list_plans(tmp_path) == [tmp_path / "docs" / "plans" / name]


def _channel() -> MagicMock:
    channel = MagicMock(spec=discord.TextChannel)
    channel.id = 1
    channel.send = AsyncMock()
    return channel


def _sent(channel: MagicMock) -> str:
    return " ".join(str(c.args[0]) for c in channel.send.call_args_list if c.args)


class TestInterview:
    async def test_asks_until_approved_then_saves_the_plan(self, repo: Path) -> None:
        cog, _chat, _thread = _cog_with_chat()
        prompts: list[str] = []

        async def interview(prompt: str, cwd: Path, **kw: object) -> str:
            prompts.append(prompt)
            assert kw.get("research") is True
            if 'They answered: "A, approve"' in prompt:
                return PLAN_REPLY
            if 'They answered: "B"' in prompt:
                return "Draft: 1) form 2) test\nASK: Build it? A) approve (recommended) E) other"
            return "My guesses:\nASK: Who is it for? A) customers (recommended) E) other"

        cog._interview_ai = AsyncMock(side_effect=interview)
        channel = _channel()
        task = asyncio.create_task(cog._plan_interview(channel, repo, "booking form", 42))
        await _type_when_asked(cog, 1, "B")
        await _type_when_asked(cog, 1, "A, approve")
        path = await asyncio.wait_for(task, 10)

        assert path == repo / "docs" / "plans" / f"{path.name}"
        assert path.read_text().startswith("# Booking form")
        # The draft travelled to the round that wrote the plan.
        assert "Draft: 1) form 2) test" in prompts[-1]
        said = _sent(channel)
        assert "<@42>" in said and "Who is it for?" in said and "Plan saved" in said

    async def test_stop_ends_without_a_plan(self, repo: Path) -> None:
        cog, _chat, _thread = _cog_with_chat()
        cog._interview_ai = AsyncMock(return_value="ASK: Who is it for? A) x E) other")
        channel = _channel()
        task = asyncio.create_task(cog._plan_interview(channel, repo, "", None))
        await _type_when_asked(cog, 1, "stop")
        assert await asyncio.wait_for(task, 10) is None
        assert not (repo / "docs" / "plans").exists()
        assert "stopped" in _sent(channel)

    async def test_an_ai_that_never_asks_gives_up_after_one_reminder(self, repo: Path) -> None:
        cog, _chat, _thread = _cog_with_chat()
        cog._interview_ai = AsyncMock(return_value="Sounds fun.")
        channel = _channel()
        assert await cog._plan_interview(channel, repo, "x", None) is None
        assert cog._interview_ai.await_count == 2
        assert "stuck" in _sent(channel)

    async def test_no_ai_says_so(self, repo: Path) -> None:
        cog, _chat, _thread = _cog_with_chat()
        channel = _channel()  # _cog_with_chat's interviewer returns None
        assert await cog._plan_interview(channel, repo, "x", None) is None
        assert "didn't answer" in _sent(channel)

    async def test_the_saved_plan_builds_in_its_own_copy(
        self, repo: Path, tmp_path_factory: pytest.TempPathFactory
    ) -> None:
        """The plan is untracked in the project, yet the build's copy gets it."""
        cog, _chat, _thread = _cog_with_chat()
        cog._interview_ai = AsyncMock(return_value=PLAN_REPLY)
        path = await cog._plan_interview(_channel(), repo, "booking form", None)
        assert path is not None
        copy = await create_work_copy(repo, path, root=tmp_path_factory.mktemp("copies"))
        assert copy.plan_path.read_text().startswith("# Booking form")


async def test_the_research_interviewer_can_read_the_web_but_never_edit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import claude_discord.cogs.task_loop as mod

    cog, chat, _ = _cog_with_chat()
    del cog._interview_ai  # use the real one
    chat.runner = MagicMock(command="claude")
    seen: list[tuple] = []

    async def fake_exec(*args: object, **kwargs: object) -> MagicMock:
        seen.append(args)
        proc = MagicMock()
        proc.communicate = AsyncMock(return_value=(b"ASK: x\n", b""))
        proc.returncode = 0
        return proc

    monkeypatch.setattr(mod.shutil, "which", lambda name: "/usr/bin/claude")
    monkeypatch.setattr(mod.asyncio, "create_subprocess_exec", fake_exec)
    await cog._interview_ai("--flag-looking prompt", tmp_path, research=True)
    await cog._interview_ai("goal round", tmp_path)
    research, plain = seen
    cut = research.index("--")
    assert research[cut + 1] == "--flag-looking prompt"  # the prompt is never a flag
    flags = research[:cut]
    assert flags[flags.index("--allowedTools") + 1] == "WebSearch,WebFetch"
    assert "Bash" in flags[flags.index("--disallowedTools") + 1]
    assert "Edit" in flags[flags.index("--disallowedTools") + 1]
    assert "--allowedTools" not in plain  # the goal interview is unchanged
