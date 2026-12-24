import pytest

from d4_bot.domain.recording_policy import GuildPolicy, PolicyMode, RecordingPolicy, TermAcceptance
from d4_bot.domain.states import SessionState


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


def test_acceptance_must_belong_to_same_guild_as_policy() -> None:
    policy = GuildPolicy("guild-a", PolicyMode.MEMBERS)
    other_term = TermAcceptance("guild-b", "admin", "now", "v1")
    assert (
        RecordingPolicy.may_record(policy, other_term, "u", "u", True, False) == "TERM_NOT_ACCEPTED"
    )


@pytest.mark.parametrize("field", ["guild_id", "admin_id", "accepted_at", "term_version"])
def test_term_requires_complete_evidence(field: str) -> None:
    fields = {"guild_id": "g", "admin_id": "admin", "accepted_at": "now", "term_version": "v1"}
    fields[field] = " "
    with pytest.raises(ValueError):
        TermAcceptance(**fields)


def test_policy_rejects_invalid_mode_and_blank_identities() -> None:
    with pytest.raises(ValueError):
        GuildPolicy("g", "unknown")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        GuildPolicy(" ", PolicyMode.MEMBERS)
    with pytest.raises(ValueError):
        GuildPolicy("g", PolicyMode.ALLOWLIST, frozenset({""}))


def test_operator_identity_must_be_nonempty_and_linked() -> None:
    policy = GuildPolicy("g", PolicyMode.MEMBERS)
    term = TermAcceptance("g", "a", "now", "v1")
    assert RecordingPolicy.may_record(policy, term, "", "", True, False) == "OPERATOR_NOT_LINKED"
    assert (
        RecordingPolicy.may_record(policy, term, "u", "other", True, False) == "OPERATOR_NOT_LINKED"
    )


def test_session_status_controls_single_capture() -> None:
    assert RecordingPolicy.is_capture_active(SessionState.RECORDING)
    for state in SessionState:
        if state != SessionState.RECORDING:
            assert not RecordingPolicy.is_capture_active(state)
