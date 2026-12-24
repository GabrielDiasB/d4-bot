"""Shared test fixtures; samples here are synthetic and consent-free."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


@dataclass
class RecordingPortDouble:
    """Minimal in-memory recording boundary for tests that do not use Discord."""

    started_sessions: list[tuple[str, str]] = field(default_factory=list)
    stopped_handles: list[tuple[str, str]] = field(default_factory=list)

    def start(self, session_id: str, channel_id: str) -> str:
        self.started_sessions.append((session_id, channel_id))
        return session_id

    def stop(self, handle: str, reason: str) -> None:
        self.stopped_handles.append((handle, reason))


@pytest.fixture
def consented_audio_pcm() -> bytes:
    """A short, silent mono 16 kHz PCM fixture with no personal data."""
    return b"\x00\x00" * 160


@pytest.fixture
def temporary_archive_root() -> Iterator[Path]:
    """Yield an isolated filesystem location for archive tests."""
    with TemporaryDirectory(prefix="d4-bot-test-") as directory:
        yield Path(directory)


@pytest.fixture
def recording_port_double() -> RecordingPortDouble:
    """Provide a deterministic, in-memory recording-port substitute."""
    return RecordingPortDouble()
