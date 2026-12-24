from d4_bot.adapters.archive.repositories import ArchiveRepository
from d4_bot.adapters.archive.schema import connect, migrate
from d4_bot.adapters.discord.commands import DiscordCommands
from d4_bot.adapters.discord.installation import InstallationService
from d4_bot.adapters.discord.operator_link import OperatorLinkService
from d4_bot.app.record_session import RecordSession


class Port:
    def start(self, session_id: str, channel_id: str) -> str:
        return session_id

    def stop(self, handle: str, reason: str) -> None:
        pass


def test_term_policy_and_link_are_required_for_start(tmp_path) -> None:
    conn = connect(str(tmp_path / "db.sqlite3"))
    migrate(conn)
    repo = ArchiveRepository(conn)
    recording = RecordSession(Port(), repo)
    commands = DiscordCommands(recording, repo, lambda: "campaign")
    assert commands.start("guild", "voice", "operator", True).code == "TERM_NOT_ACCEPTED"
    InstallationService(repo, "v1").accept_responsibility_term("guild", "admin", "now")
    repo.save_policy("guild", "allowlist", ["operator"])
    assert commands.start("guild", "voice", "operator", True).code == "OPERATOR_NOT_LINKED"
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    assert commands.start("guild", "voice", "operator", True).code == "RECORDING_STARTED"
    assert commands.stop("other").code == "OPERATOR_NOT_ALLOWED"
    assert commands.stop("operator").code == "RECORDING_STOPPED"


def test_only_admin_changes_policy_and_oauth_never_accepts_a_term(tmp_path) -> None:
    conn = connect(str(tmp_path / "db.sqlite3"))
    migrate(conn)
    repo = ArchiveRepository(conn)
    commands = DiscordCommands(RecordSession(Port(), repo), repo, lambda: "campaign")
    assert commands.set_policy("guild", False, "members", []).code == "ADMIN_REQUIRED"
    OperatorLinkService(repo).link_after_oauth("operator", "now")
    assert repo.get_terms("guild") is None
    assert commands.set_policy("guild", True, "members", []).code == "POLICY_UPDATED"
