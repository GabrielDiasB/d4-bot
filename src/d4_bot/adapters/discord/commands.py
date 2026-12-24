"""Content-safe command semantics; framework registration stays at this edge."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol, cast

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
    ) -> None:
        self._recording = recording
        self._repository = repository
        self._selected_campaign = selected_campaign

    def start(self, guild_id: str, channel_id: str, user_id: str, in_voice: bool) -> CommandReply:
        campaign_id = self._selected_campaign()
        if campaign_id is None:
            return CommandReply(
                "CAMPAIGN_NOT_SELECTED", "Selecione uma campanha no aplicativo.", "Select campaign"
            )
        policy_row = self._repository.get_policy(guild_id)
        term_row = self._repository.get_terms(guild_id)
        policy = (
            None
            if policy_row is None
            else GuildPolicy(
                guild_id,
                PolicyMode(str(policy_row["mode"])),
                frozenset(cast(list[str], policy_row["allowed_user_ids"])),
            )
        )
        term = None if term_row is None else TermAcceptance(**dict(term_row))
        linked = self._repository.current_operator_link()
        linked_user = None if linked is None else str(linked["discord_user_id"])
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
