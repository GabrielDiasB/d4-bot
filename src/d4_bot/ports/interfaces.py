"""Protocols that keep domain code independent of infrastructure."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Sequence
from typing import Protocol

from d4_bot.app.dtos import Evidence, JobProgress, VoiceEvent


class RecordingPort(Protocol):
    def start(self, session_id: str, channel_id: str) -> str: ...
    def stop(self, handle: str, reason: str) -> None: ...
    def events(self, handle: str) -> AsyncIterator[VoiceEvent]: ...


class ArchivePort(Protocol):
    def begin_session(self, session: object) -> None: ...
    def commit_artifact(self, partial: str, final: str, metadata: object) -> str: ...
    def search(
        self, campaign_id: str, query_vector: Sequence[float], limit: int, source_preference: str
    ) -> list[Evidence]: ...


class TranscriptionPort(Protocol):
    def transcribe(
        self, audio: str, model: str, progress: Callable[[JobProgress], None]
    ) -> object: ...


class EmbeddingPort(Protocol):
    def embed(self, texts: Sequence[str], model: str) -> list[list[float]]: ...


class LanguageModelPort(Protocol):
    def summarize(self, evidence: Sequence[Evidence], schema: str) -> object: ...
    def answer(self, question: str, evidence: Sequence[Evidence]) -> object: ...


class SecretStore(Protocol):
    def get(self, key: str) -> str | None: ...
    def put(self, key: str, secret: str) -> None: ...
