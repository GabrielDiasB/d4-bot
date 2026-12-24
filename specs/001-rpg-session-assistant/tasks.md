---

description: "Tarefas executáveis para o Assistente de Sessões de RPG"
---

# Tasks: Assistente de Sessões de RPG

**Input**: Artefatos em `specs/001-rpg-session-assistant/`.

**Organização**: as tarefas são ordenadas por dependência e agrupadas por história para que cada incremento seja validável isoladamente. Testes são incluídos porque a especificação e a constituição os exigem.

## Phase 1: Setup (infraestrutura compartilhada)

**Distribuição e arquitetura futura**: as tarefas abaixo complementam as fases existentes; a
implantação em nuvem não integra o MVP e exige planejamento e aprovação próprios.

- [ ] T080 Avaliar e documentar compilação e instaladores Windows/Linux, licenças e limites de engenharia reversa em `specs/001-rpg-session-assistant/research.md`
- [ ] T081 Criar configuração de build compilado e instaladores sem fontes editáveis ou segredos em `pyproject.toml` e `packaging/`
- [ ] T082 Validar instalação, inicialização e inspeção dos pacotes Windows/Linux sem repositório, fontes editáveis ou credenciais em `tests/packaging/`
- [ ] T083 Revisar fronteiras de gravação, acervo e IA para adaptadores substituíveis sem infraestrutura remota em `src/d4_bot/ports/interfaces.py` e `specs/001-rpg-session-assistant/contracts/module-ports.md`

**Purpose**: criar o esqueleto Python e a base de qualidade local.

- [X] T001 Criar o projeto Python 3.12 e dependências de produção/teste em `pyproject.toml`
- [X] T002 Criar os pacotes modulares e os marcadores de testes em `src/d4_bot/{app,domain,ports,adapters,ui}/__init__.py` e `tests/{unit,integration,contract,e2e,fixtures}/__init__.py`
- [X] T003 [P] Configurar pytest, pytest-qt, Hypothesis e o marcador `discord_e2e` em `pyproject.toml`
- [X] T004 [P] Configurar lint, formatação e verificação de tipos em `pyproject.toml`
- [X] T005 [P] Criar fixtures de áudio consentido, diretório temporário e dublês de portas em `tests/conftest.py`
- [X] T006 Criar o ponto de entrada e o esqueleto de ciclo de vida do aplicativo, sem compor adaptadores ainda indisponíveis, em `src/d4_bot/bootstrap.py`

---

## Phase 2: Foundational (pré-requisitos bloqueadores)

**Purpose**: estabelecer domínio, portas, acervo seguro, observabilidade e ciclo de vida usados por todas as histórias.

**⚠️ CRITICAL**: concluir esta fase antes de iniciar qualquer história.

- [X] T007 [P] Definir DTOs imutáveis de eventos, progresso, erros seguros e evidência conforme `contracts/module-ports.md` em `src/d4_bot/app/dtos.py`
- [X] T008 [P] Definir estados e transições puras de sessão, artefato e job conforme `data-model.md` em `src/d4_bot/domain/states.py`
- [X] T009 [P] Definir as interfaces `RecordingPort`, `ArchivePort`, `TranscriptionPort`, `EmbeddingPort`, `LanguageModelPort` e `SecretStore` conforme `contracts/module-ports.md` em `src/d4_bot/ports/interfaces.py`
- [X] T010 [P] Implementar configuração inicial local, `SecretStore` baseado em keyring e instalador de manifesto para binários/modelos aprovados, validando origem, versão, licença e SHA-256 sem persistir segredos, em `src/d4_bot/adapters/security/keyring_store.py` e `src/d4_bot/adapters/ai/model_installer.py`
- [X] T011 [P] Implementar logs estruturados sem token, áudio ou transcrição em `src/d4_bot/app/observability.py`
- [X] T012 Criar o esquema SQLite/WAL e migrações para `Campaign`, `GuildPolicy`, `TermAcceptance`, `CharacterAssignment`, `Session`, `SessionParticipant`, `AudioArtifact`, `Transcript`, `Segment`, `SessionSummary`, `KnowledgeChunk` e `ProcessingJob`, citando `data-model.md` para cada campo dessas entidades, em `src/d4_bot/adapters/archive/schema.py`
- [X] T013 Implementar repositórios transacionais SQLite para campanhas, políticas, termos, sessões e jobs, respeitando os campos de `data-model.md` `Campaign.*`, `GuildPolicy.*`, `TermAcceptance.*`, `Session.*` e `ProcessingJob.*`, em `src/d4_bot/adapters/archive/repositories.py`
- [X] T014 Implementar criação/verificação da raiz do acervo, permissões restritas ao usuário local, ausência de exposição por rede e layout canônico em `src/d4_bot/adapters/archive/filesystem.py`
- [X] T015 Implementar supervisor para tarefas, conexões, arquivos e subprocessos com encerramento determinístico em `src/d4_bot/app/resource_supervisor.py`
- [X] T016 [P] Criar testes unitários para transições válidas/inválidas e não reinício automático em `tests/unit/test_states.py`
- [X] T017 [P] Criar testes de contrato para DTOs, portas, instalador de manifesto (origem/SHA-256/licença) e ausência de conteúdo privado em diagnósticos em `tests/contract/test_module_ports.py`
- [X] T018 Criar testes de integração para WAL, migração, transação e persistência local segura em `tests/integration/test_archive_schema.py`

**Checkpoint**: domínio, acervo e contratos estão disponíveis sem integração Discord, voz ou IA.

---

## Phase 3: User Story 1 - Registrar sessão consentida (Priority: P1) 🎯 MVP núcleo

**Goal**: permitir que um operador autorizado, com app local conectado, grave faixas WAV separadas por participante por meio dos comandos Discord.

**Independent Test**: em servidor de teste, após a aceitação de termo, um operador conectado inicia e encerra sessão; duas falas sobrepostas produzem WAVs separados e a interrupção preserva o recuperável.

- [X] T019 [US1] Provisionar manualmente a aplicação e o bot no Discord Developer Portal — criar Application/Bot, configurar intents, scopes OAuth2, permissões e redirect URI; guardar o token exclusivamente no cofre do SO conforme `README.md`
- [X] T020 [P] [US1] Criar teste de contrato da semântica dos comandos e diagnósticos sem conteúdo privado conforme `contracts/discord-commands.md` em `tests/contract/test_discord_commands.py`, incluindo `/d4 configurar`
- [X] T021 [P] [US1] Criar teste de integração para termo no Discord, descoberta entre instalações, política e autorização em `tests/integration/test_guild_authorization.py`
- [X] T022 [P] [US1] Criar teste de integração para WAV parcial, fsync/rename idempotente e recuperação após falha em `tests/integration/test_audio_artifacts.py`
- [X] T023 [P] [US1] Executar spike E2E opt-in de viabilidade DAVE/Py-Cord com dois falantes simultâneos; bloquear T028 e a liberação da captura se entrada, saída e áudio não funcionarem, em `tests/e2e/test_discord_recording.py`
- [X] T024 [US1] Implementar entidades e políticas de aceite, autorização, vínculo de operador e captura única, citando `data-model.md` `GuildPolicy.guild_id`, `GuildPolicy.mode`, `GuildPolicy.allowed_user_ids`, `TermAcceptance.guild_id`, `TermAcceptance.admin_id`, `TermAcceptance.accepted_at`, `TermAcceptance.term_version`, `Session.recorder_user_id` e `Session.status`, em `src/d4_bot/domain/recording_policy.py`
- [X] T025 [US1] Implementar `/d4 configurar` após adicionar o bot, aceitação explícita pelo proprietário/admin e registro autoritativo no Discord; bloquear captura se ausente, inválido ou inacessível, em `src/d4_bot/adapters/discord/installation.py`
- [X] T026 [US1] Implementar login OAuth individual e vínculo da instalação local à identidade Discord do operador em `src/d4_bot/adapters/discord/operator_link.py`, sem exigir exclusividade entre instalações
- [ ] T027 [US1] Implementar adaptador Py-Cord fixado, política por servidor, resolução da campanha selecionada no aplicativo e comandos `/sessao` e `/d4 politica` conforme `contracts/discord-commands.md` em `src/d4_bot/adapters/discord/commands.py`
- [ ] T028 [US1] Implementar adaptador de voz DAVE/Opus que publica `VoiceEvent` por SSRC em `src/d4_bot/adapters/discord/voice_recording.py`
- [ ] T029 [US1] Implementar escritor WAV por participante com `.partial`, fsync e rename, citando `data-model.md` `SessionParticipant.session_id`, `SessionParticipant.user_id`, `SessionParticipant.display_name_snapshot`, `SessionParticipant.ssrc`, `SessionParticipant.joined_at`, `SessionParticipant.left_at`, `AudioArtifact.session_id`, `AudioArtifact.participant_id`, `AudioArtifact.path`, `AudioArtifact.checksum`, `AudioArtifact.status` e `AudioArtifact.duration_ms`, em `src/d4_bot/adapters/archive/audio_writer.py`
- [ ] T030 [US1] Implementar caso de uso de iniciar/parar/interromper sessão e liberação de recursos, citando `data-model.md` `Session.id`, `Session.campaign_id`, `Session.guild_id`, `Session.channel_id`, `Session.started_at`, `Session.ended_at` e `Session.archive_key`, em `src/d4_bot/app/record_session.py`
- [ ] T031 [US1] Exibir estado de gravação, controladores e próxima ação no aplicativo em `src/d4_bot/ui/session_status_view.py`
- [ ] T032 [US1] Integrar supervisão de queda do app/voz, preservação e anúncio de sessão interrompida em `src/d4_bot/app/recording_recovery.py`

**Evidência T023**: teste real aprovado em ambiente experimental Linux/Python 3.14 com Py-Cord
commit `9f7dd1656` e `davey==0.1.5`: entrada e saída do canal, DAVE ativo, áudio por dois
participantes individualmente e sobreposto, com faixas WAV em memória. O spike não valida
inteligibilidade, gravação no acervo ou recuperação. A dependência ainda não está fixada no
projeto; a liberação da captura continua condicionada às demais tarefas e ao checkpoint.

**Checkpoint**: gravação consentida e local está funcional; validar T020–T023, após concluir T019, incluindo DAVE real antes de liberar a captura.

---

## Phase 4: User Story 2 - Gerar transcrição e resumo local (Priority: P1) 🎯 MVP processamento

**Goal**: processar posteriormente uma sessão gravada em transcrições por participante e resumo local, com retomada segura.

**Independent Test**: com uma sessão pendente de dois participantes, o usuário inicia transcrição no app, vê progresso, gera resumo e encontra ambos os artefatos; interromper um job não sobrescreve artefatos completos.

- [ ] T033 [P] [US2] Criar teste de integração de fila única, progresso, cancelamento e retomada de job em `tests/integration/test_processing_jobs.py`
- [ ] T034 [P] [US2] Criar teste de integração de transcrição individual, incerteza e artefatos preservados em `tests/integration/test_transcription.py`
- [ ] T035 [P] [US2] Criar teste de integração de resumo Markdown por sessão com seções obrigatórias, ausência explícita de evidência e bloqueio antes de transcrições em `tests/integration/test_summarization.py`
- [ ] T036 [US2] Implementar fila pesada única e checkpoints retomáveis, citando `data-model.md` `ProcessingJob.session_id`, `ProcessingJob.kind`, `ProcessingJob.status`, `ProcessingJob.progress`, `ProcessingJob.error_code` e `ProcessingJob.checkpoint`, em `src/d4_bot/app/processing_queue.py`
- [ ] T037 [US2] Implementar supervisor de `whisper.cpp` com progresso/cancelamento e mapeamento seguro de falhas em `src/d4_bot/adapters/ai/whisper_transcriber.py`
- [ ] T038 [US2] Persistir transcrições, segmentos e marcação de incerteza, citando `data-model.md` `Transcript.audio_id`, `Transcript.path`, `Transcript.model_id`, `Transcript.status`, `Segment.start_ms`, `Segment.end_ms`, `Segment.text`, `Segment.confidence` e `Segment.uncertain`, em `src/d4_bot/adapters/archive/transcript_store.py`
- [ ] T039 [US2] Implementar supervisor de `llama.cpp` para resumo Markdown no schema de `contracts/module-ports.md`, exclusivamente com as evidências fornecidas, em `src/d4_bot/adapters/ai/llama_language_model.py`
- [ ] T040 [US2] Persistir resumo e seu hash de evidência, citando `data-model.md` `SessionSummary.session_id`, `SessionSummary.path`, `SessionSummary.model_id`, `SessionSummary.status` e `SessionSummary.evidence_hash`, em `src/d4_bot/adapters/archive/summary_store.py`
- [ ] T041 [US2] Implementar os casos de uso de listar pendências, iniciar/adiar transcrição e gerar resumo somente após transcrições em `src/d4_bot/app/process_session.py`
- [ ] T042 [US2] Criar tela de sessão com ações explícitas, progresso, falha acionável e retomada em `src/d4_bot/ui/processing_view.py`

**Checkpoint**: o usuário controla quando processar; transcrição e resumo permanecem locais e retomáveis.

---

## Phase 5: User Story 3 - Vincular participantes aos personagens (Priority: P2)

**Goal**: manter associação mutável de personagem por campanha sem perder a identidade Discord original.

**Independent Test**: associar dois participantes a personagens e alterar uma associação antes do resumo; as transcrições mantêm identidade original e o novo resumo usa o vínculo atual.

- [ ] T043 [P] [US3] Criar teste de integração de criar/alterar associação e preservar identidade Discord em `tests/integration/test_character_assignments.py`
- [ ] T044 [US3] Implementar repositório de associação de personagem, citando `data-model.md` `CharacterAssignment.campaign_id`, `CharacterAssignment.user_id`, `CharacterAssignment.character_name` e `CharacterAssignment.updated_at`, em `src/d4_bot/adapters/archive/character_assignments.py`
- [ ] T045 [US3] Implementar caso de uso para resolver rótulo de participante/personagem no resumo e transcrição em `src/d4_bot/app/character_assignment.py`
- [ ] T046 [US3] Criar interface para associar e editar personagens por campanha em `src/d4_bot/ui/character_assignments_view.py`

## Phase 5b: Gestão de campanhas

**Goal**: permitir que o operador crie, liste, renomeie e selecione campanhas locais antes de iniciar sessões.

- [ ] T047 [P] Criar teste de integração de criar, listar, renomear, selecionar e isolar campanhas em `tests/integration/test_campaign_management.py`
- [ ] T048 Implementar caso de uso de criar, listar, renomear e selecionar campanha, citando `data-model.md` `Campaign.id`, `Campaign.name`, `Campaign.archive_root` e `Campaign.created_at`, em `src/d4_bot/app/manage_campaigns.py`
- [ ] T049 Criar interface de gestão e seleção de campanha, bloqueando início de sessão sem seleção, em `src/d4_bot/ui/campaigns_view.py`

---

## Phase 6: User Story 4 - Consultar memória da campanha no aplicativo (Priority: P2)

**Goal**: responder perguntas com busca semântica local, priorizando resumos e citando sessões-fonte.

**Independent Test**: para uma campanha indexada, pergunta factual retorna sessões de origem; sem evidência, retorna explicitamente insuficiência de evidência.

- [ ] T050 [P] [US4] Criar teste de integração de recuperação resumo-primeiro, fallback para transcrição e isolamento por campanha em `tests/integration/test_campaign_search.py`
- [ ] T051 [P] [US4] Criar teste de integração de resposta fundamentada, citações e ausência de evidência em `tests/integration/test_grounded_chat.py`
- [ ] T052 [US4] Implementar índice SQLite FTS5/sqlite-vec e reindexação por hash/modelo, citando `data-model.md` `KnowledgeChunk.campaign_id`, `KnowledgeChunk.source_type`, `KnowledgeChunk.source_id`, `KnowledgeChunk.session_id`, `KnowledgeChunk.text`, `KnowledgeChunk.hash`, `KnowledgeChunk.embedding_model_id` e `KnowledgeChunk.state`, em `src/d4_bot/adapters/archive/knowledge_index.py`
- [ ] T053 [US4] Implementar embeddings locais, carregando modelo separadamente do gerador, em `src/d4_bot/adapters/ai/llama_embeddings.py`
- [ ] T054 [US4] Implementar recuperação resumo-primeiro, fallback FTS/transcrição e construção de evidências em `src/d4_bot/app/query_campaign.py`
- [ ] T055 [US4] Criar tela de chat que mostra resposta, sessões-fonte e insuficiência de evidência em `src/d4_bot/ui/campaign_chat_view.py`

---

## Phase 7: User Story 5 - Definir e navegar o acervo local (Priority: P2)

**Goal**: permitir escolher/migrar a raiz e navegar artefatos locais por tipo e data sem exclusão no produto.

**Independent Test**: selecionar raiz vazia, registrar e processar uma sessão, localizar áudio/transcrição/resumo por data e receber orientação sem perda ao tornar a pasta indisponível.

- [ ] T056 [P] [US5] Criar teste de integração de layout por categoria/data, permissões e indisponibilidade de raiz em `tests/integration/test_archive_layout.py`
- [ ] T057 [P] [US5] Criar teste de integração de mudança de raiz, mover/manter acervo e detecção de artefato removido em `tests/integration/test_archive_relocation.py`
- [ ] T058 [US5] Implementar serviço de navegação, validação e mudança explícita da raiz do acervo em `src/d4_bot/app/manage_archive.py`
- [ ] T059 [US5] Implementar detector de artefato ausente e bloqueio seletivo, citando `data-model.md` `AudioArtifact.status` e os estados de artefato, em `src/d4_bot/adapters/archive/artifact_audit.py`
- [ ] T060 [US5] Criar tela de configuração da raiz, escolha de mover/manter e navegador por tipo/data em `src/d4_bot/ui/archive_view.py`

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: validar a entrega completa e os requisitos operacionais sem ampliar escopo.

- [ ] T061 [P] Documentar instalação local, modelos verificáveis, configuração de token no cofre e limitações em `README.md`
- [ ] T062 [P] Documentar ambiente de referência, corpus consentido, avaliador, roteiro e métricas SC-001 a SC-009 em `docs/validation-protocol.md`
- [ ] T063 [P] Criar smoke tests de empacotamento Windows e Linux em `tests/e2e/test_packaging_smoke.py`
- [ ] T064 Executar e registrar a validação do roteiro de `quickstart.md` em `docs/validation-results.md`
- [ ] T065 Revisar mensagens operacionais, sanitização de logs, permissões locais e liberação de recursos em `src/d4_bot/app/observability.py`

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 → Gestão de campanhas (T047–T049) → US1 → US2 → US3/US4/US5 → Polish.
- US2 depende dos artefatos de sessão de US1. T047–T049 são pré-requisitos de T027, pois uma campanha precisa estar selecionada antes de iniciar sessão. US3 pode começar após a Phase 2, mas sua validação completa usa sessões US1/US2. US4 depende de US2; US5 pode começar após a Phase 2 e integra com US1/US2.
- Dentro de uma história: testes primeiro; modelo/infraestrutura antes de caso de uso; adaptador antes da UI; integração ao final.

```text
Setup → Foundation → Gestão de campanhas → US1 (captura) → US2 (processamento) → US4 (consulta)
                                               ├────────────→ US3 (personagens)
                                               └────────────→ US5 (acervo)
                                                            └→ Polish
```

## Parallel Opportunities

- Na Phase 1: T003, T004 e T005 podem ocorrer em paralelo após T001.
- Na Phase 2: T007–T011 e T016–T017 podem ocorrer em paralelo; T018 depende de T012–T014.
- Em US1: T020–T023 podem ser escritos em paralelo; T025 e T026 podem avançar em paralelo após T024.
- Em US2: T033–T035 podem ser escritos em paralelo; T037 e T039 podem avançar em paralelo após T036.
- Após US2, US3 e US5 podem ser paralelos; US4 inicia quando houver transcrições/resumos e índice.

## Implementation Strategy

### MVP first

1. Concluir Setup e Foundational.
2. Entregar US1 e passar os testes de contrato/integração/E2E DAVE: captura consentida é o primeiro incremento demonstrável.
3. Entregar US2 para tornar esse incremento útil: processamento local explícito, transcrição e resumo.
4. Validar o MVP com `quickstart.md` antes de avançar para personagens, consulta e navegação.

### Incremental delivery

1. US1: áudio local separado, autorizado e recuperável.
2. US2: memória textual local processada sob demanda.
3. US3: identificação de personagens.
4. US4: perguntas fundamentadas à campanha.
5. US5: gestão completa da localização/navegação do acervo.

## Format Validation

Todas as 65 tarefas seguem o formato obrigatório: checkbox, ID sequencial, marcador `[P]` somente quando paralelizável, rótulo `[USn]` nas tarefas de história e caminho de arquivo explícito.
