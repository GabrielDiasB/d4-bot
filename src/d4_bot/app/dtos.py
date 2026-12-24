"""Immutable, content-safe values crossing application boundaries."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class VoiceEventKind(StrEnum):
    PCM = "pcm"
    MEMBER_JOINED = "member_joined"
    MEMBER_LEFT = "member_left"
    INTERRUPTED = "interrupted"


@dataclass(frozen=True, slots=True)
class VoiceEvent:
    session_id: str
    ssrc: int
    participant_id: str
    kind: VoiceEventKind
    occurred_at: datetime
    pcm: bytes | None = None


@dataclass(frozen=True, slots=True)
class JobProgress:
    session_id: str
    job_id: str
    completed: int
    total: int
    stage: str

    def __post_init__(self) -> None:
        if self.total < 0 or not 0 <= self.completed <= self.total:
            raise ValueError("Invalid progress range")


@dataclass(frozen=True, slots=True)
class SafeError:
    session_id: str | None
    code: str
    next_action: str


@dataclass(frozen=True, slots=True)
class Evidence:
    session_id: str
    source_type: str
    excerpt: str
    location_ms: int | None
    score: float
