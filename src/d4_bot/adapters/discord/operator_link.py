"""Local operator link after OAuth; no term is shown or accepted during app sign-in."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import secrets
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, build_opener

from d4_bot.adapters.discord.installation import _RejectRedirects, discord_identity_request


class OperatorLinkRepository(Protocol):
    def save_operator_link(
        self, discord_user_id: str, linked_at: str, heartbeat_at: str
    ) -> None: ...
    def heartbeat_operator_link(self, discord_user_id: str, heartbeat_at: str) -> bool: ...
    def current_operator_link(self) -> dict[str, str] | None: ...


@dataclass(frozen=True, slots=True)
class OperatorLink:
    discord_user_id: str
    linked_at: str
    heartbeat_at: str


class OperatorLinkService:
    def __init__(self, repository: OperatorLinkRepository) -> None:
        self._repository = repository
        self._active_user_id: str | None = None

    def link_after_oauth(self, discord_user_id: str, now: str) -> OperatorLink:
        save = self._repository.save_operator_link
        save(discord_user_id, now, now)
        self._active_user_id = discord_user_id
        return OperatorLink(discord_user_id, now, now)

    def heartbeat(self, discord_user_id: str, now: str) -> bool:
        if self._active_user_id != discord_user_id:
            return False
        beat = self._repository.heartbeat_operator_link
        updated = bool(beat(discord_user_id, now))
        if not updated:
            self._active_user_id = None
        return updated

    def linked_user_id(self) -> str | None:
        current = self._repository.current_operator_link
        row = current()
        if row is None or row["discord_user_id"] != self._active_user_id:
            return None
        return self._active_user_id

    def disconnect(self) -> None:
        """Invalidate this process's link; persisted metadata is not an active session."""
        self._active_user_id = None


class OAuthIdentityLinker:
    """Resolve the operator through Discord instead of trusting an asserted user ID."""

    def __init__(
        self,
        links: OperatorLinkService,
        request: Callable[[str, str], object] = discord_identity_request,
    ) -> None:
        self._links = links
        self._request = request

    def link(self, access_token: str, now: str) -> OperatorLink:
        if not access_token:
            raise ValueError("Discord login unavailable")
        try:
            identity = self._request("/users/@me", access_token)
        except (OSError, ValueError, TypeError):
            raise ValueError("Discord login unavailable") from None
        if not isinstance(identity, dict):
            raise ValueError("Discord identity unavailable")
        user_id = identity.get("id")
        if not isinstance(user_id, str) or not user_id.isascii() or not user_id.isdecimal():
            raise ValueError("Discord identity unavailable")
        return self._links.link_after_oauth(user_id, now)


class DiscordOAuthLogin:
    """Single-use authorization-code exchange with PKCE and state validation."""

    def __init__(self, client_id: str, redirect_uri: str, linker: OAuthIdentityLinker) -> None:
        redirect = urlsplit(redirect_uri)
        if (
            not client_id.isascii()
            or not client_id.isdecimal()
            or redirect.scheme != "http"
            or redirect.hostname != "127.0.0.1"
            or redirect.port is None
            or redirect.username is not None
            or redirect.password is not None
            or redirect.query
            or redirect.fragment
        ):
            raise ValueError("Invalid OAuth configuration")
        self._client_id = client_id
        self._redirect_uri = redirect_uri
        self._linker = linker
        self._state: str | None = None
        self._verifier: str | None = None

    def authorization_url(self) -> str:
        self._state = secrets.token_urlsafe(32)
        self._verifier = secrets.token_urlsafe(32)
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(self._verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        query = urlencode({
            "client_id": self._client_id,
            "response_type": "code",
            "redirect_uri": self._redirect_uri,
            "scope": "identify",
            "state": self._state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        })
        return f"https://discord.com/oauth2/authorize?{query}"

    def complete(self, callback_url: str, now: str) -> OperatorLink:
        state, verifier = self._state, self._verifier
        self._state = self._verifier = None
        callback = urlsplit(callback_url)
        registered = urlsplit(self._redirect_uri)
        query = parse_qs(callback.query, keep_blank_values=True)
        if (
            state is None or verifier is None
            or (callback.scheme, callback.netloc, callback.path)
            != (registered.scheme, registered.netloc, registered.path)
            or callback.fragment
            or len(query.get("state", [])) != 1
            or not secrets.compare_digest(query["state"][0], state)
            or len(query.get("code", [])) != 1
            or not query["code"][0]
        ):
            raise ValueError("Discord login could not be verified")
        body = urlencode({
            "client_id": self._client_id,
            "grant_type": "authorization_code",
            "code": query["code"][0],
            "redirect_uri": self._redirect_uri,
            "code_verifier": verifier,
        }).encode("ascii")
        request = Request(
            "https://discord.com/api/v10/oauth2/token", data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        try:
            with build_opener(_RejectRedirects()).open(request, timeout=10) as response:
                payload = response.read(1_000_001)
            if len(payload) > 1_000_000:
                raise ValueError("Response too large")
            result = json.loads(payload)
            token = result.get("access_token") if isinstance(result, dict) else None
            if not isinstance(token, str) or not token:
                raise ValueError("Missing token")
            return self._linker.link(token, now)
        except (OSError, ValueError, TypeError):
            raise ValueError("Discord login unavailable") from None

    async def login_in_browser(self, timeout: float = 180) -> OperatorLink:
        """Listen on the configured loopback URI for one browser authorization."""
        redirect = urlsplit(self._redirect_uri)
        loop = asyncio.get_running_loop()
        received: asyncio.Future[str] = loop.create_future()

        async def callback(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            try:
                line = await asyncio.wait_for(reader.readline(), timeout=5)
                if len(line) > 8192:
                    return
                parts = line.decode("ascii").strip().split(" ")
                if len(parts) != 3 or parts[0] != "GET":
                    return
                target = urlsplit(parts[1])
                if target.scheme or target.netloc or target.path != redirect.path:
                    return
                if not received.done():
                    received.set_result(self._redirect_uri + "?" + target.query)
                writer.write(
                    b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                    b"Cache-Control: no-store\r\nConnection: close\r\n\r\n"
                    b"Retorne ao aplicativo para concluir o login."
                )
                await writer.drain()
            except (OSError, UnicodeError, TimeoutError, ValueError):
                pass
            finally:
                writer.close()
                await writer.wait_closed()

        server = await asyncio.start_server(callback, "127.0.0.1", redirect.port, limit=8192)
        try:
            url = self.authorization_url()
            if not webbrowser.open(url):
                raise ValueError("Não foi possível abrir o navegador")
            callback_url = await asyncio.wait_for(received, timeout=timeout)
            return self.complete(callback_url, datetime.now(UTC).isoformat())
        finally:
            server.close()
            await server.wait_closed()
            self._state = self._verifier = None
