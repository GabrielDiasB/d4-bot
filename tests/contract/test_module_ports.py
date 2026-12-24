from datetime import datetime

import pytest

from d4_bot.adapters.ai.model_installer import ManifestArtifact, ManifestInstaller
from d4_bot.app.dtos import JobProgress, SafeError, VoiceEvent, VoiceEventKind


def test_dtos_are_immutable_and_diagnostics_hold_no_content() -> None:
    event = VoiceEvent("s", 1, "p", VoiceEventKind.PCM, datetime.now())
    with pytest.raises(AttributeError):
        event.session_id = "other"  # type: ignore[misc]
    assert SafeError("s", "VOICE_UNAVAILABLE", "Reconnect voice").code == "VOICE_UNAVAILABLE"
    with pytest.raises(ValueError):
        JobProgress("s", "j", 2, 1, "work")


def test_manifest_rejects_unapproved_source(tmp_path) -> None:
    path = tmp_path / "model"
    path.write_bytes(b"safe")
    artifact = ManifestArtifact("x", "http://example.test/x", "1", "MIT", "0" * 64)
    with pytest.raises(ValueError):
        ManifestInstaller().verify(artifact, path)
