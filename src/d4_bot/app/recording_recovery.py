"""Turns app or voice failure into a preserved, announced interrupted session."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class InterruptibleRecording(Protocol):
    @property
    def active(self) -> bool: ...
    def stop(self, reason: str) -> object: ...


class RecordingRecovery:
    def __init__(
        self, recording: InterruptibleRecording, announce: Callable[[str, str], None]
    ) -> None:
        self._recording = recording
        self._announce = announce

    def interrupt(self, reason: str = "application_or_voice_failure") -> bool:
        if not self._recording.active:
            return False
        self._recording.stop("interrupted")
        self._announce(
            "RECORDING_INTERRUPTED",
            "A gravação foi interrompida; arquivos recuperáveis foram preservados.",
        )
        return True
