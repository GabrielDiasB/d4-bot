import wave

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
