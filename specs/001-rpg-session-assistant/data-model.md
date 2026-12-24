# Data Model

| Entidade | Campos | Regras |
|---|---|---|
| Campaign | `id,name,archive_root,created_at` | Isola sessões, personagens e consulta. |
| GuildPolicy | `guild_id,mode,allowed_user_ids` | Lista explícita ou membros; operador controla. |
| TermAcceptance | `guild_id,admin_id,accepted_at,term_version` | Registro autoritativo no Discord; pré-condição para captura, ausente/inacessível/inválido bloqueia. |
| CharacterAssignment | `campaign_id,user_id,character_name,updated_at` | Mutável; não substitui identidade Discord. |
| Session | `id,campaign_id,guild_id,channel_id,started_at,ended_at,status,recorder_user_id,archive_key` | Uma captura ativa; `archive_key` não colide. |
| SessionParticipant | `session_id,user_id,display_name_snapshot,ssrc,joined_at,left_at` | Preserva identidade exibida e origem técnica. |
| AudioArtifact | `session_id,participant_id,path,checksum,status,duration_ms` | Faixa individual; `.partial` antes de completa. |
| Transcript/Segment | `audio_id,path,model_id,status`; `start_ms,end_ms,text,confidence,uncertain` | Texto incerto é marcado e não inventado. |
| SessionSummary | `session_id,path,model_id,status,evidence_hash` | Fatos, decisões, pendências, ganchos e incertezas. |
| KnowledgeChunk | `campaign_id,source_type,source_id,session_id,text,hash,embedding_model_id,state` | Resumo ou segmento; origem sempre rastreável. |
| ProcessingJob | `session_id,kind,status,progress,error_code,checkpoint` | Fila pesada única; retomável. |

```text
Session: pending -> recording -> recorded -> transcribing -> transcribed
         -> summarizing -> summarized
recording -> interrupted
recorded/transcribing/summarizing -> failed (retomável)
Artifact: partial -> complete | failed | missing
Job: queued -> running -> completed | failed | cancelled
```

Iniciar exige aceite de termo registrado no Discord pelo proprietário ou administrador
após adicionar o bot àquele servidor, política, canal e vínculo de login local do operador. O
login do operador não aceita termo. Queda leva a
`interrupted`, preserva arquivos completos e nunca reinicia captura sozinha.
Se um arquivo for removido manualmente fora do aplicativo, o artefato correspondente
passa a `missing`; os demais metadados e artefatos permanecem e somente operações
que dependem dele são bloqueadas.

```text
<root>/audios/YYYY-MM-DD/<session-key>/<discord-user-id>.wav
<root>/transcricoes/YYYY-MM-DD/<session-key>/<discord-user-id>.md
<root>/resumos/YYYY-MM-DD/<session-key>/resumo.md
<root>/d4.sqlite3
```
