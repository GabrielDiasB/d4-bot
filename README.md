# D4 Bot

Assistente local de sessões de RPG para Discord. O projeto mantém áudio, acervo e
processamento no computador do operador; a implementação funcional será entregue
incrementalmente conforme os artefatos aprovados em `specs/001-rpg-session-assistant/`.

## Desenvolvimento

Use Python 3.12 ou superior e instale os extras de desenvolvimento:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Os testes E2E do Discord são opt-in e nunca devem usar credenciais de produção.

