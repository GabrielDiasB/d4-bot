"""DAVE/Opus gateway boundary. A real SDK transport is injected only after E2E validation."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime

from d4_bot.app.dtos import VoiceEvent, VoiceEventKind


@dataclass(frozen=True, slots=True)
class VoiceHandle:
    session_id: str
    channel_id: str


class DaveVoiceRecording:
    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue[VoiceEvent | None]] = {}

    def start(self, session_id: str, channel_id: str) -> str:
        self._queues[session_id] = asyncio.Queue()
        return session_id

    def stop(self, handle: str, reason: str) -> None:
        if queue := self._queues.get(handle):
            queue.put_nowait(None)

    async def events(self, handle: str) -> AsyncIterator[VoiceEvent]:
        queue = self._queues[handle]
        while (event := await queue.get()) is not None:
            yield event

    def publish_pcm(self, session_id: str, ssrc: int, participant_id: str, pcm: bytes) -> None:
        """Called by the validated DAVE transport after decryption and Opus decoding."""
        self._queues[session_id].put_nowait(
            VoiceEvent(
                session_id,
                ssrc,
                participant_id,
                VoiceEventKind.PCM,
                datetime.now(UTC),
                pcm,
            )
        )
