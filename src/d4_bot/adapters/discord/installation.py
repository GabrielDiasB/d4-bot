"""Server bot-addition term; unrelated to desktop installation or operator sign-in."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

import discord

from d4_bot.domain.recording_policy import TermAcceptance


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


def discord_identity_request(path: str, access_token: str) -> object:
    """Read a fixed Discord identity endpoint without logging or persisting credentials."""
    if path != "/users/@me" and not path.startswith("/users/@me/guilds?"):
        raise ValueError("Unsupported Discord identity endpoint")
    request = Request(
        f"https://discord.com/api/v10{path}",
        headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
    )
    opener = build_opener(_RejectRedirects())
    with opener.open(request, timeout=10) as response:
        payload = response.read(2_000_001)
    if len(payload) > 2_000_000:
        raise ValueError("Discord identity response too large")
    return json.loads(payload)


class DiscordAdministratorVerifier:
    """Check the authenticated user's guild permissions, not a caller-provided admin flag."""

    def __init__(
        self,
        access_token: Callable[[], str | None],
        request: Callable[[str, str], object] = discord_identity_request,
    ) -> None:
        self._access_token = access_token
        self._request = request

    def __call__(self, guild_id: str, admin_id: str) -> bool:
        try:
            token = self._access_token()
            if not token:
                return False
            identity = self._request("/users/@me", token)
            if not isinstance(identity, dict) or identity.get("id") != admin_id:
                return False
            after = ""
            while True:
                params = {"limit": "200"}
                if after:
                    params["after"] = after
                guilds = self._request(f"/users/@me/guilds?{urlencode(params)}", token)
                if not isinstance(guilds, list):
                    return False
                for guild in guilds:
                    if not isinstance(guild, dict):
                        return False
                    if guild.get("id") == guild_id:
                        if guild.get("owner") is True:
                            return True
                        try:
                            return bool(int(guild.get("permissions", "0")) & 8)
                        except (TypeError, ValueError):
                            return False
                if len(guilds) < 200 or not isinstance(guilds[-1], dict):
                    return False
                next_after = guilds[-1].get("id")
                if (
                    not isinstance(next_after, str)
                    or not next_after.isdecimal()
                    or next_after == after
                ):
                    return False
                after = next_after
        except (OSError, HTTPError, URLError, ValueError, TypeError):
            return False


class DiscordUser(Protocol):
    id: int


class DiscordGuild(Protocol):
    id: int


class DiscordReceiptMessage(Protocol):
    id: int
    guild: DiscordGuild
    author: DiscordUser
    content: str
    pinned: bool

    async def pin(self) -> None: ...


class DiscordReceiptChannel(Protocol):
    id: int
    guild: DiscordGuild

    async def send(self, content: str) -> DiscordReceiptMessage: ...
    async def fetch_message(self, message_id: int) -> DiscordReceiptMessage: ...
    async def pins(self) -> list[DiscordReceiptMessage]: ...


class DiscordReceiptGuild(Protocol):
    id: int
    text_channels: list[DiscordReceiptChannel]


class DiscordTermReceiptStore:
    """Publish and verify a bot-authored, pinned Discord message as acceptance evidence.

    Callers must persist/discover the channel and message IDs and use `read` on every
    authorization; a local acceptance cache is not authoritative.
    """

    _PREFIX = "D4_BOT_SERVER_TERM_V1\n"

    def __init__(self, bot_user_id: int, term_version: str) -> None:
        self.bot_user_id = bot_user_id
        self.term_version = term_version

    @classmethod
    def serialize(cls, acceptance: TermAcceptance) -> str:
        return cls._PREFIX + json.dumps(
            {
                "guild_id": acceptance.guild_id,
                "admin_id": acceptance.admin_id,
                "accepted_at": acceptance.accepted_at,
                "term_version": acceptance.term_version,
            },
            sort_keys=True,
            separators=(",", ":"),
        )

    def _valid(self, acceptance: TermAcceptance, guild_id: int) -> bool:
        try:
            accepted_at = datetime.fromisoformat(acceptance.accepted_at)
        except ValueError:
            return False
        return (
            acceptance.guild_id == str(guild_id)
            and acceptance.admin_id.isdecimal()
            and acceptance.term_version == self.term_version
            and accepted_at.utcoffset() is not None
        )

    async def publish(
        self, channel: DiscordReceiptChannel, acceptance: TermAcceptance
    ) -> tuple[int, int]:
        if not self._valid(acceptance, channel.guild.id):
            raise ValueError("Invalid Discord term acceptance")
        message = await channel.send(self.serialize(acceptance))
        if message.author.id != self.bot_user_id or message.guild.id != channel.guild.id:
            raise ValueError("Discord receipt identity mismatch")
        await message.pin()
        return channel.id, message.id

    async def read(self, channel: DiscordReceiptChannel, message_id: int) -> TermAcceptance | None:
        try:
            message = await channel.fetch_message(message_id)
            if (
                message.id != message_id
                or message.guild.id != channel.guild.id
                or message.author.id != self.bot_user_id
                or not message.pinned
                or not message.content.startswith(self._PREFIX)
            ):
                return None
            data = json.loads(message.content[len(self._PREFIX) :])
            if not isinstance(data, dict) or set(data) != {
                "guild_id",
                "admin_id",
                "accepted_at",
                "term_version",
            }:
                return None
            acceptance = TermAcceptance(**data)
            return acceptance if self._valid(acceptance, channel.guild.id) else None
        except (discord.HTTPException, OSError, ValueError, TypeError, AttributeError):
            return None

    async def discover(self, guild: DiscordReceiptGuild) -> TermAcceptance | None:
        """Find the current receipt in Discord, without relying on local installation state."""
        accepted: list[TermAcceptance] = []
        try:
            for channel in guild.text_channels:
                if channel.guild.id != guild.id:
                    continue
                for message in await channel.pins():
                    acceptance = await self.read(channel, message.id)
                    if acceptance is not None:
                        accepted.append(acceptance)
        except (discord.HTTPException, OSError, ValueError, TypeError, AttributeError):
            return None
        if not accepted:
            return None
        return max(accepted, key=lambda acceptance: datetime.fromisoformat(acceptance.accepted_at))


async def accept_discord_term(
    interaction: discord.Interaction, store: DiscordTermReceiptStore, term_version: str
) -> None:
    """Accept only an authenticated guild owner's or administrator's button interaction."""
    guild = interaction.guild
    user = interaction.user
    channel = interaction.channel
    permissions = getattr(user, "guild_permissions", None)
    authorized = (
        guild is not None
        and user is not None
        and channel is not None
        and getattr(channel, "guild", None) is not None
        and channel.guild.id == guild.id
        and (user.id == guild.owner_id or getattr(permissions, "administrator", False) is True)
    )
    if not authorized or guild is None or user is None or channel is None:
        await interaction.response.send_message(
            "Somente o proprietário ou administrador deste servidor pode aceitar o termo.",
            ephemeral=True,
        )
        return
    await interaction.response.defer(ephemeral=True)
    acceptance = TermAcceptance(
        str(guild.id), str(user.id), datetime.now(UTC).isoformat(), term_version
    )
    try:
        await store.publish(cast(DiscordReceiptChannel, channel), acceptance)
    except (discord.HTTPException, OSError, ValueError, TypeError, AttributeError):
        await interaction.followup.send(
            "Não foi possível registrar o aceite. Confira as permissões do bot no canal.",
            ephemeral=True,
        )
        return
    await interaction.followup.send(
        "Aceite registrado no Discord. A gravação depende das demais verificações do servidor.",
        ephemeral=True,
    )


class ServerTermView(discord.ui.View):
    """Explicit, server-wide acceptance; the view expires if it is not used."""

    def __init__(self, store: DiscordTermReceiptStore, term_version: str) -> None:
        super().__init__(timeout=300)
        self._receipt_store = store
        self._term_version = term_version

    @discord.ui.button(label="Aceito em nome do servidor", style=discord.ButtonStyle.primary)
    async def accept_button(
        self, button: discord.ui.Button[ServerTermView], interaction: discord.Interaction
    ) -> None:
        await accept_discord_term(interaction, self._receipt_store, self._term_version)


def register_server_configuration(
    group: discord.SlashCommandGroup, store: DiscordTermReceiptStore, term_version: str
) -> None:
    """Add `/d4 configurar` to an existing command group without creating a new channel."""

    async def configure(ctx: discord.ApplicationContext) -> None:
        if ctx.guild is None:
            await ctx.respond("Use este comando em um servidor Discord.", ephemeral=True)
            return
        user = ctx.author
        permissions = getattr(user, "guild_permissions", None)
        if (
            user.id != ctx.guild.owner_id
            and getattr(permissions, "administrator", False) is not True
        ):
            await ctx.respond(
                "Somente o proprietário ou administrador deste servidor pode configurar o termo.",
                ephemeral=True,
            )
            return
        await ctx.respond(
            InstallationService.responsibility_term,
            view=ServerTermView(store, term_version),
            ephemeral=True,
        )

    group.command(name="configurar", description="Apresentar o termo do servidor")(configure)


class InstallationService:
    """Text shown only in the server configuration flow, never in operator sign-in."""

    responsibility_term = (
        "Ao adicionar o bot, o servidor é responsável por obter as permissões necessárias "
        "dos participantes para gravação e processamento das sessões."
    )
