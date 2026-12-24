"""Framework-neutral view model for session status in the desktop application."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SessionStatusView:
    state: str
    controller_user_id: str | None
    next_action: str


def present_session_status(active: bool, controller_user_id: str | None) -> SessionStatusView:
    if active:
        return SessionStatusView(
            "recording", controller_user_id, "Use /sessao encerrar when finished"
        )
    return SessionStatusView("idle", None, "Select a campaign and use /sessao iniciar")
