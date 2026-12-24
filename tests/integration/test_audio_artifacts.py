import hashlib
import os
import subprocess
import sys
import wave

import pytest

from d4_bot.adapters.archive.audio_writer import ParticipantWavWriter


def test_wav_partial_fsync_rename_and_idempotent_finalization(tmp_path) -> None:
    final = tmp_path / "audios" / "p.wav"
    writer = ParticipantWavWriter(final)
    writer.open()
    writer.write(b"\x00\x00" * 160)
    first = writer.finalize()
    second = writer.finalize()
    assert final.exists()
    assert not writer.partial_path.exists()
    assert first == second
    assert first.duration_ms == 10
    with wave.open(str(final)) as audio:
        assert audio.getframerate() == 16_000


def test_failure_preserves_recoverable_partial_file(tmp_path) -> None:
    writer = ParticipantWavWriter(tmp_path / "p.wav")
    writer.open()
    writer.write(b"\x00\x00" * 8)
    partial = writer.preserve_partial()
    assert partial.exists()
    assert not writer.final_path.exists()


def test_finalization_syncs_partial_before_atomic_rename(tmp_path, monkeypatch) -> None:
    final = tmp_path / "p.wav"
    writer = ParticipantWavWriter(final)
    writer.open()
    writer.write(b"\x01\x00" * 160)
    events = []
    real_fsync, real_replace = os.fsync, os.replace

    def record_fsync(fd):
        events.append("fsync")
        return real_fsync(fd)

    def record_replace(source, destination):
        assert source == writer.partial_path and destination == final
        assert source.exists() and not destination.exists()
        events.append("rename")
        return real_replace(source, destination)

    monkeypatch.setattr(os, "fsync", record_fsync)
    monkeypatch.setattr(os, "replace", record_replace)
    artifact = writer.finalize()
    assert events[:2] == ["fsync", "rename"]
    if os.name == "posix":
        assert events == ["fsync", "rename", "fsync"]
    assert artifact.checksum == hashlib.sha256(final.read_bytes()).hexdigest()
    assert artifact.duration_ms == 10 and artifact.status == "complete"
    with wave.open(str(final), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 16000)
        assert wav.readframes(160) == b"\x01\x00" * 160


def test_fsync_failure_keeps_partial_and_does_not_publish_final(tmp_path, monkeypatch) -> None:
    final = tmp_path / "p.wav"
    writer = ParticipantWavWriter(final)
    writer.open()
    writer.write(b"\x01\x00" * 160)

    def fail_fsync(fd):
        raise OSError("simulated disk failure")

    monkeypatch.setattr(os, "fsync", fail_fsync)
    with pytest.raises(OSError, match="simulated disk failure"):
        writer.finalize()
    assert writer.partial_path.exists() and not final.exists()
    with wave.open(str(writer.partial_path), "rb") as wav:
        assert wav.readframes(160) == b"\x01\x00" * 160


def test_retry_after_rename_failure_publishes_preserved_partial(tmp_path, monkeypatch) -> None:
    final = tmp_path / "p.wav"
    writer = ParticipantWavWriter(final)
    writer.open()
    writer.write(b"\x01\x00" * 160)
    with monkeypatch.context() as patch:

        def fail_replace(source, destination):
            raise OSError("simulated rename failure")

        patch.setattr(os, "replace", fail_replace)
        with pytest.raises(OSError, match="simulated rename failure"):
            writer.finalize()
    assert writer.partial_path.exists() and not final.exists()
    artifact = writer.finalize()
    assert artifact.path == final and not writer.partial_path.exists()


def test_existing_final_with_different_content_is_not_treated_as_idempotent(tmp_path) -> None:
    final = tmp_path / "p.wav"
    original = ParticipantWavWriter(final)
    original.open()
    original.write(b"\x01\x00" * 160)
    original.finalize()
    original_bytes = final.read_bytes()
    other = ParticipantWavWriter(final)
    other.open()
    other.write(b"\x02\x00" * 160)
    try:
        other.finalize()
    except (ValueError, FileExistsError):
        rejected = True
    else:
        rejected = False
    assert rejected, "different content must not be accepted as an idempotent commit"
    assert final.read_bytes() == original_bytes
    assert other.partial_path.exists()


def test_abrupt_process_exit_preserves_existing_complete_file(tmp_path) -> None:
    completed = tmp_path / "completed.wav"
    writer = ParticipantWavWriter(completed)
    writer.open()
    writer.write(b"\x02\x00" * 160)
    writer.finalize()
    original = completed.read_bytes()
    final = tmp_path / "interrupted.wav"
    script = (
        "import os, sys\n"
        "from pathlib import Path\n"
        "from d4_bot.adapters.archive.audio_writer import ParticipantWavWriter\n"
        "writer = ParticipantWavWriter(Path(sys.argv[1]))\n"
        "writer.open()\n"
        "writer.write(b'\\x01\\x00' * 160)\n"
        "os._exit(0)\n"
    )
    subprocess.run([sys.executable, "-c", script, str(final)], check=True)
    partial = final.with_suffix(".wav.partial")
    assert partial.exists() and not final.exists()
    assert completed.read_bytes() == original
