import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

from d4_bot.adapters.discord.installation import (
    DiscordTermReceiptStore,
    accept_discord_term,
    register_server_configuration,
)


def run(coro):
    return asyncio.run(coro)


def interaction(*, administrator=False, owner=False):
    user = SimpleNamespace(id=10, guild_permissions=SimpleNamespace(administrator=administrator))
    guild = SimpleNamespace(id=123, owner_id=10 if owner else 99)
    return SimpleNamespace(
        user=user,
        guild=guild,
        channel=SimpleNamespace(id=789, guild=guild),
        response=SimpleNamespace(defer=AsyncMock(), send_message=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
    )


def test_only_authenticated_admin_or_owner_can_accept():
    store = SimpleNamespace(publish=AsyncMock(return_value=(789, 999)))
    unauthorized = interaction()
    run(accept_discord_term(unauthorized, store, "v1"))
    store.publish.assert_not_awaited()
    assert unauthorized.response.send_message.await_args.kwargs["ephemeral"] is True

    for authorized in (interaction(administrator=True), interaction(owner=True)):
        store.publish.reset_mock()
        run(accept_discord_term(authorized, store, "v1"))
        acceptance = store.publish.await_args.args[1]
        assert (acceptance.guild_id, acceptance.admin_id, acceptance.term_version) == (
            "123",
            "10",
            "v1",
        )
        authorized.followup.send.assert_awaited_once()


def test_failure_does_not_claim_acceptance():
    event = interaction(administrator=True)
    store = SimpleNamespace(publish=AsyncMock(side_effect=OSError("failure")))
    run(accept_discord_term(event, store, "v1"))
    reply = event.followup.send.await_args
    assert reply.kwargs["ephemeral"] is True
    assert "não foi possível" in reply.args[0].lower()


def test_missing_guild_or_member_fails_closed():
    event = interaction(administrator=True)
    event.guild = None
    store = SimpleNamespace(publish=AsyncMock())
    run(accept_discord_term(event, store, "v1"))
    store.publish.assert_not_awaited()
    assert event.response.send_message.await_args.kwargs["ephemeral"] is True


def test_configure_is_registered_as_a_d4_subcommand():
    group = discord.SlashCommandGroup("d4", "Configuração do servidor")
    register_server_configuration(group, DiscordTermReceiptStore(456, "v1"), "v1")
    assert [command.name for command in group.subcommands] == ["configurar"]


def test_configure_shows_term_and_button_without_saving_acceptance():
    group = discord.SlashCommandGroup("d4", "Configuração do servidor")
    store = SimpleNamespace(publish=AsyncMock())
    register_server_configuration(group, store, "v1")
    context = SimpleNamespace(
        guild=SimpleNamespace(id=123, owner_id=10),
        author=SimpleNamespace(id=10),
        respond=AsyncMock(),
    )
    run(group.subcommands[0].callback(context))
    args, kwargs = context.respond.await_args
    assert "responsável" in args[0]
    assert kwargs["ephemeral"] is True
    assert kwargs["view"].children[0].label == "Aceito em nome do servidor"
    store.publish.assert_not_awaited()


def test_configure_denies_non_administrator_before_presenting_term():
    group = discord.SlashCommandGroup("d4", "Configuração do servidor")
    store = SimpleNamespace(publish=AsyncMock())
    register_server_configuration(group, store, "v1")
    context = SimpleNamespace(
        guild=SimpleNamespace(id=123, owner_id=99),
        author=SimpleNamespace(id=10, guild_permissions=SimpleNamespace(administrator=False)),
        respond=AsyncMock(),
    )
    run(group.subcommands[0].callback(context))
    assert context.respond.await_args.kwargs["ephemeral"] is True
    assert "view" not in context.respond.await_args.kwargs
    store.publish.assert_not_awaited()
