"""Application entry point and deterministic lifecycle."""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable

import discord

from d4_bot.adapters.archive.repositories import ArchiveRepository
from d4_bot.adapters.archive.schema import connect, migrate
from d4_bot.adapters.discord.commands import register_guarded_start
from d4_bot.adapters.discord.installation import (
    DiscordTermReceiptStore,
    register_server_configuration,
)
from d4_bot.adapters.discord.operator_link import (
    DiscordOAuthLogin,
    OAuthIdentityLinker,
    OperatorLinkService,
)
from d4_bot.adapters.security.keyring_store import KeyringSecretStore

logger = logging.getLogger(__name__)
ShutdownCallback = Callable[[], Awaitable[None]]


class ApplicationLifecycle:
    """Coordinates shutdown callbacks registered by future infrastructure adapters."""

    def __init__(self) -> None:
        self._shutdown_callbacks: list[ShutdownCallback] = []
        self._closed = False

    def register_shutdown_callback(self, callback: ShutdownCallback) -> None:
        """Register a callback to run once, in reverse registration order."""
        if self._closed:
            raise RuntimeError("The application lifecycle is already closed.")
        self._shutdown_callbacks.append(callback)

    async def close(self) -> None:
        """Release registered resources without preventing later callbacks from running."""
        if self._closed:
            return
        self._closed = True
        failures: list[Exception] = []
        for callback in reversed(self._shutdown_callbacks):
            try:
                await callback()
            except Exception as error:  # pragma: no cover - depends on future adapters
                failures.append(error)
                logger.exception("Application resource shutdown failed")
        if failures:
            raise ExceptionGroup("Application shutdown failed", failures)


def create_configuration_bot() -> discord.Bot:
    """Expose server setup; recording commands are registered by their own adapter."""
    bot = discord.Bot(intents=discord.Intents.default())  # type: ignore[no-untyped-call]
    store = DiscordTermReceiptStore(bot_user_id=0, term_version="v1")
    group = discord.SlashCommandGroup("d4", "Configuração do servidor")
    register_server_configuration(group, store, "v1")
    bot.add_application_command(group)
    session_group = discord.SlashCommandGroup("sessao", "Gravação de sessão")
    register_guarded_start(session_group, store, None)
    bot.add_application_command(session_group)

    @bot.event
    async def on_ready() -> None:
        if bot.user is not None:
            store.bot_user_id = bot.user.id
        logger.info("Bot Discord conectado")

    return bot


async def run() -> None:
    """Connect the configuration bot using the token stored in the OS keyring."""
    lifecycle = ApplicationLifecycle()
    try:
        token = KeyringSecretStore().get("discord.bot_token")
        if not token:
            logger.error("Token do bot não encontrado no cofre do sistema.")
            return
        bot = create_configuration_bot()
        lifecycle.register_shutdown_callback(bot.close)
        client_id = os.environ.get("D4_OAUTH_CLIENT_ID")
        redirect_uri = os.environ.get("D4_OAUTH_REDIRECT_URI")
        archive_db = os.environ.get("D4_ARCHIVE_DB")
        if any((client_id, redirect_uri, archive_db)):
            if not all((client_id, redirect_uri, archive_db)):
                logger.error("Configure D4_OAUTH_CLIENT_ID, D4_OAUTH_REDIRECT_URI e D4_ARCHIVE_DB.")
                return
            assert client_id is not None and redirect_uri is not None and archive_db is not None
            connection = connect(archive_db)
            migrate(connection)
            links = OperatorLinkService(ArchiveRepository(connection))

            async def close_link() -> None:
                links.disconnect()
                connection.close()

            lifecycle.register_shutdown_callback(close_link)
            login = DiscordOAuthLogin(client_id, redirect_uri, OAuthIdentityLinker(links))
            try:
                await login.login_in_browser()
            except (OSError, ValueError, TimeoutError):
                logger.error("Não foi possível conectar a conta Discord do operador.")
                return
        await bot.start(token)
    finally:
        await lifecycle.close()


def main() -> None:
    """Start the local application shell."""
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run())


if __name__ == "__main__":
    main()
