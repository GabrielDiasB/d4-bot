import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from d4_bot.adapters.archive.repositories import ArchiveRepository
from d4_bot.adapters.archive.schema import connect, migrate
from d4_bot.adapters.discord.commands import DiscordCommands
from d4_bot.adapters.discord.installation import DiscordTermReceiptStore
from d4_bot.adapters.discord.operator_link import OperatorLinkService
from d4_bot.app.record_session import RecordSession
from d4_bot.domain.recording_policy import TermAcceptance


class Port:
    def start(self, session_id: str, channel_id: str) -> str:
        return session_id

    def stop(self, handle: str, reason: str) -> None:
        pass


def accept_installation(repo, guild_id: str, admin_id: str, accepted_at: str, version="v1"):
    """Seed the legacy store solely to exercise authorization doubles in older tests."""
    repo.accept_terms(guild_id, admin_id, accepted_at, version)


def fake_validated_term(repo, guild_id):
    """Temporary test double; production must validate a Discord receipt, never SQLite."""
    row = repo.get_terms(guild_id)
    return None if row is None else TermAcceptance(**row)


def make_commands(recording, repo):
    return DiscordCommands(
        recording, repo, lambda: "campaign", lambda guild_id: fake_validated_term(repo, guild_id),
        lambda: (repo.current_operator_link() or {}).get("discord_user_id"),
    )


def test_term_policy_and_link_are_required_for_start(tmp_path) -> None:
    conn = connect(str(tmp_path / "db.sqlite3"))
    migrate(conn)
    repo = ArchiveRepository(conn)
    recording = RecordSession(Port(), repo)
    commands = make_commands(recording, repo)
    assert commands.start("guild", "voice", "operator", True).code == "TERM_NOT_ACCEPTED"
    accept_installation(repo, "guild", "admin", "now")
    repo.save_policy("guild", "allowlist", ["operator"])
    assert commands.start("guild", "voice", "operator", True).code == "OPERATOR_NOT_LINKED"
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    assert commands.start("guild", "voice", "operator", True).code == "RECORDING_STARTED"
    assert commands.stop("other").code == "OPERATOR_NOT_ALLOWED"
    assert commands.stop("operator").code == "RECORDING_STOPPED"


def test_only_admin_changes_policy_and_oauth_never_accepts_a_term(tmp_path) -> None:
    conn = connect(str(tmp_path / "db.sqlite3"))
    migrate(conn)
    repo = ArchiveRepository(conn)
    commands = make_commands(RecordSession(Port(), repo), repo)
    assert commands.set_policy("guild", False, "members", []).code == "ADMIN_REQUIRED"
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    assert repo.get_terms("guild") is None
    assert commands.set_policy("guild", True, "members", []).code == "POLICY_UPDATED"


@pytest.fixture
def archive(tmp_path):
    path = tmp_path / "archive.sqlite3"
    conn = connect(str(path))
    migrate(conn)
    yield path, ArchiveRepository(conn)
    conn.close()


def test_installation_acceptance_is_persisted_and_isolated_by_guild(archive) -> None:
    path, repo = archive
    accept_installation(repo, "guild-a", "admin", "2026-12-23T10:00:00Z", version="v2")
    other_connection = connect(str(path))
    try:
        other_repo = ArchiveRepository(other_connection)
        assert other_repo.get_terms("guild-a") == {
            "guild_id": "guild-a",
            "admin_id": "admin",
            "accepted_at": "2026-12-23T10:00:00Z",
            "term_version": "v2",
        }
        assert other_repo.get_terms("guild-b") is None
    finally:
        other_connection.close()


def test_acceptance_and_policy_from_another_guild_do_not_authorize_capture(archive) -> None:
    _, repo = archive
    accept_installation(repo, "guild-a", "admin", "now")
    repo.save_policy("guild-a", "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = make_commands(RecordSession(Port(), repo), repo)

    reply = commands.start("guild-b", "voice", "operator", True)
    assert reply.code == "TERM_NOT_ACCEPTED"
    assert repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("mode", "allowed", "expected"),
    [
        ("members", [], "RECORDING_STARTED"),
        ("allowlist", ["operator"], "RECORDING_STARTED"),
        ("allowlist", ["other"], "OPERATOR_NOT_ALLOWED"),
    ],
)
def test_persisted_server_policy_controls_start(archive, mode, allowed, expected) -> None:
    _, repo = archive
    accept_installation(repo, "guild", "admin", "now")
    repo.save_policy("guild", mode, allowed)
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = make_commands(RecordSession(Port(), repo), repo)

    assert commands.start("guild", "voice", "operator", True).code == expected
    count = repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    assert count == (1 if expected == "RECORDING_STARTED" else 0)


def test_operator_link_and_voice_channel_are_required(archive) -> None:
    _, repo = archive
    accept_installation(repo, "guild", "admin", "now")
    repo.save_policy("guild", "members", [])
    links = OperatorLinkService(repo)
    links.link_after_oauth("different-user", "now")
    commands = make_commands(RecordSession(Port(), repo), repo)
    assert commands.start("guild", "voice", "operator", True).code == "OPERATOR_NOT_LINKED"
    links.link_after_oauth("operator", "now")
    assert commands.start("guild", "voice", "operator", False).code == "AUTHOR_NOT_IN_VOICE"
    assert repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


def test_single_active_capture_applies_across_servers(archive) -> None:
    _, repo = archive
    for guild in ("guild-a", "guild-b"):
        accept_installation(repo, guild, "admin", "now")
        repo.save_policy(guild, "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = make_commands(RecordSession(Port(), repo), repo)
    assert commands.start("guild-a", "voice-a", "operator", True).code == "RECORDING_STARTED"
    assert commands.start("guild-b", "voice-b", "operator", True).code == "RECORDING_ALREADY_ACTIVE"
    assert repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 1


def test_non_admin_cannot_replace_existing_policy(archive) -> None:
    _, repo = archive
    repo.save_policy("guild", "allowlist", ["operator"])
    commands = make_commands(RecordSession(Port(), repo), repo)
    assert commands.set_policy("guild", False, "members", []).code == "ADMIN_REQUIRED"
    assert repo.get_policy("guild") == {
        "guild_id": "guild",
        "mode": "allowlist",
        "allowed_user_ids": ["operator"],
    }


def test_local_legacy_acceptance_alone_never_authorizes_recording(archive) -> None:
    _, repo = archive
    repo.accept_terms("guild", "admin", "2026-12-23T10:00:00Z", "v1")
    repo.save_policy("guild", "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = DiscordCommands(RecordSession(Port(), repo), repo, lambda: "campaign")

    assert commands.start("guild", "voice", "operator", True).code == "TERM_NOT_ACCEPTED"
    assert repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


def test_persisted_operator_without_active_session_does_not_authorize(archive):
    _, repo = archive
    repo.save_policy("guild", "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    term = TermAcceptance("guild", "admin", "now", "v1")
    commands = DiscordCommands(
        RecordSession(Port(), repo), repo, lambda: "campaign", lambda _: term
    )
    assert commands.start("guild", "voice", "operator", True).code == "OPERATOR_NOT_LINKED"
    assert repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0


def test_discord_receipt_is_discovered_by_another_installation_without_sqlite_cache():
    """A fresh local installation can verify the pinned, bot-authored Discord receipt."""
    guild = SimpleNamespace(id=123)
    message = SimpleNamespace(
        id=999,
        guild=guild,
        author=SimpleNamespace(id=456),
        pinned=True,
        content=DiscordTermReceiptStore.serialize(
            TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
        ),
    )
    channel = SimpleNamespace(
        guild=guild,
        pins=AsyncMock(return_value=[message]),
        fetch_message=AsyncMock(return_value=message),
    )
    guild.text_channels = [channel]

    discovered = asyncio.run(DiscordTermReceiptStore(456, "v1").discover(guild))

    assert discovered == TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
    channel.pins.assert_awaited_once()


def test_unavailable_discovery_blocks_authorization_even_if_sqlite_has_old_term(archive) -> None:
    _, repo = archive
    repo.accept_terms("guild", "admin", "2026-12-23T10:00:00Z", "v1")
    repo.save_policy("guild", "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = DiscordCommands(
        RecordSession(Port(), repo), repo, lambda: "campaign", lambda _: None
    )

    assert commands.start("guild", "voice", "operator", True).code == "TERM_NOT_ACCEPTED"


def test_capture_rechecks_discord_receipt_after_unpinning(archive):
    _, repo = archive
    guild = SimpleNamespace(id=123)
    message = SimpleNamespace(
        id=999, guild=guild, author=SimpleNamespace(id=456), pinned=True,
        content=DiscordTermReceiptStore.serialize(
            TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
        ),
    )
    channel = SimpleNamespace(
        guild=guild, pins=AsyncMock(return_value=[message]),
        fetch_message=AsyncMock(return_value=message),
    )
    guild.text_channels = [channel]
    repo.save_policy("123", "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = DiscordCommands(
        RecordSession(Port(), repo), repo, lambda: "campaign",
        active_operator=lambda: (repo.current_operator_link() or {}).get("discord_user_id"),
    )
    store = DiscordTermReceiptStore(456, "v1")
    assert asyncio.run(commands.start_with_discord_receipt(
        guild, store, "voice", "operator", True
    )).code == "RECORDING_STARTED"
    commands.stop("operator")
    message.pinned = False
    assert asyncio.run(commands.start_with_discord_receipt(
        guild, store, "voice", "operator", True
    )).code == "TERM_NOT_ACCEPTED"


@pytest.mark.parametrize("failure", ["missing", "wrong_author", "old_version", "unavailable"])
def test_capture_fails_closed_for_unusable_discord_receipts(archive, failure):
    _, repo = archive
    guild = SimpleNamespace(id=123)
    message = SimpleNamespace(
        id=999, guild=guild, author=SimpleNamespace(id=456), pinned=True,
        content=DiscordTermReceiptStore.serialize(
            TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "v1")
        ),
    )
    channel = SimpleNamespace(
        guild=guild, pins=AsyncMock(return_value=[message]),
        fetch_message=AsyncMock(return_value=message),
    )
    if failure == "missing":
        channel.pins.return_value = []
    elif failure == "wrong_author":
        message.author.id = 999
    elif failure == "old_version":
        message.content = DiscordTermReceiptStore.serialize(
            TermAcceptance("123", "10", "2026-12-23T10:00:00+00:00", "old")
        )
    else:
        channel.pins.side_effect = OSError("unavailable")
    guild.text_channels = [channel]
    repo.save_policy("123", "members", [])
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    commands = DiscordCommands(
        RecordSession(Port(), repo), repo, lambda: "campaign",
        active_operator=lambda: (repo.current_operator_link() or {}).get("discord_user_id"),
    )
    result = asyncio.run(commands.start_with_discord_receipt(
        guild, DiscordTermReceiptStore(456, "v1"), "voice", "operator", True
    ))
    assert result.code == "TERM_NOT_ACCEPTED"
    assert repo.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
