from d4_bot.app.recording_recovery import RecordingRecovery


class Recording:
    active = True

    def __init__(self) -> None:
        self.reason: str | None = None

    def stop(self, reason: str) -> None:
        self.reason = reason
        self.active = False


def test_interruption_stops_capture_and_announces() -> None:
    recording = Recording()
    notices: list[tuple[str, str]] = []
    recovery = RecordingRecovery(recording, lambda code, message: notices.append((code, message)))
    assert recovery.interrupt()
    assert recording.reason == "interrupted"
    assert notices[0][0] == "RECORDING_INTERRUPTED"
