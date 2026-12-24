"""Pure state machines for sessions, artifacts and processing jobs."""

from __future__ import annotations

from enum import StrEnum


class SessionState(StrEnum):
    PENDING = "pending"
    RECORDING = "recording"
    RECORDED = "recorded"
    TRANSCRIBING = "transcribing"
    TRANSCRIBED = "transcribed"
    SUMMARIZING = "summarizing"
    SUMMARIZED = "summarized"
    INTERRUPTED = "interrupted"
    FAILED = "failed"


class ArtifactState(StrEnum):
    PARTIAL = "partial"
    COMPLETE = "complete"
    FAILED = "failed"
    MISSING = "missing"


class JobState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


_SESSION: dict[SessionState, frozenset[SessionState]] = {
    SessionState.PENDING: frozenset({SessionState.RECORDING}),
    SessionState.RECORDING: frozenset({SessionState.RECORDED, SessionState.INTERRUPTED}),
    SessionState.RECORDED: frozenset({SessionState.TRANSCRIBING, SessionState.FAILED}),
    SessionState.TRANSCRIBING: frozenset({SessionState.TRANSCRIBED, SessionState.FAILED}),
    SessionState.TRANSCRIBED: frozenset({SessionState.SUMMARIZING}),
    SessionState.SUMMARIZING: frozenset({SessionState.SUMMARIZED, SessionState.FAILED}),
    SessionState.FAILED: frozenset({SessionState.TRANSCRIBING, SessionState.SUMMARIZING}),
    SessionState.INTERRUPTED: frozenset(),
    SessionState.SUMMARIZED: frozenset(),
}
_ARTIFACT = {
    ArtifactState.PARTIAL: frozenset({ArtifactState.COMPLETE, ArtifactState.FAILED}),
    ArtifactState.COMPLETE: frozenset({ArtifactState.MISSING}),
    ArtifactState.FAILED: frozenset(),
    ArtifactState.MISSING: frozenset(),
}
_JOB = {
    JobState.QUEUED: frozenset({JobState.RUNNING, JobState.CANCELLED}),
    JobState.RUNNING: frozenset({JobState.COMPLETED, JobState.FAILED, JobState.CANCELLED}),
    JobState.FAILED: frozenset({JobState.QUEUED}),
    JobState.CANCELLED: frozenset({JobState.QUEUED}),
    JobState.COMPLETED: frozenset(),
}


def transition(current: StrEnum, target: StrEnum) -> StrEnum:
    if isinstance(current, SessionState) and isinstance(target, SessionState):
        allowed: frozenset[StrEnum] = _SESSION[current]
    elif isinstance(current, ArtifactState) and isinstance(target, ArtifactState):
        allowed = _ARTIFACT[current]
    elif isinstance(current, JobState) and isinstance(target, JobState):
        allowed = _JOB[current]
    else:
        raise ValueError(f"Invalid transition: {current} -> {target}")
    if target not in allowed:
        raise ValueError(f"Invalid transition: {current} -> {target}")
    return target
