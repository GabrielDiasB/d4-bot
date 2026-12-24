from unittest.mock import Mock

import pytest

from d4_bot.adapters.discord.installation import DiscordAdministratorVerifier


def test_administrator_is_verified_using_authenticated_discord_identity():
    request = Mock(side_effect=[{"id": "admin"}, [{"id": "guild", "permissions": "8"}]])
    verifier = DiscordAdministratorVerifier(lambda: "access-token", request)
    assert verifier("guild", "admin")
    assert request.call_args_list[0].args == ("/users/@me", "access-token")
    assert request.call_args_list[1].args == ("/users/@me/guilds?limit=200", "access-token")


@pytest.mark.parametrize(
    "identity,guilds,expected",
    [
        ({"id": "other"}, [{"id": "guild", "permissions": "8"}], False),
        ({"id": "admin"}, [{"id": "guild", "permissions": "32"}], False),
        ({"id": "admin"}, [{"id": "other", "permissions": "8"}], False),
        ({"id": "admin"}, [{"id": "guild", "permissions": "0", "owner": True}], True),
        ({"id": "admin"}, [{"id": "guild", "permissions": "invalid"}], False),
    ],
)
def test_invalid_or_non_admin_identity_is_not_accepted(identity, guilds, expected):
    request = Mock(side_effect=[identity, guilds])
    assert DiscordAdministratorVerifier(lambda: "token", request)("guild", "admin") is expected


def test_missing_token_and_api_errors_fail_closed():
    request = Mock(side_effect=OSError("private access-token"))
    assert not DiscordAdministratorVerifier(lambda: None, request)("guild", "admin")
    request.assert_not_called()
    assert not DiscordAdministratorVerifier(lambda: "token", request)("guild", "admin")


def test_guild_list_is_paginated():
    first_page = [{"id": str(i), "permissions": "0"} for i in range(1, 201)]
    request = Mock(side_effect=[{"id": "admin"}, first_page, [{"id": "guild", "permissions": "8"}]])
    verifier = DiscordAdministratorVerifier(lambda: "token", request)
    assert verifier("guild", "admin")
    assert request.call_args.args == ("/users/@me/guilds?limit=200&after=200", "token")
