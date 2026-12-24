from unittest.mock import Mock

import pytest

from d4_bot.adapters.discord.commands import CommandReply, DiscordCommands
from d4_bot.adapters.discord.installation import (
    DiscordTermReceiptStore,
    InstallationService,
    register_server_configuration,
)
from d4_bot.app.recording_recovery import RecordingRecovery
from d4_bot.domain.recording_policy import TermAcceptance


@pytest.fixture
def command_boundary():
    repository = Mock()
    repository.get_policy.return_value = {
        "guild_id": "guild",
        "mode": "allowlist",
        "allowed_user_ids": ["operator"],
    }
    repository.get_terms.return_value = {
        "guild_id": "guild",
        "admin_id": "admin",
        "accepted_at": "2026-01-01T00:00:00Z",
        "term_version": "v1",
    }
    repository.current_operator_link.return_value = {"discord_user_id": "operator"}
    recording = Mock(active=False, recorder_user_id=None)
    selected = Mock(return_value="campaign")

    def verified_term(guild_id):
        row = repository.get_terms(guild_id)
        return None if row is None else TermAcceptance(**row)

    return (
        DiscordCommands(
            recording, repository, selected, verified_term,
            lambda: (repository.current_operator_link() or {}).get("discord_user_id"),
        ),
        repository,
        recording,
        selected,
    )


@pytest.mark.parametrize(
    ("missing", "expected_code"),
    [
        ("campaign", "CAMPAIGN_NOT_SELECTED"),
        ("term", "TERM_NOT_ACCEPTED"),
        ("policy", "POLICY_NOT_CONFIGURED"),
        ("link", "OPERATOR_NOT_LINKED"),
        ("voice", "AUTHOR_NOT_IN_VOICE"),
        ("active", "RECORDING_ALREADY_ACTIVE"),
        ("allowlist", "OPERATOR_NOT_ALLOWED"),
    ],
)
def test_start_rejects_missing_preconditions(command_boundary, missing, expected_code):
    commands, repository, recording, selected = command_boundary
    in_voice = missing != "voice"
    if missing == "campaign":
        selected.return_value = None
    elif missing == "term":
        repository.get_terms.return_value = None
    elif missing == "policy":
        repository.get_policy.return_value = None
    elif missing == "link":
        repository.current_operator_link.return_value = None
    elif missing == "active":
        recording.active = True
    elif missing == "allowlist":
        repository.get_policy.return_value["allowed_user_ids"] = []

    reply = commands.start("guild", "voice", "operator", in_voice)
    assert reply.code == expected_code
    assert reply.message and reply.next_action and reply.ephemeral
    recording.start.assert_not_called()


def test_start_uses_selected_campaign_and_author_identity(command_boundary):
    commands, _, recording, _ = command_boundary
    reply = commands.start("guild", "voice", "operator", True)
    assert reply.code == "RECORDING_STARTED"
    recording.start.assert_called_once_with("campaign", "guild", "voice", "operator")


def test_policy_change_requires_administrator(command_boundary):
    commands, repository, _, _ = command_boundary
    reply = commands.set_policy("guild", False, "members", [])
    assert reply.code == "ADMIN_REQUIRED"
    assert reply.ephemeral
    repository.save_policy.assert_not_called()


@pytest.mark.xfail(
    strict=True, raises=AttributeError, reason="T027: /sessao estado ainda não implementado"
)
@pytest.mark.parametrize("campaign_id", [None, "campaign"])
def test_session_status_requires_server_policy_and_accepts_optional_campaign(
    command_boundary, campaign_id
):
    commands, repository, _, _ = command_boundary
    reply = commands.status("guild", "operator", campaign_id)
    assert reply.code and reply.message and reply.next_action
    repository.get_policy.assert_called_with("guild")


@pytest.mark.xfail(
    strict=True, raises=AttributeError, reason="T027: /sessao estado ainda não implementado"
)
def test_session_status_denies_operator_outside_allowlist(command_boundary):
    commands, _, _, _ = command_boundary
    reply = commands.status("guild", "outsider", None)
    assert reply.code == "OPERATOR_NOT_ALLOWED"
    assert reply.ephemeral and reply.next_action


def test_stop_requires_active_session(command_boundary):
    commands, _, recording, _ = command_boundary
    reply = commands.stop("operator")
    assert reply.code == "NO_ACTIVE_RECORDING" and reply.ephemeral and reply.next_action
    recording.stop.assert_not_called()


def test_stop_rejects_unauthorized_user(command_boundary):
    commands, _, recording, _ = command_boundary
    recording.active = True
    recording.recorder_user_id = "operator"
    reply = commands.stop("outsider")
    assert reply.code == "OPERATOR_NOT_ALLOWED" and reply.ephemeral and reply.next_action
    recording.stop.assert_not_called()


def test_stop_authorized_user_ends_recording(command_boundary):
    commands, _, recording, _ = command_boundary
    recording.active = True
    recording.recorder_user_id = "operator"
    reply = commands.stop("operator")
    assert reply.code == "RECORDING_STOPPED" and reply.next_action
    recording.stop.assert_called_once_with("normal")


@pytest.mark.parametrize("mode, allowed", [("members", []), ("allowlist", ["operator"])])
def test_administrator_can_change_policy(command_boundary, mode, allowed):
    commands, repository, _, _ = command_boundary
    reply = commands.set_policy("guild", True, mode, allowed)
    assert reply.code == "POLICY_UPDATED" and reply.next_action
    repository.save_policy.assert_called_once_with("guild", mode, allowed)


@pytest.mark.xfail(
    strict=True, raises=AssertionError, reason="T027: anúncio ainda não identifica o controlador"
)
def test_start_announcement_identifies_controller(command_boundary):
    commands, _, _, _ = command_boundary
    reply = commands.start("guild", "voice", "operator", True)
    assert "operator" in reply.message


@pytest.mark.xfail(
    strict=True, raises=RuntimeError, reason="T027: falhas da gravação ainda não são sanitizadas"
)
def test_start_backend_failure_returns_ephemeral_safe_diagnostic(command_boundary):
    commands, _, recording, _ = command_boundary
    private_values = (
        "TOKEN_SENTINEL",
        "/home/user/private",
        "TRANSCRIPT_SENTINEL",
        "AUDIO_SENTINEL",
    )
    recording.start.side_effect = RuntimeError(" ".join(private_values))
    reply = commands.start("guild", "voice", "operator", True)
    assert reply.code and reply.message and reply.next_action and reply.ephemeral
    assert all(value not in repr(reply) for value in private_values)


@pytest.mark.xfail(
    strict=True, raises=RuntimeError, reason="T027: falhas ao encerrar não são sanitizadas"
)
def test_stop_backend_failure_returns_ephemeral_safe_diagnostic(command_boundary):
    commands, _, recording, _ = command_boundary
    recording.active = True
    recording.recorder_user_id = "operator"
    secret = "TOKEN_SENTINEL /home/user/private TRANSCRIPT_SENTINEL AUDIO_SENTINEL"
    recording.stop.side_effect = RuntimeError(secret)
    reply = commands.stop("operator")
    assert reply.code and reply.message and reply.next_action and reply.ephemeral
    assert all(value not in repr(reply) for value in secret.split())


def test_interruption_announces_without_private_failure_details():
    recording = Mock(active=True)
    announce = Mock()
    recovery = RecordingRecovery(recording, announce)
    private_reason = "TOKEN_SENTINEL /home/user/private TRANSCRIPT_SENTINEL AUDIO_SENTINEL"
    assert recovery.interrupt(private_reason)
    recording.stop.assert_called_once_with("interrupted")
    code, message = announce.call_args.args
    assert code == "RECORDING_INTERRUPTED" and message
    assert all(value not in message for value in private_reason.split())


def test_operational_reply_is_ephemeral_and_does_not_expose_private_content() -> None:
    reply = CommandReply(
        "TERM_NOT_ACCEPTED", "Não foi possível iniciar a gravação.", "Check installation"
    )
    assert reply.ephemeral
    rendered = f"{reply.code} {reply.message} {reply.next_action}".lower()
    assert "token" not in rendered
    assert "audio" not in rendered
    assert "transcri" not in rendered


def test_success_reply_can_announce_only_recording_state() -> None:
    reply = CommandReply("RECORDING_STARTED", "Gravação iniciada.", "Use /sessao encerrar", False)
    assert not reply.ephemeral
    assert "gravação" in reply.message.lower()


def test_d4_configurar_is_a_guild_only_command_with_explicit_server_term() -> None:
    """The setup command presents consent; it cannot record it before the button action."""
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import discord

    group = discord.SlashCommandGroup("d4", "Configuração do servidor")
    store = Mock(spec=DiscordTermReceiptStore)
    register_server_configuration(group, store, "v1")
    command = group.subcommands[0]
    assert command.name == "configurar"

    direct_message = SimpleNamespace(guild=None, respond=AsyncMock())
    asyncio.run(command.callback(direct_message))
    assert direct_message.respond.await_args.kwargs["ephemeral"] is True
    store.publish.assert_not_called()

    context = SimpleNamespace(
        guild=SimpleNamespace(id=123, owner_id=10),
        author=SimpleNamespace(id=10),
        respond=AsyncMock(),
    )
    asyncio.run(command.callback(context))
    args, kwargs = context.respond.await_args
    assert InstallationService.responsibility_term == args[0]
    assert kwargs["ephemeral"] is True
    assert kwargs["view"].children[0].label == "Aceito em nome do servidor"
    store.publish.assert_not_called()
