"""Transactional repositories for core local archive metadata."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Campaign:
    id: str
    name: str
    archive_root: str
    created_at: str


class ArchiveRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def create_campaign(self, c: Campaign) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO campaigns VALUES (?,?,?,?)",
                (c.id, c.name, c.archive_root, c.created_at),
            )

    def save_policy(self, guild_id: str, mode: str, allowed_user_ids: list[str]) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO guild_policies VALUES (?,?,?)",
                (guild_id, mode, json.dumps(allowed_user_ids)),
            )

    def accept_terms(
        self, guild_id: str, admin_id: str, accepted_at: str, term_version: str
    ) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO term_acceptances VALUES (?,?,?,?)",
                (guild_id, admin_id, accepted_at, term_version),
            )

    def create_session(self, values: tuple[str, ...]) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?)", values)

    def create_job(self, values: tuple[str, str, str, str, float, str | None, str | None]) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO processing_jobs VALUES (?,?,?,?,?,?,?)", values)
