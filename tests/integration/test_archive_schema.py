from d4_bot.adapters.archive.repositories import ArchiveRepository, Campaign
from d4_bot.adapters.archive.schema import connect, migrate


def test_wal_migration_and_transactional_campaign(tmp_path) -> None:
    conn = connect(str(tmp_path / "d4.sqlite3"))
    migrate(conn)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    repo = ArchiveRepository(conn)
    repo.create_campaign(Campaign("c", "Campaign", str(tmp_path), "2026-01-01T00:00:00Z"))
    assert conn.execute("SELECT name FROM campaigns WHERE id='c'").fetchone()[0] == "Campaign"
