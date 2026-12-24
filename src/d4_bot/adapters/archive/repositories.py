"""Transactional repositories for core local archive metadata."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import cast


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

    def get_policy(self, guild_id: str) -> dict[str, str | list[str]] | None:
        row = self.connection.execute(
            "SELECT * FROM guild_policies WHERE guild_id=?", (guild_id,)
        ).fetchone()
        if row is None:
            return None
        return {
            "guild_id": str(row["guild_id"]),
            "mode": str(row["mode"]),
            "allowed_user_ids": cast(list[str], json.loads(str(row["allowed_user_ids"]))),
        }

    def accept_terms(
        self, guild_id: str, admin_id: str, accepted_at: str, term_version: str
    ) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO term_acceptances VALUES (?,?,?,?)",
                (guild_id, admin_id, accepted_at, term_version),
            )

    def get_terms(self, guild_id: str) -> dict[str, str] | None:
        row = self.connection.execute(
            "SELECT * FROM term_acceptances WHERE guild_id=?", (guild_id,)
        ).fetchone()
        if row is None:
            return None
        return {
            key: str(row[key]) for key in ("guild_id", "admin_id", "accepted_at", "term_version")
        }

    def save_operator_link(self, discord_user_id: str, linked_at: str, heartbeat_at: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO operator_links VALUES (1,?,?,?)",
                (discord_user_id, linked_at, heartbeat_at),
            )

    def heartbeat_operator_link(self, discord_user_id: str, heartbeat_at: str) -> bool:
        with self.connection:
            cursor = self.connection.execute(
                "UPDATE operator_links SET heartbeat_at=? WHERE singleton=1 AND discord_user_id=?",
                (heartbeat_at, discord_user_id),
            )
        return cursor.rowcount == 1

    def current_operator_link(self) -> dict[str, str] | None:
        row = self.connection.execute("SELECT * FROM operator_links WHERE singleton=1").fetchone()
        if row is None:
            return None
        return {key: str(row[key]) for key in ("discord_user_id", "linked_at", "heartbeat_at")}

    def create_session(self, values: tuple[str, ...]) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?)", values)

    def finish_session(self, session_id: str, ended_at: str, status: str) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE sessions SET ended_at=?, status=? WHERE id=?",
                (ended_at, status, session_id),
            )

    def create_job(self, values: tuple[str, str, str, str, float, str | None, str | None]) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO processing_jobs VALUES (?,?,?,?,?,?,?)", values)
