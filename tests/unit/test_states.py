import pytest

from d4_bot.domain.states import ArtifactState, JobState, SessionState, transition


def test_session_transitions_and_no_automatic_restart() -> None:
    assert transition(SessionState.PENDING, SessionState.RECORDING) is SessionState.RECORDING
    assert transition(SessionState.RECORDING, SessionState.INTERRUPTED) is SessionState.INTERRUPTED
    with pytest.raises(ValueError):
        transition(SessionState.INTERRUPTED, SessionState.RECORDING)


def test_invalid_artifact_and_job_transitions() -> None:
    with pytest.raises(ValueError):
        transition(ArtifactState.COMPLETE, ArtifactState.PARTIAL)
    assert transition(JobState.FAILED, JobState.QUEUED) is JobState.QUEUED
