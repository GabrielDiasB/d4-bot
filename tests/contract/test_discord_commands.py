from d4_bot.adapters.discord.commands import CommandReply


def test_operational_reply_is_ephemeral_and_does_not_expose_private_content() -> None:
    reply = CommandReply(
        "TERM_NOT_ACCEPTED", "Não foi possível iniciar a gravação.", "Check installation"
    )
    assert reply.ephemeral
    rendered = f"{reply.code} {reply.message} {reply.next_action}".lower()
    assert "token" not in rendered
    assert "audio" not in rendered
    assert "transcri" not in rendered


def test_success_reply_can_announce_only_recording_state() -> None:
    reply = CommandReply("RECORDING_STARTED", "Gravação iniciada.", "Use /sessao encerrar", False)
    assert not reply.ephemeral
    assert "gravação" in reply.message.lower()
