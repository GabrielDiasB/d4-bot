import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from d4_bot.adapters.discord.installation import DiscordTermReceiptStore
from d4_bot.domain.recording_policy import TermAcceptance


def run(coro):
    return asyncio.run(coro)


def make_channel():
    guild = SimpleNamespace(id=123)
    message = SimpleNamespace(
        id=999, guild=guild, author=SimpleNamespace(id=456), content="", pinned=True
    )
    message.pin = AsyncMock()
    channel = SimpleNamespace(id=789, guild=guild, send=AsyncMock(return_value=message))
    channel.fetch_message = AsyncMock(return_value=message)
    return channel, message


def test_acceptance_is_posted_and_pinned_by_bot():
    channel, message = make_channel()
    store = DiscordTermReceiptStore(bot_user_id=456, term_version="v1")
    acceptance = TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
    receipt = run(store.publish(channel, acceptance))
    assert receipt == (789, 999)
    message.pin.assert_awaited_once()
    assert "123" in channel.send.await_args.args[0]


def test_current_acceptance_is_read_from_discord():
    channel, message = make_channel()
    message.content = DiscordTermReceiptStore.serialize(
        TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
    )
    store = DiscordTermReceiptStore(bot_user_id=456, term_version="v1")
    assert run(store.read(channel, 999)) == TermAcceptance(
        "123", "10", "2026-12-23T10:00:00+00:00", "v1"
    )


def test_missing_unpinned_wrong_author_wrong_guild_and_old_version_fail_closed():
    channel, message = make_channel()
    store = DiscordTermReceiptStore(bot_user_id=456, term_version="v1")
    message.content = store.serialize(
        TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
    )
    message.pinned = False
    assert run(store.read(channel, 999)) is None
    message.pinned = True
    message.author.id = 777
    assert run(store.read(channel, 999)) is None
    message.author.id = 456
    message.content = store.serialize(
        TermAcceptance("other", "10", "2026-12-23T10:00:00+00:00", "v1")
    )
    assert run(store.read(channel, 999)) is None
    message.content = store.serialize(
        TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v0")
    )
    assert run(store.read(channel, 999)) is None
    channel.fetch_message.side_effect = OSError("unavailable")
    assert run(store.read(channel, 999)) is None


def test_publish_rejects_cross_guild_and_invalid_timestamp_before_sending():
    channel, _ = make_channel()
    store = DiscordTermReceiptStore(bot_user_id=456, term_version="v1")
    for acceptance in (
        TermAcceptance("wrong", "10", "2026-12-23T10:00:00+00:00", "v1"),
        TermAcceptance("123", "10", "not-a-time", "v1"),
    ):
        try:
            run(store.publish(channel, acceptance))
        except ValueError:
            pass
        else:
            raise AssertionError("invalid acceptance must not be published")
    channel.send.assert_not_awaited()


def test_pin_failure_is_not_treated_as_a_saved_receipt():
    channel, message = make_channel()
    message.pin.side_effect = OSError("missing permission")
    store = DiscordTermReceiptStore(bot_user_id=456, term_version="v1")
    acceptance = TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
    with pytest.raises(OSError):
        run(store.publish(channel, acceptance))


def test_malformed_discord_message_does_not_allow_capture():
    channel, message = make_channel()
    store = DiscordTermReceiptStore(bot_user_id=456, term_version="v1")
    for content in (
        "unrelated",
        "D4_BOT_SERVER_TERM_V1\n{",
        'D4_BOT_SERVER_TERM_V1\n{"guild_id":"123"}',
    ):
        message.content = content
        assert run(store.read(channel, 999)) is None
