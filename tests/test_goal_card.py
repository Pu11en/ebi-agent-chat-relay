"""The goal card: every thread keeps a pinned purpose / in scope / done when."""

from __future__ import annotations

import os
import tempfile
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from aiohttp.test_utils import TestClient, TestServer

from claude_code_core.memory_surface import MemorySurface
from claude_discord.cogs._run_helper import _build_system_context
from claude_discord.cogs.run_config import RunConfig
from claude_discord.database.models import init_db
from claude_discord.database.notification_repo import NotificationRepository
from claude_discord.database.settings_repo import SettingsRepository
from claude_discord.ext.api_server import ApiServer
from claude_discord.goal_card import (
    MAX_DONE_ITEMS,
    GoalCard,
    build_goal_hint,
    goal_card_message,
    load_goal_card,
    merge_update,
    save_goal_card,
)

FULL = {"purpose": "Fix the login page", "in_scope": "login form", "done_when": "login works"}


@pytest.fixture
async def store():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    await init_db(path)
    yield SettingsRepository(path)
    os.unlink(path)


class TestMerge:
    def test_new_card_needs_all_three_fields(self) -> None:
        card, err = merge_update(None, {"purpose": "x"})
        assert card is None and "in_scope" in err

    def test_new_card_is_cleaned_and_clipped(self) -> None:
        card, err = merge_update(None, {**FULL, "purpose": "  a\n\nb  " + "z" * 900})
        assert err == "" and card is not None
        assert card.purpose.startswith("a b ")
        assert len(card.purpose) <= 300 and "\n" not in card.purpose

    def test_update_keeps_unsent_fields_and_appends_done(self) -> None:
        first, _ = merge_update(None, FULL)
        assert first is not None
        first.message_id = 99
        card, err = merge_update(first, {"add_done": "form validates"})
        assert err == "" and card is not None
        assert card.purpose == "Fix the login page"
        assert card.done == ["form validates"]
        assert card.message_id == 99

    def test_done_list_is_bounded(self) -> None:
        card, _ = merge_update(None, {**FULL, "done": [f"step {i}" for i in range(20)]})
        assert card is not None
        assert len(card.done) == MAX_DONE_ITEMS and card.done[-1] == "step 19"

    @pytest.mark.parametrize(
        "body",
        [
            {**FULL, "purpose": ""},
            {**FULL, "purpose": 5},
            {**FULL, "done": "x"},
            {**FULL, "add_done": ""},
        ],
    )
    def test_rejects_bad_values(self, body: dict) -> None:
        card, err = merge_update(None, body)
        assert card is None and err


async def test_store_round_trip(store: SettingsRepository) -> None:
    assert await load_goal_card(store, 7) is None
    card = GoalCard(purpose="p", in_scope="s", done_when="d", done=["a"], message_id=12)
    await save_goal_card(store, 7, card)
    assert await load_goal_card(store, 7) == card
    await store.set("goal_card:8", "{not json")
    assert await load_goal_card(store, 8) is None


def test_message_shows_all_slots_and_finished_items() -> None:
    text = goal_card_message(GoalCard("p", "s", "d", done=["one"]))
    assert "**Purpose:** p" in text and "**In scope:** s" in text
    assert "**Done when:** d" in text and "✅ one" in text
    assert len(text) < 2000


def test_full_card_fits_one_discord_message() -> None:
    big = GoalCard("p" * 300, "s" * 500, "d" * 300, done=[f"{i}" + "x" * 149 for i in range(8)])
    text = goal_card_message(big)
    assert len(text) <= 2000
    assert "7xxx" in text  # the newest finished item is the one kept


class TestHint:
    def test_without_card_agent_fills_it_in_without_asking(self) -> None:
        hint = build_goal_hint(thread_id=555, card=None)
        assert "/api/threads/555/goal" in hint and "-X PUT" in hint
        assert "do not ask them" in hint
        assert "$CCDB_API_SECRET" in hint

    def test_with_card_shows_scope_and_offers_new_session(self) -> None:
        hint = build_goal_hint(thread_id=1, card=GoalCard("Fix login", "login form", "works"))
        assert "Fix login" in hint and "login form" in hint
        assert "outside" in hint and "new session" in hint
        assert '"add_done"' in hint

    def test_example_survives_apostrophes(self) -> None:
        for card in (None, GoalCard("p", "s", "d")):
            hint = build_goal_hint(thread_id=1, card=card)
            assert "--data @-" in hint and "-d '" not in hint

    def test_small_enough_to_inject_every_turn(self) -> None:
        big = GoalCard("p" * 300, "s" * 500, "d" * 300, done=["x" * 150] * MAX_DONE_ITEMS)
        assert len(build_goal_hint(thread_id=1, card=big)) < 3500
        assert len(build_goal_hint(thread_id=1, card=None)) < 1000


def _runner(api_port: int | None) -> MagicMock:
    runner = MagicMock()
    runner.working_dir = "/tmp/example"
    runner.model = "test-model"
    runner.api_port = api_port
    return runner


def _settings(store: SettingsRepository) -> MagicMock:
    backend_settings = MagicMock()
    backend_settings.repo = store
    return backend_settings


class TestInjection:
    async def test_new_thread_gets_fill_in_hint(self, store: SettingsRepository) -> None:
        context = await _build_system_context(
            RunConfig(
                surface=MemorySurface(),
                runner=_runner(8080),
                prompt="x",
                backend_settings=_settings(store),
            )
        )
        assert context is not None and "no goal card yet" in context

    async def test_thread_with_card_gets_its_scope(self, store: SettingsRepository) -> None:
        surface = MemorySurface()
        await save_goal_card(store, surface.thread_key, GoalCard("Fix login", "form", "works"))
        context = await _build_system_context(
            RunConfig(
                surface=surface,
                runner=_runner(8080),
                prompt="x",
                backend_settings=_settings(store),
            )
        )
        assert context is not None and "Purpose: Fix login" in context

    async def test_not_injected_without_control_plane(self, store: SettingsRepository) -> None:
        context = await _build_system_context(
            RunConfig(
                surface=MemorySurface(),
                runner=_runner(None),
                prompt="x",
                backend_settings=_settings(store),
            )
        )
        assert context is None or "Goal card" not in context

    async def test_not_injected_for_teams(self, store: SettingsRepository) -> None:
        context = await _build_system_context(
            RunConfig(
                surface=MemorySurface(),
                runner=_runner(8080),
                prompt="x",
                session_origin="teams",
                backend_settings=_settings(store),
            )
        )
        assert context is None or "Goal card" not in context

    async def test_not_injected_in_slim_briefing(self, store: SettingsRepository) -> None:
        context = await _build_system_context(
            RunConfig(
                surface=MemorySurface(),
                runner=_runner(8080),
                prompt="x",
                slim_context=True,
                backend_settings=_settings(store),
            )
        )
        assert context is None or "Goal card" not in context


@pytest.fixture
async def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    await init_db(path)
    notif = NotificationRepository(path)
    await notif.init_db()
    bot = MagicMock()
    thread = MagicMock(spec=discord.Thread)
    message = MagicMock()
    message.id = 4242
    message.pin = AsyncMock()
    message.edit = AsyncMock()
    thread.send = AsyncMock(return_value=message)
    thread.fetch_message = AsyncMock(return_value=message)
    bot.get_channel.return_value = thread
    api = ApiServer(repo=notif, bot=bot, default_channel_id=1, host="127.0.0.1", port=0)
    api.settings_repo = SettingsRepository(path)
    c = TestClient(TestServer(api.app))
    await c.start_server()
    c.thread = thread  # type: ignore[attr-defined]
    c.message = message  # type: ignore[attr-defined]
    c.bot = bot  # type: ignore[attr-defined]
    c.store = api.settings_repo  # type: ignore[attr-defined]
    yield c
    await c.close()
    os.unlink(path)


class TestApi:
    async def test_first_put_posts_and_pins(self, client: TestClient) -> None:
        resp = await client.put("/api/threads/123/goal", json=FULL)
        assert resp.status == 200
        body = await resp.json()
        assert body["status"] == "saved" and body["pinned"] is True
        assert body["card"]["message_id"] == "4242"
        client.thread.send.assert_awaited_once()  # type: ignore[attr-defined]
        assert "Fix the login page" in client.thread.send.await_args.args[0]  # type: ignore[attr-defined]
        client.message.pin.assert_awaited_once()  # type: ignore[attr-defined]

    async def test_later_put_edits_the_same_message(self, client: TestClient) -> None:
        await client.put("/api/threads/123/goal", json=FULL)
        resp = await client.put("/api/threads/123/goal", json={"add_done": "form validates"})
        assert resp.status == 200
        assert client.thread.send.await_count == 1  # type: ignore[attr-defined]
        edited = client.message.edit.await_args.kwargs["content"]  # type: ignore[attr-defined]
        assert "✅ form validates" in edited

    async def test_deleted_message_is_posted_again(self, client: TestClient) -> None:
        await client.put("/api/threads/123/goal", json=FULL)
        gone = discord.NotFound(MagicMock(status=404), "gone")
        client.thread.fetch_message.side_effect = gone  # type: ignore[attr-defined]
        resp = await client.put("/api/threads/123/goal", json={"add_done": "x"})
        assert resp.status == 200
        assert client.thread.send.await_count == 2  # type: ignore[attr-defined]

    async def test_pin_failure_still_saves(self, client: TestClient) -> None:
        forbidden = discord.Forbidden(MagicMock(status=403), "no perms")
        client.message.pin.side_effect = forbidden  # type: ignore[attr-defined]
        resp = await client.put("/api/threads/123/goal", json=FULL)
        assert resp.status == 200
        assert (await resp.json())["pinned"] is False
        assert await load_goal_card(client.store, 123) is not None  # type: ignore[attr-defined]

    async def test_card_text_never_pings(self, client: TestClient) -> None:
        await client.put("/api/threads/123/goal", json={**FULL, "purpose": "@everyone look"})
        kwargs = client.thread.send.await_args.kwargs  # type: ignore[attr-defined]
        mentions = kwargs["allowed_mentions"]
        assert not mentions.everyone and not mentions.users and not mentions.roles
        await client.put("/api/threads/123/goal", json={"add_done": "x"})
        edit_kwargs = client.message.edit.await_args.kwargs  # type: ignore[attr-defined]
        assert not edit_kwargs["allowed_mentions"].everyone

    async def test_concurrent_first_puts_post_one_card(self, client: TestClient) -> None:
        import asyncio

        first, second = await asyncio.gather(
            client.put("/api/threads/123/goal", json=FULL),
            client.put("/api/threads/123/goal", json={**FULL, "add_done": "x"}),
        )
        assert first.status == second.status == 200
        assert client.thread.send.await_count == 1  # type: ignore[attr-defined]

    async def test_failed_pin_is_retried_on_next_update(self, client: TestClient) -> None:
        forbidden = discord.Forbidden(MagicMock(status=403), "no perms")
        client.message.pin.side_effect = [forbidden, None]  # type: ignore[attr-defined]
        await client.put("/api/threads/123/goal", json=FULL)
        resp = await client.put("/api/threads/123/goal", json={"add_done": "x"})
        assert (await resp.json())["pinned"] is True
        assert client.message.pin.await_count == 2  # type: ignore[attr-defined]

    async def test_failed_edit_is_502_and_keeps_old_card(self, client: TestClient) -> None:
        await client.put("/api/threads/123/goal", json=FULL)
        client.message.edit.side_effect = discord.HTTPException(MagicMock(status=500), "x")  # type: ignore[attr-defined]
        resp = await client.put("/api/threads/123/goal", json={"add_done": "x"})
        assert resp.status == 502
        card = await load_goal_card(client.store, 123)  # type: ignore[attr-defined]
        assert card is not None and card.done == []

    async def test_get_returns_the_card(self, client: TestClient) -> None:
        assert (await client.get("/api/threads/123/goal")).status == 404
        await client.put("/api/threads/123/goal", json=FULL)
        resp = await client.get("/api/threads/123/goal")
        assert resp.status == 200
        assert (await resp.json())["card"]["purpose"] == "Fix the login page"

    async def test_rejects_bad_input(self, client: TestClient) -> None:
        assert (await client.put("/api/threads/abc/goal", json=FULL)).status == 400
        assert (await client.put("/api/threads/1/goal", data="nope")).status == 400
        assert (await client.put("/api/threads/1/goal", json={"purpose": "x"})).status == 400
        client.thread.send.assert_not_awaited()  # type: ignore[attr-defined]

    async def test_only_threads_get_a_card(self, client: TestClient) -> None:
        client.bot.get_channel.return_value = MagicMock(spec=discord.TextChannel)  # type: ignore[attr-defined]
        assert (await client.put("/api/threads/1/goal", json=FULL)).status == 400


async def test_no_store_is_503() -> None:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    await init_db(path)
    notif = NotificationRepository(path)
    await notif.init_db()
    api = ApiServer(repo=notif, bot=MagicMock(), default_channel_id=1, host="127.0.0.1", port=0)
    async with TestClient(TestServer(api.app)) as c:
        assert (await c.put("/api/threads/1/goal", json=FULL)).status == 503
        assert (await c.get("/api/threads/1/goal")).status == 503
    os.unlink(path)
