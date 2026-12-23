"""OS keyring-backed secret storage; values are never logged or persisted elsewhere."""

from __future__ import annotations


class KeyringSecretStore:
    def __init__(self, service_name: str = "d4-bot") -> None:
        self.service_name = service_name

    def get(self, key: str) -> str | None:
        import keyring

        return keyring.get_password(self.service_name, key)

    def put(self, key: str, secret: str) -> None:
        import keyring

        keyring.set_password(self.service_name, key, secret)
