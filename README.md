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

## Login local do operador

Para preparar o login Discord, registre uma URI de redirecionamento HTTP em loopback
(`127.0.0.1`) na aplicação Discord e configure `D4_OAUTH_CLIENT_ID`,
`D4_OAUTH_REDIRECT_URI` e `D4_ARCHIVE_DB` antes de iniciar `d4-bot`. O token do bot
deve estar no cofre do sistema sob o serviço `d4-bot` e a chave `discord.bot_token`.
O aplicativo abre o navegador, solicita somente a identidade Discord e encerra o
vínculo local ao sair. O registro de aceite do servidor continua separado do login.

No MVP, mantenha apenas uma instalação ativa por conta Discord. Com mais de uma,
não há garantia sobre qual receberá o comando; a captura ainda depende das demais
tarefas da fase 3.

