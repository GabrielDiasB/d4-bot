"""Pure authorization rules for a consented, single local recording."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from d4_bot.domain.states import SessionState


class PolicyMode(StrEnum):
    MEMBERS = "members"
    ALLOWLIST = "allowlist"


@dataclass(frozen=True, slots=True)
class GuildPolicy:
    """`GuildPolicy.guild_id`, `mode` and `allowed_user_ids` in data-model.md."""

    guild_id: str
    mode: PolicyMode
    allowed_user_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.guild_id, str) or not self.guild_id.strip():
            raise ValueError("Guild identity is required")
        if not isinstance(self.mode, PolicyMode):
            raise ValueError("Invalid policy mode")
        if not isinstance(self.allowed_user_ids, frozenset) or any(
            not isinstance(user_id, str) or not user_id.strip() for user_id in self.allowed_user_ids
        ):
            raise ValueError("Invalid allowed user identity")


@dataclass(frozen=True, slots=True)
class TermAcceptance:
    """`TermAcceptance` fields: guild, administrator, acceptance time and term version."""

    guild_id: str
    admin_id: str
    accepted_at: str
    term_version: str

    def __post_init__(self) -> None:
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (self.guild_id, self.admin_id, self.accepted_at, self.term_version)
        ):
            raise ValueError("Complete term acceptance is required")


class RecordingPolicy:
    """Keeps server authorization independent from Discord and persistence."""

    @staticmethod
    def is_capture_active(status: SessionState) -> bool:
        """Only `Session.status=recording` occupies the local capture slot."""
        return status is SessionState.RECORDING

    @staticmethod
    def may_record(
        policy: GuildPolicy | None,
        term: TermAcceptance | None,
        user_id: str,
        linked_operator_id: str | None,
        is_in_voice: bool,
        has_active_recording: bool,
    ) -> str | None:
        if term is None:
            return "TERM_NOT_ACCEPTED"
        if policy is None:
            return "POLICY_NOT_CONFIGURED"
        if term.guild_id != policy.guild_id:
            return "TERM_NOT_ACCEPTED"
        # `Session.recorder_user_id` must be the individual linked to this application.
        if not user_id.strip() or linked_operator_id != user_id:
            return "OPERATOR_NOT_LINKED"
        if not is_in_voice:
            return "AUTHOR_NOT_IN_VOICE"
        if has_active_recording:
            return "RECORDING_ALREADY_ACTIVE"
        if policy.mode is PolicyMode.ALLOWLIST and user_id not in policy.allowed_user_ids:
            return "OPERATOR_NOT_ALLOWED"
        return None
