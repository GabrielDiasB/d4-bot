"""Real DAVE/Py-Cord gate, deliberately opt-in and never supplied with production secrets."""

import os

import pytest

pytestmark = pytest.mark.discord_e2e


@pytest.mark.skipif(
    not os.getenv("D4_DISCORD_E2E"), reason="set D4_DISCORD_E2E=1 with isolated Discord credentials"
)
def test_dave_two_simultaneous_speakers_requires_real_transport_validation() -> None:
    pytest.fail("Implement the credentialed DAVE transport validation before releasing capture.")
