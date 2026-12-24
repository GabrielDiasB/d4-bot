"""Content-safe command semantics; framework registration stays at this edge."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol, cast

import discord

from d4_bot.adapters.discord.installation import DiscordReceiptGuild, DiscordTermReceiptStore
from d4_bot.domain.recording_policy import GuildPolicy, PolicyMode, RecordingPolicy, TermAcceptance


@dataclass(frozen=True, slots=True)
class CommandReply:
    code: str
    message: str
    next_action: str
    ephemeral: bool = True


class RecordingController(Protocol):
    @property
    def active(self) -> bool: ...
    @property
    def recorder_user_id(self) -> str | None: ...
    def start(self, campaign_id: str, guild_id: str, channel_id: str, user_id: str) -> object: ...
    def stop(self, reason: str) -> object: ...


class CommandRepository(Protocol):
    def get_policy(self, guild_id: str) -> dict[str, str | list[str]] | None: ...
    def get_terms(self, guild_id: str) -> dict[str, str] | None: ...
    def current_operator_link(self) -> dict[str, str] | None: ...
    def save_policy(self, guild_id: str, mode: str, allowed_user_ids: list[str]) -> None: ...


class DiscordCommands:
    def __init__(
        self,
        recording: RecordingController,
        repository: CommandRepository,
        selected_campaign: Callable[[], str | None],
        validated_server_term: Callable[[str], TermAcceptance | None] | None = None,
        active_operator: Callable[[], str | None] | None = None,
    ) -> None:
        self._recording = recording
        self._repository = repository
        self._selected_campaign = selected_campaign
        self._validated_server_term = validated_server_term
        self._active_operator = active_operator

    def start(self, guild_id: str, channel_id: str, user_id: str, in_voice: bool) -> CommandReply:
        term = (
            self._validated_server_term(guild_id)
            if self._validated_server_term is not None
            else None
        )
        return self._start_with_term(guild_id, channel_id, user_id, in_voice, term)

    async def start_with_discord_receipt(
        self,
        guild: DiscordReceiptGuild,
        store: DiscordTermReceiptStore,
        channel_id: str,
        user_id: str,
        in_voice: bool,
    ) -> CommandReply:
        """Recheck the authoritative receipt immediately before each capture attempt."""
        term = await store.discover(guild)
        return self._start_with_term(str(guild.id), channel_id, user_id, in_voice, term)

    def _start_with_term(
        self, guild_id: str, channel_id: str, user_id: str, in_voice: bool,
        term: TermAcceptance | None,
    ) -> CommandReply:
        campaign_id = self._selected_campaign()
        if campaign_id is None:
            return CommandReply(
                "CAMPAIGN_NOT_SELECTED", "Selecione uma campanha no aplicativo.", "Select campaign"
            )
        policy_row = self._repository.get_policy(guild_id)
        policy = (
            None
            if policy_row is None
            else GuildPolicy(
                guild_id,
                PolicyMode(str(policy_row["mode"])),
                frozenset(cast(list[str], policy_row["allowed_user_ids"])),
            )
        )
        linked_user = self._active_operator() if self._active_operator is not None else None
        error = RecordingPolicy.may_record(
            policy, term, user_id, linked_user, in_voice, self._recording.active
        )
        if error:
            return CommandReply(
                error,
                "Não foi possível iniciar a gravação.",
                "Check the local app and server policy",
            )
        self._recording.start(campaign_id, guild_id, channel_id, user_id)
        return CommandReply(
            "RECORDING_STARTED", "Gravação iniciada.", "Use /sessao encerrar", False
        )

    def stop(self, user_id: str) -> CommandReply:
        if not self._recording.active:
            return CommandReply(
                "NO_ACTIVE_RECORDING", "Não há gravação ativa.", "Use /sessao iniciar"
            )
        if self._recording.recorder_user_id != user_id:
            return CommandReply(
                "OPERATOR_NOT_ALLOWED",
                "Você não controla esta gravação.",
                "Ask the recording operator",
            )
        self._recording.stop("normal")
        return CommandReply(
            "RECORDING_STOPPED",
            "Gravação encerrada e preservada.",
            "Process it in the local app",
            False,
        )

    def set_policy(
        self, guild_id: str, is_administrator: bool, mode: str, allowed: list[str]
    ) -> CommandReply:
        if not is_administrator:
            return CommandReply(
                "ADMIN_REQUIRED",
                "Apenas administradores alteram a política.",
                "Use an administrator account",
            )
        parsed = PolicyMode(mode)
        self._repository.save_policy(guild_id, parsed.value, allowed)
        return CommandReply(
            "POLICY_UPDATED", "Política atualizada.", "Review /sessao estado", False
        )


def register_guarded_start(
    group: discord.SlashCommandGroup,
    store: DiscordTermReceiptStore,
    commands: DiscordCommands | None,
) -> None:
    """Register a capture entry point that always rechecks the Discord receipt."""

    async def start(ctx: discord.ApplicationContext) -> None:
        guild = ctx.guild
        if guild is None:
            await ctx.respond("Use este comando em um servidor Discord.", ephemeral=True)
            return
        if commands is None:
            await ctx.respond(
                "A gravação ainda não está disponível. Conclua a configuração do aplicativo.",
                ephemeral=True,
            )
            return
        voice = getattr(ctx.author, "voice", None)
        channel = getattr(voice, "channel", None)
        reply = await commands.start_with_discord_receipt(
            cast(DiscordReceiptGuild, guild), store,
            str(channel.id) if channel is not None else "", str(ctx.author.id),
            channel is not None,
        )
        await ctx.respond(f"{reply.message} {reply.next_action}", ephemeral=reply.ephemeral)

    group.command(name="iniciar", description="Iniciar uma sessão")(start)
