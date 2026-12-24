"""Use case coordinating a single capture and deterministic resource release."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from d4_bot.domain.states import SessionState
from d4_bot.ports.interfaces import RecordingPort


@dataclass(frozen=True, slots=True)
class RecordingSession:
    id: str
    campaign_id: str
    guild_id: str
    channel_id: str
    recorder_user_id: str
    archive_key: str
    started_at: str


class SessionRepository(Protocol):
    def create_session(self, values: tuple[str | None, ...]) -> None: ...
    def finish_session(self, session_id: str, ended_at: str, status: str) -> None: ...


class RecordSession:
    def __init__(
        self, recording_port: RecordingPort, repository: SessionRepository | None = None
    ) -> None:
        self._port = recording_port
        self._repository = repository
        self._session: RecordingSession | None = None
        self._handle: str | None = None

    @property
    def active(self) -> bool:
        return self._session is not None

    @property
    def recorder_user_id(self) -> str | None:
        return None if self._session is None else self._session.recorder_user_id

    def start(
        self, campaign_id: str, guild_id: str, channel_id: str, recorder_user_id: str
    ) -> RecordingSession:
        if self.active:
            raise RuntimeError("A recording is already active")
        now = datetime.now(UTC)
        session = RecordingSession(
            str(uuid4()),
            campaign_id,
            guild_id,
            channel_id,
            recorder_user_id,
            now.strftime("%Y%m%dT%H%M%SZ"),
            now.isoformat(),
        )
        self._handle = self._port.start(session.id, channel_id)
        self._session = session
        if self._repository is not None:
            self._repository.create_session(
                (
                    session.id,
                    campaign_id,
                    guild_id,
                    channel_id,
                    session.started_at,
                    None,
                    SessionState.RECORDING.value,
                    recorder_user_id,
                    session.archive_key,
                )
            )
        return session

    def stop(self, reason: str) -> RecordingSession | None:
        session, handle = self._session, self._handle
        if session is None or handle is None:
            return None
        self._port.stop(handle, reason)
        state = SessionState.RECORDED if reason == "normal" else SessionState.INTERRUPTED
        if self._repository is not None:
            self._repository.finish_session(session.id, datetime.now(UTC).isoformat(), state.value)
        self._session = None
        self._handle = None
        return session
