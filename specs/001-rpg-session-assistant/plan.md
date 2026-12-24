# Implementation Plan: Assistente de Sessões de RPG

**Branch**: `001-rpg-session-assistant` | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Approval**: Reviewed and explicitly approved by the project owner on 2026-12-23. Implementation may begin subject to the remaining specification decisions.

## Summary

Aplicativo desktop local em Python: bot Discord no PC do operador, áudio separado
por participante, acervo em arquivos/SQLite, transcrição, resumo e consulta local.
O perfil mínimo é CPU e 16 GB RAM; IA opera posteriormente, numa fila única.
Busca semântica local é incluída no MVP e consulta primeiro resumos.

## Technical Context

**Language/Version**: Python 3.12 (mínimo 3.11).

**Primary Dependencies**: PySide6; Py-Cord com recepção DAVE fixada por versão;
PyNaCl/Opus; `whisper.cpp` e `llama.cpp` como processos filhos; SQLite/FTS5/
`sqlite-vec`; Pydantic v2; `keyring`; pytest/pytest-qt/Hypothesis.

**Storage**: SQLite local (WAL, FTS e vetores), WAV, Markdown e JSON sob a raiz
selecionada; segredos no cofre do SO, jamais em banco ou logs.

**Testing**: pytest por camadas, fixtures de áudio e E2E Discord opt-in.

**Target Platform**: Windows 10/11 x64 e Linux x64 desktop.

**Project Type**: desktop monolítico modular, com subprocessos de IA supervisionados.

**Distribuição e evolução**: entregar instaladores compilados para usuários finais, sem fontes
editáveis do projeto e sem segredos embutidos, respeitando licenças. Compilação não garante
sigilo contra engenharia reversa e o repositório público permanece acessível. O MVP continua
local; portas de gravação, armazenamento e IA delimitam possíveis adaptadores remotos futuros,
sem implementar rede, sincronização ou implantação em nuvem agora. Uma proposta futura deve
definir dados transferidos, autenticação, custos, retenção, consentimento e migração.

**Performance Goals**: até 6 participantes/60 min sem perder captura; UI responsiva;
progresso, conclusão ou falha visível. Não há meta de transcrição em tempo real.

**Constraints**: uma gravação ativa por instalação; CPU/16 GB/sem GPU; processamento e dados locais;
rede somente Discord/OAuth e download automático, durante a configuração inicial, dos artefatos aprovados no manifesto. DAVE/E2EE é obrigatório.

**Scale/Scope**: uma instalação, múltiplas campanhas isoladas e até 6 participantes.

## Constitution Check

| Gate | Resultado | Evidência |
|---|---|---|
| I. Módulos e interfaces explícitas | PASS | Domínio independente de Qt, Discord, SQLite e IA; portas documentadas. |
| II. Manutenibilidade | PASS | Monólito modular, DTOs validados e versões/checksums fixos. |
| III. Local-first | PASS | Nenhum serviço pago/remoto; download só por ação explícita. |
| IV. Segurança e privacidade | PASS | Proprietário/admin aceita termo no Discord após adicionar o bot e antes da gravação; login individual não aceita termo; keyring e acervo local. |
| V. Confiabilidade/recursos | PASS COM RISCO | Escrita atômica, WAL, supervisor e testes; DAVE exige validação real. |

## Architecture

```text
PySide6 UI -> application services -> domain -> ports
                                      -> Discord adapter (OAuth, comandos, voz/DAVE)
                                      -> archive adapter (arquivos, SQLite, FTS, vetores)
                                      -> AI adapter (whisper.cpp, llama.cpp)
                                      -> security adapter (keyring/configuração)
```

O processo Python executa UI e gateway do bot. O acervo não é exposto por rede nem por
sincronização: permanece no computador que registrou a sessão e depende das permissões do
sistema operacional para proteção do usuário local. Existem dois fluxos independentes:
após adicionar o bot, o proprietário ou administrador aceita o termo no Discord; cada
operador autentica o app com Discord apenas para vincular sua identidade local. O registro
autoritativo do aceite fica no Discord, não no SQLite local; sua ausência ou inacessibilidade
bloqueia gravação. O bot precisa estar conectado em uma instalação local para responder. O
adaptador entra no canal como **bot** — nunca automatiza conta de usuário. Comandos
são autorizados contra esse vínculo individual e a política do servidor, alterável somente
por administradores Discord. IA é iniciada
somente pela UI, em loopback quando houver API, e finalizada deterministicamente.

No MVP pressupõe-se uma única instalação ativa por conta do operador, sem detecção entre
computadores. Se essa hipótese não for respeitada, não há garantia de qual instalação receberá
o comando; o operador deve manter ativa somente a instalação desejada.

O administrador escolhe um canal existente ao executar `/d4 configurar`; o bot publica
e fixa nesse canal uma mensagem de aceite assinada pela identidade do próprio bot, com dados
mínimos. Verificar autor, servidor, mensagem fixada e versão vigente antes da gravação; se
faltarem acesso ou permissões para publicar, fixar ou consultar, manter a gravação bloqueada.
O mecanismo de descoberta dessa mensagem entre instalações deve funcionar sem confiar em
um cache local como fonte autoritativa. O conteúdo fica visível a quem acessar o canal.

### Fluxo de dados

```text
admin adiciona bot -> /d4 configurar em canal existente -> aceita termo no Discord
operador instala app -> login Discord -> vínculo local do operador (sem termo)
/iniciar -> autorização -> Session(recording) -> bot entra na voz
  -> DAVE/Opus -> PCM por SSRC -> WAV .partial por participante
  -> encerrar/falhar -> liberar voz/tarefas/arquivos -> fsync+rename -> pending|interrupted
  -> UI solicita -> whisper.cpp -> transcrições/segmentos -> embeddings SQLite
  -> resumo/chat -> recuperação semântica (resumo, depois transcrição) -> llama.cpp
  -> resposta com sessões-fonte ou ausência de evidência
```

### Interfaces entre módulos

- `RecordingPort`: iniciar/parar e publicar eventos PCM/membro/interrupção.
- `DiscordPort`: instalação do bot/termo, login individual, autorização, comandos, estado e voz.
- `ArchivePort`: transações, escrita atômica, FTS e recuperação vetorial.
- `TranscriptionPort`: enfileirar/progredir/cancelar por faixa.
- `LanguageModelPort`: resumir/responder apenas com evidências entregues.
- `EmbeddingPort`: indexar e recuperar vetores por campanha.
- `SecretStore`: guardar/ler tokens sem expô-los a logs ou UI.

Os contratos mínimos de eventos e DTOs do MVP devem cobrir: evento de voz com sessão,
SSRC, participante e instante; alteração de estado de sessão; progresso de trabalho; e
erro operacional com código seguro e próxima ação. Recursos abertos por uma sessão
devem ser liberados em parada normal, falha, cancelamento ou desligamento. O acervo é
criado com permissões restritas ao usuário local quando o SO suportar; segredos ficam
no cofre do SO e criptografia em repouso não integra o MVP.

## Project Structure

```text
src/d4_bot/
├── app/                 # casos de uso, jobs, DTOs
├── domain/              # entidades, estados, políticas puras
├── ports/               # Protocols das fronteiras
├── adapters/{discord,archive,ai,security}/
├── ui/                  # PySide6 e view-models
└── bootstrap.py         # composição e ciclo de vida
tests/{unit,integration,contract,e2e,fixtures}/
specs/001-rpg-session-assistant/{plan,research,data-model,quickstart}.md
specs/001-rpg-session-assistant/contracts/
```

**Structure Decision**: um projeto Python único reduz deploy e IPC. UI e Discord
nunca acessam SQLite/arquivos diretamente; dependem de serviços e portas.

## Dependencies and Operations

- Builds nativos Windows e Linux: avaliar compilação com Nuitka e integração PySide6, validar
  dependências/licenças e ausência de fontes editáveis e segredos no instalador final.
- `whisper.cpp`: binário/modelo GGUF verificados; CPU padrão, CUDA/Vulkan opcional.
- `llama.cpp`: chat e embeddings locais. Com 16 GB RAM: modelo gerador 3–4B Q4
  (~2,5–3,5 GB) e embedding multilíngue compacto (~0,5–1 GB), carregados um por vez.
- `sqlite-vec` é extensão empacotada/verificada; FTS5 é fallback se reindexar vetor.
- Manifesto local registra versão, origem, licença e SHA-256 de modelo/binário.
- Na configuração inicial, o instalador baixa `llama.cpp` de `https://github.com/ggml-org/llama.cpp/releases`,
  `whisper.cpp` de `https://github.com/ggml-org/whisper.cpp`, `ggml-small.bin`,
  `Qwen3-4B-GGUF` em `Q4_K_M` e `colibri-embed-ptbr-GGUF` em `Q8_0`. Antes do uso,
  valida SHA-256, versão e licença contra o manifesto; falha mantém o artefato inutilizável e
  mostra a próxima ação sem transmitir dados do acervo.
- As fontes de modelo aprovadas são `https://huggingface.co/ggerganov/whisper.cpp`,
  `https://huggingface.co/Qwen/Qwen3-4B-GGUF` e
  `https://huggingface.co/tardellirs/colibri-embed-ptbr-GGUF`. A necessidade dessa rede é
  apenas preparar a execução local; não há custo de serviço nem envio de áudio, texto ou
  pergunta. A alternativa local é importar artefatos que satisfaçam o mesmo manifesto.

## Risks and Mitigations

| Risco | Mitigação / critério |
|---|---|
| Mudança DAVE/Py-Cord | Versão travada; teste real de entrada, saída e áudio por release; spike bloqueia implementação plena se falhar. |
| CPU/16 GB | Fila única, Q4, contexto limitado, previsão/aviso e cancelamento seguro. |
| Alucinação | Evidência limitada, citações obrigatórias e resposta “sem evidência”. |
| Queda/disco | `.partial`, fsync, rename atômico, WAL, estado `interrupted` e retomada idempotente. |
| Empacotamento nativo | Build/smoke test em cada SO e mensagem diagnóstica. |
| Vetor antigo | Hash/modelo por chunk, reindexação e fallback FTS5. |
| Dependência indisponível | Instalador inicial valida origem/versão/licença/SHA-256; bloquear somente a operação dependente, preservar o acervo e orientar a próxima ação, sem fallback remoto. |
| Artefato removido manualmente | Marcar como ausente, preservar os demais dados e bloquear somente operações dependentes. |

## Test Strategy

- Unidade: estados, autorização, campanhas/personagens, nomes e isolamento de arquivos.
- Contrato: portas, schemas, comandos e garantia de nenhum dado/token em log.
- Integração: SQLite/FTS/vetor temporários, atomicidade, supervisor, WAV e modelos teste.
- E2E opt-in: admin instala o bot e aceita o termo; operador distinto loga no app; dois membros e fala sobreposta.
- Qualidade: ambiente de referência documentado, corpus PT-BR consentido e rotulado para SC-001/002, roteiro de 10 perguntas para SC-003/004, avaliador definido e registro de tempos/resultados.
- Falhas: matar app/subprocesso, cair voz, esgotar disco e mover raiz do acervo.

## Post-Design Constitution Check

PASS. Processamento, modelos e acervo continuam locais. Discord/OAuth e download
explicitamente solicitado são os únicos acessos de rede. DAVE é risco bloqueador
de release, coberto por um teste de integração real.
