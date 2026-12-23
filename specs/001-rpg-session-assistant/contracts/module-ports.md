# Contrato: portas internas

As assinaturas abaixo são contratos conceituais Python (`typing.Protocol`); DTOs são
imutáveis/validados e erros usam códigos estáveis, sem conteúdo privado.

```text
RecordingPort.start(session_id, channel_id) -> RecordingHandle
RecordingPort.stop(handle, reason) -> RecordingResult
RecordingPort.events(handle) -> AsyncIterator[VoiceEvent]

ArchivePort.begin_session(session) -> None
ArchivePort.commit_artifact(partial, final, metadata) -> ArtifactId
ArchivePort.search(campaign_id, query_vector, limit, source_preference) -> [Evidence]

TranscriptionPort.transcribe(audio, model, progress) -> TranscriptDraft
EmbeddingPort.embed(texts, model) -> [Vector]
LanguageModelPort.summarize(evidence, schema) -> SummaryDraft
LanguageModelPort.answer(question, evidence) -> GroundedAnswer

SecretStore.get(key) -> Secret | None
SecretStore.put(key, secret) -> None
```

O contrato mínimo de `VoiceEvent` contém `session_id`, `ssrc`, identificador do participante,
tipo de evento e instante; mudanças de estado, progresso de trabalho e erros operacionais
contêm o identificador da sessão e, para erros, `code` seguro e `next_action`. Os DTOs são
imutáveis e não contêm conteúdo privado em diagnósticos.

`Evidence` contém `session_id`, tipo de fonte, trecho, localização temporal e score.
O `schema` de resumo exige as seções Markdown `acontecimentos`, `personagens_entidades`,
`decisoes`, `pendencias`, `ganchos` e `incertezas`. Um resumo é associado à sua sessão;
ele não exige citações individuais de transcrição. `GroundedAnswer` contém texto, `session_ids` e `insufficient_evidence`; este último é
obrigatório quando a recuperação não sustenta uma resposta. `commit_artifact` deve
fazer fsync/rename atômico e ser idempotente por hash de conteúdo. A parada de uma
sessão libera conexão de voz, tarefas de evento, handles de arquivos e subprocessos;
ela preserva exclusivamente artefatos recuperáveis.
