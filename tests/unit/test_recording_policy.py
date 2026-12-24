from d4_bot.domain.recording_policy import GuildPolicy, PolicyMode, RecordingPolicy, TermAcceptance


def test_allowlist_and_single_capture_are_enforced() -> None:
    policy = GuildPolicy("g", PolicyMode.ALLOWLIST, frozenset({"u"}))
    term = TermAcceptance("g", "a", "now", "v1")
    assert RecordingPolicy.may_record(policy, term, "u", "u", True, False) is None
    assert (
        RecordingPolicy.may_record(policy, term, "other", "other", True, False)
        == "OPERATOR_NOT_ALLOWED"
    )
    assert (
        RecordingPolicy.may_record(policy, term, "u", "u", True, True) == "RECORDING_ALREADY_ACTIVE"
    )
