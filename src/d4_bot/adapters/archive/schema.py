"""SQLite schema and forward-only migrations for the local archive."""

from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 2
_DDL = """
CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS campaigns(id TEXT PRIMARY KEY,name TEXT NOT NULL,archive_root TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS guild_policies(guild_id TEXT PRIMARY KEY,mode TEXT NOT NULL,allowed_user_ids TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS term_acceptances(guild_id TEXT PRIMARY KEY,admin_id TEXT NOT NULL,accepted_at TEXT NOT NULL,term_version TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS character_assignments(campaign_id TEXT NOT NULL,user_id TEXT NOT NULL,character_name TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(campaign_id,user_id));
CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,guild_id TEXT NOT NULL,channel_id TEXT NOT NULL,started_at TEXT NOT NULL,ended_at TEXT,status TEXT NOT NULL,recorder_user_id TEXT NOT NULL,archive_key TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS session_participants(id INTEGER PRIMARY KEY,session_id TEXT NOT NULL,user_id TEXT NOT NULL,display_name_snapshot TEXT NOT NULL,ssrc INTEGER NOT NULL,joined_at TEXT NOT NULL,left_at TEXT);
CREATE TABLE IF NOT EXISTS audio_artifacts(id INTEGER PRIMARY KEY,session_id TEXT NOT NULL,participant_id INTEGER NOT NULL,path TEXT NOT NULL,checksum TEXT,status TEXT NOT NULL,duration_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS transcripts(id INTEGER PRIMARY KEY,audio_id INTEGER NOT NULL,path TEXT NOT NULL,model_id TEXT NOT NULL,status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS segments(id INTEGER PRIMARY KEY,transcript_id INTEGER NOT NULL,start_ms INTEGER NOT NULL,end_ms INTEGER NOT NULL,text TEXT NOT NULL,confidence REAL,uncertain INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS session_summaries(session_id TEXT PRIMARY KEY,path TEXT NOT NULL,model_id TEXT NOT NULL,status TEXT NOT NULL,evidence_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS knowledge_chunks(id INTEGER PRIMARY KEY,campaign_id TEXT NOT NULL,source_type TEXT NOT NULL,source_id TEXT NOT NULL,session_id TEXT NOT NULL,text TEXT NOT NULL,hash TEXT NOT NULL,embedding_model_id TEXT NOT NULL,state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS processing_jobs(id TEXT PRIMARY KEY,session_id TEXT NOT NULL,kind TEXT NOT NULL,status TEXT NOT NULL,progress REAL NOT NULL,error_code TEXT,checkpoint TEXT);
CREATE TABLE IF NOT EXISTS operator_links(singleton INTEGER PRIMARY KEY CHECK(singleton=1),discord_user_id TEXT NOT NULL,linked_at TEXT NOT NULL,heartbeat_at TEXT NOT NULL);
"""


def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    with conn:
        conn.executescript(_DDL)
        conn.execute("INSERT OR IGNORE INTO schema_migrations VALUES (?)", (SCHEMA_VERSION,))
