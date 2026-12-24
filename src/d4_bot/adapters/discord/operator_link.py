"""Local operator link created after OAuth; it deliberately does not accept terms."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class OperatorLinkRepository(Protocol):
    def save_operator_link(
        self, discord_user_id: str, linked_at: str, heartbeat_at: str
    ) -> None: ...
    def heartbeat_operator_link(self, discord_user_id: str, heartbeat_at: str) -> bool: ...
    def current_operator_link(self) -> dict[str, str] | None: ...


@dataclass(frozen=True, slots=True)
class OperatorLink:
    discord_user_id: str
    linked_at: str
    heartbeat_at: str


class OperatorLinkService:
    def __init__(self, repository: OperatorLinkRepository) -> None:
        self._repository = repository

    def link_after_oauth(self, discord_user_id: str, now: str) -> OperatorLink:
        save = self._repository.save_operator_link
        save(discord_user_id, now, now)
        return OperatorLink(discord_user_id, now, now)

    def heartbeat(self, discord_user_id: str, now: str) -> bool:
        beat = self._repository.heartbeat_operator_link
        return bool(beat(discord_user_id, now))

    def linked_user_id(self) -> str | None:
        current = self._repository.current_operator_link
        row = current()
        return None if row is None else str(row["discord_user_id"])
