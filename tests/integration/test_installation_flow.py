from d4_bot.adapters.discord.installation import InstallationService


def test_term_explains_server_responsibility():
    text = InstallationService.responsibility_term.lower()
    assert "servidor" in text and "permissões" in text and "gravação" in text
    assert "processamento" in text
