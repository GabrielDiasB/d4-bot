"""Installation-term persistence, performed before bot installation completes."""

from __future__ import annotations

from typing import Protocol

from d4_bot.domain.recording_policy import TermAcceptance


class InstallationRepository(Protocol):
    def accept_terms(
        self, guild_id: str, admin_id: str, accepted_at: str, term_version: str
    ) -> None: ...
    def get_terms(self, guild_id: str) -> dict[str, str] | None: ...


class InstallationService:
    def __init__(self, repository: InstallationRepository, term_version: str) -> None:
        self._repository = repository
        self._term_version = term_version

    def accept_responsibility_term(self, guild_id: str, admin_id: str, accepted_at: str) -> None:
        accept_terms = self._repository.accept_terms
        accept_terms(guild_id, admin_id, accepted_at, self._term_version)

    def accepted_term(self, guild_id: str) -> TermAcceptance | None:
        get_terms = self._repository.get_terms
        row = get_terms(guild_id)
        return None if row is None else TermAcceptance(**dict(row))
