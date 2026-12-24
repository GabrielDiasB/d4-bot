"""Pure authorization rules for a consented, single local recording."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class PolicyMode(StrEnum):
    MEMBERS = "members"
    ALLOWLIST = "allowlist"


@dataclass(frozen=True, slots=True)
class GuildPolicy:
    guild_id: str
    mode: PolicyMode
    allowed_user_ids: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class TermAcceptance:
    guild_id: str
    admin_id: str
    accepted_at: str
    term_version: str


class RecordingPolicy:
    """Keeps server authorization independent from Discord and persistence."""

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
        if linked_operator_id != user_id:
            return "OPERATOR_NOT_LINKED"
        if not is_in_voice:
            return "AUTHOR_NOT_IN_VOICE"
        if has_active_recording:
            return "RECORDING_ALREADY_ACTIVE"
        if policy.mode is PolicyMode.ALLOWLIST and user_id not in policy.allowed_user_ids:
            return "OPERATOR_NOT_ALLOWED"
        return None
