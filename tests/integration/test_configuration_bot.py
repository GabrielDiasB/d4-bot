import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord

from d4_bot import bootstrap
from d4_bot.adapters.discord.commands import register_guarded_start
from d4_bot.adapters.discord.installation import DiscordTermReceiptStore


def test_configuration_bot_registers_setup_command():
    bot = bootstrap.create_configuration_bot()
    groups = [command for command in bot.pending_application_commands if command.name == "d4"]
    assert len(groups) == 1
    assert [command.name for command in groups[0].subcommands] == ["configurar"]


def test_run_uses_keyring_token_and_closes_connection(monkeypatch):
    bot = Mock(start=AsyncMock(), close=AsyncMock())
    secrets = Mock()
    secrets.get.return_value = "test-token"
    monkeypatch.setattr(bootstrap, "KeyringSecretStore", lambda: secrets)
    monkeypatch.setattr(bootstrap, "create_configuration_bot", lambda: bot)
    asyncio.run(bootstrap.run())
    secrets.get.assert_called_once_with("discord.bot_token")
    bot.start.assert_awaited_once_with("test-token")
    bot.close.assert_awaited_once()


def test_run_without_token_does_not_connect(monkeypatch):
    secrets = Mock()
    secrets.get.return_value = None
    factory = Mock()
    monkeypatch.setattr(bootstrap, "KeyringSecretStore", lambda: secrets)
    monkeypatch.setattr(bootstrap, "create_configuration_bot", factory)
    asyncio.run(bootstrap.run())
    factory.assert_not_called()


def test_run_authenticates_operator_and_disconnects_on_shutdown(monkeypatch, tmp_path):
    monkeypatch.setenv("D4_OAUTH_CLIENT_ID", "123")
    monkeypatch.setenv("D4_OAUTH_REDIRECT_URI", "http://127.0.0.1:8765/callback")
    monkeypatch.setenv("D4_ARCHIVE_DB", str(tmp_path / "archive.sqlite3"))
    bot = Mock(start=AsyncMock(), close=AsyncMock())
    secrets = Mock()
    secrets.get.return_value = "test-token"
    login = Mock(login_in_browser=AsyncMock())
    monkeypatch.setattr(bootstrap, "KeyringSecretStore", lambda: secrets)
    monkeypatch.setattr(bootstrap, "create_configuration_bot", lambda: bot)
    monkeypatch.setattr(bootstrap, "DiscordOAuthLogin", lambda *args: login)
    asyncio.run(bootstrap.run())
    login.login_in_browser.assert_awaited_once()
    bot.start.assert_awaited_once_with("test-token")
    bot.close.assert_awaited_once()


def test_registered_start_uses_receipt_guard():
    group = discord.SlashCommandGroup("sessao", "Sessão")
    commands = SimpleNamespace(start_with_discord_receipt=AsyncMock(return_value=SimpleNamespace(
        message="Bloqueado", next_action="Configure o termo", ephemeral=True
    )))
    store = DiscordTermReceiptStore(123, "v1")
    register_guarded_start(group, store, commands)
    guild = SimpleNamespace(id=1)
    context = SimpleNamespace(
        guild=guild, author=SimpleNamespace(id=2, voice=None), respond=AsyncMock()
    )
    asyncio.run(group.subcommands[0].callback(context))
    commands.start_with_discord_receipt.assert_awaited_once_with(guild, store, "", "2", False)
    assert context.respond.await_args.kwargs["ephemeral"] is True


def test_unconfigured_capture_is_blocked():
    group = discord.SlashCommandGroup("sessao", "Sessão")
    register_guarded_start(group, DiscordTermReceiptStore(123, "v1"), None)
    context = SimpleNamespace(guild=SimpleNamespace(id=1), respond=AsyncMock())
    asyncio.run(group.subcommands[0].callback(context))
    assert context.respond.await_args.kwargs["ephemeral"] is True
    assert "não está disponível" in context.respond.await_args.args[0]
