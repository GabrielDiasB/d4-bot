import asyncio
import socket
from unittest.mock import Mock
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest

from d4_bot.adapters.archive.repositories import ArchiveRepository
from d4_bot.adapters.archive.schema import connect, migrate
from d4_bot.adapters.discord.operator_link import (
    DiscordOAuthLogin,
    OAuthIdentityLinker,
    OperatorLinkService,
)


def test_oauth_identity_is_resolved_from_discord_without_persisting_token(tmp_path):
    connection = connect(str(tmp_path / "archive.sqlite3"))
    try:
        migrate(connection)
        repo = ArchiveRepository(connection)
        request = Mock(return_value={"id": "123"})
        result = OAuthIdentityLinker(OperatorLinkService(repo), request).link(
            "private-token", "2026-12-23T10:00:00Z"
        )
        assert result.discord_user_id == "123"
        assert repo.current_operator_link()["discord_user_id"] == "123"
        assert "private-token" not in repr(repo.current_operator_link())
        assert repo.get_terms("123") is None
        request.assert_called_once_with("/users/@me", "private-token")
    finally:
        connection.close()


@pytest.mark.parametrize("identity", [None, {}, {"id": "invalid"}, {"id": 123}])
def test_invalid_discord_identity_does_not_create_link(identity):
    links = Mock()
    with pytest.raises(ValueError, match="Discord identity unavailable"):
        OAuthIdentityLinker(links, Mock(return_value=identity)).link("token", "now")
    links.link_after_oauth.assert_not_called()


def test_discord_failure_does_not_expose_token_or_link_operator():
    links = Mock()
    request = Mock(side_effect=OSError("private-token"))
    with pytest.raises(ValueError, match="Discord login unavailable") as error:
        OAuthIdentityLinker(links, request).link("private-token", "now")
    assert "private-token" not in str(error.value)
    links.link_after_oauth.assert_not_called()


def test_oauth_pkce_exchange_checks_state_and_links_discord_identity(monkeypatch):
    linker = Mock()
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = b'{"access_token":"test-token"}'
    opener = Mock()
    opener.open.return_value = response
    monkeypatch.setattr("d4_bot.adapters.discord.operator_link.build_opener", lambda _: opener)
    login = DiscordOAuthLogin("123", "http://127.0.0.1:8765/callback", linker)
    query = parse_qs(urlsplit(login.authorization_url()).query)
    assert query["scope"] == ["identify"]
    assert query["code_challenge_method"] == ["S256"]
    callback = "http://127.0.0.1:8765/callback?" + urlencode({
        "state": query["state"][0], "code": "test-code"
    })
    login.complete(callback, "now")
    request = opener.open.call_args.args[0]
    body = parse_qs(request.data.decode("ascii"))
    assert body["code"] == ["test-code"] and body["code_verifier"]
    linker.link.assert_called_once_with("test-token", "now")
    with pytest.raises(ValueError):
        login.complete(callback, "now")


def test_oauth_rejects_wrong_state_before_token_request(monkeypatch):
    opener = Mock()
    monkeypatch.setattr("d4_bot.adapters.discord.operator_link.build_opener", opener)
    login = DiscordOAuthLogin("123", "http://127.0.0.1:8765/callback", Mock())
    login.authorization_url()
    with pytest.raises(ValueError):
        login.complete("http://127.0.0.1:8765/callback?state=wrong&code=code", "now")
    opener.assert_not_called()


def test_persisted_link_is_not_active_after_restart_or_disconnect(tmp_path):
    connection = connect(str(tmp_path / "archive.sqlite3"))
    try:
        migrate(connection)
        repo = ArchiveRepository(connection)
        first = OperatorLinkService(repo)
        first.link_after_oauth("123", "now")
        assert first.linked_user_id() == "123"
        restarted = OperatorLinkService(repo)
        assert restarted.linked_user_id() is None
        assert not restarted.heartbeat("123", "later")
        first.disconnect()
        assert first.linked_user_id() is None
        assert not first.heartbeat("123", "later")
    finally:
        connection.close()


def test_browser_login_receives_callback_and_closes_listener(monkeypatch):
    async def scenario():
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        login = DiscordOAuthLogin("123", f"http://127.0.0.1:{port}/callback", Mock())
        result = Mock()
        complete = Mock(return_value=result)
        monkeypatch.setattr(login, "complete", complete)

        async def send_callback(state):
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(f"GET /callback?state={state}&code=ok HTTP/1.1\r\n\r\n".encode())
            await writer.drain()
            assert b"200 OK" in await reader.read()
            writer.close()
            await writer.wait_closed()

        def open_browser(url):
            state = parse_qs(urlsplit(url).query)["state"][0]
            asyncio.create_task(send_callback(state))
            return True

        monkeypatch.setattr("d4_bot.adapters.discord.operator_link.webbrowser.open", open_browser)
        assert await login.login_in_browser(timeout=2) is result
        assert "code=ok" in complete.call_args.args[0]
        with pytest.raises(OSError):
            await asyncio.open_connection("127.0.0.1", port)

    asyncio.run(scenario())
