# Checklist de Arquitetura, Segurança e Áudio: Assistente de Sessões de RPG

**Purpose**: Avaliar a qualidade, completude, clareza e consistência dos requisitos de arquitetura, segurança, privacidade, captura de áudio e critérios de aceitação. Itens críticos devem estar resolvidos antes de uma release.
**Created**: 2026-12-22
**Feature**: [spec.md](../spec.md)

**Note**: Esta checklist é um artefato de revisão de qualidade dos requisitos, não um plano de testes ou validação de implementação.
**Review Ownership**: Esta checklist pertence ao revisor. Marque um item `[x]` somente quando o critério de qualidade dos requisitos estiver satisfeito.
**Marker Semantics**: `[x]` significa que o critério foi revisado e satisfeito na documentação dos requisitos. Não significa que a implementação está concluída.

## Completude da Arquitetura

- [x] CHK001 As responsabilidades e os limites entre UI, serviços de aplicação, domínio, portas e adaptadores estão definidos para cada fluxo crítico? [Completeness, Plan §Architecture]
- [x] CHK002 Os requisitos definem de forma completa quais dados e eventos atravessam as fronteiras Discord, gravação, arquivo e IA, sem depender de detalhes internos de outro módulo? [Completeness, Plan §Interfaces entre módulos]
- [x] CHK003 Estão especificados os contratos de ciclo de vida e de liberação de recursos para conexão de voz, arquivos parciais, subprocessos de IA e tarefas em segundo plano? [Gap, Constitution §V; Plan §Architecture]
- [x] CHK004 A regra de uma gravação por vez define claramente o escopo da exclusão (instalação, servidor, canal e campanha) e sua relação com múltiplas campanhas? [Clarity, Spec §Assumptions; Plan §Technical Context]
- [x] CHK005 A autoridade entre o administrador que aceita o termo, a política do servidor, o operador local e o usuário que inicia a sessão está definida sem lacunas de precedência? [Completeness, Spec §FR-002, FR-017, FR-020]
- [x] CHK006 Estão documentadas as dependências externas e seus limites operacionais — Discord/OAuth, DAVE, downloads explícitos e modelos locais — incluindo o comportamento requerido quando indisponíveis? [Completeness, Plan §Technical Context; Plan §Dependencies and Operations]

## Segurança, Privacidade e Governança

- [x] CHK007 Os requisitos distinguem inequivocamente o aceite administrativo do termo durante a instalação do login posterior do operador, inclusive dados mínimos, versão do termo e momento do registro? [Clarity, Spec §FR-002; Spec §Key Entities]
- [x] CHK008 As regras de autorização especificam quem pode iniciar, encerrar, consultar estado, configurar a política e acessar o acervo, inclusive quando a política permite todos os membros? [Completeness, Spec §FR-001, FR-006, FR-017, FR-022]
- [x] CHK009 A expressão “usuário autorizado” possui uma definição rastreável e consistente entre requisitos, cenários de aceitação, contrato de comandos e modelo de dados? [Consistency, Spec §FR-001, FR-017; Contracts §discord-commands; Data model §GuildPolicy]
- [x] CHK010 Os requisitos especificam o tratamento de mudança ou revogação de autorização durante uma gravação, sem conflitar com a preservação do material já registrado? [Gap, Spec §FR-006, FR-016]
- [x] CHK011 As exigências de local-first abrangem explicitamente áudio, transcrições, resumos, perguntas, metadados, embeddings, telemetria, logs e backups, ou delimitam justificadamente exceções? [Completeness, Spec §FR-015; Constitution §III–IV]
- [x] CHK012 Os requisitos definem controles de acesso local adequados para acervo, SQLite, arquivos temporários e segredos, levando em conta que o operador controla o computador? [Gap, Constitution §IV; Plan §Technical Context]
- [x] CHK013 Está especificado quais identificadores, caminhos e diagnósticos podem constar em mensagens Discord e registros operacionais sem revelar conteúdo de sessão, tokens ou dados privados? [Clarity, Spec §NFR-001; Contracts §discord-commands]
- [x] CHK014 As regras de retenção, exclusão manual, movimentação da raiz e cópias de segurança são consistentes com a ausência de exclusão automática e com o escopo explicitamente adiado? [Consistency, Spec §FR-011, FR-016; Spec §Assumptions; Constitution §IV]

## Captura de Áudio e Integridade do Acervo

- [x] CHK015 A noção de “faixa separada por participante” define identidade técnica, identidade exibida, associação temporal e critérios para evitar mistura silenciosa de participantes? [Clarity, Spec §FR-004; Spec §NFR-004; Data model §SessionParticipant]
- [x] CHK016 Os requisitos cobrem de modo completo entrada, saída, retorno, renomeação e nomes semelhantes de participantes, preservando a rastreabilidade de trechos e artefatos? [Coverage, Spec §User Story 1; Spec §Edge Cases]
- [x] CHK017 Estão definidos requisitos para participantes sem fala, sem áudio recuperável ou cuja faixa não possa ser criada, incluindo o estado e a rastreabilidade da sessão? [Gap, Spec §Edge Cases; Data model §AudioArtifact]
- [x] CHK018 As regras para falas simultâneas especificam a métrica de separação e atribuição usada nos critérios de aceitação, sem confundir áudio individual com precisão de transcrição? [Clarity, Spec §FR-004; Spec §SC-001, SC-002, SC-007]
- [x] CHK019 Os requisitos descrevem de forma consistente como arquivos `.partial`, conclusão atômica, integridade e recuperabilidade se relacionam após falha, queda, falta de espaço e reinício? [Consistency, Spec §FR-016; Spec §NFR-003; Plan §Risks and Mitigations]
- [x] CHK020 Estão especificados critérios objetivos para colisão de nomes de sessão, fuso/data local, horário e organização por campanha quando há sessões no mesmo dia? [Completeness, Spec §FR-005, FR-012, FR-018; Spec §Assumptions]
- [x] CHK021 O estado “incompleta/interrompida” define quais artefatos, metadados, mensagens e operações posteriores são permitidos, vedados ou recuperáveis? [Completeness, Spec §FR-021; Data model §Session]

## Qualidade dos Critérios de Aceitação

- [x] CHK022 Cada resultado mensurável identifica ambiente, conjunto de dados, ator, método de medição e limiar, para que possa ser avaliado de maneira objetiva? [Measurability, Spec §Success Criteria]
- [x] CHK023 Os critérios SC-001 e SC-007 diferenciam sem ambiguidade “participante que falou”, presença no canal, arquivo produzido, associação correta e tratamento de segmentos parciais? [Clarity, Spec §SC-001, SC-007]
- [x] CHK024 O critério de atribuição da transcrição define corpus, idioma, condições de audibilidade, unidade de avaliação e tratamento de incertezas, sobreposição e silêncio? [Completeness, Spec §SC-002; Spec §Assumptions]
- [x] CHK025 Os critérios do chat definem o que conta como pergunta factual, resposta encontrada, sessão de origem indicada e inferência indevida, incluindo evidência conflitante? [Clarity, Spec §SC-003, SC-004; Spec §FR-014]
- [x] CHK026 Os critérios de aceite do termo especificam a evidência local mínima e a cobertura de tentativas por servidor sem aceite, sem pressupor consentimento por login no aplicativo? [Completeness, Spec §SC-006; Spec §FR-002, FR-019]
- [x] CHK027 Os critérios de experiência e progresso tornam mensuráveis as expressões “clara”, “acionável”, “visível” e “sem assistência técnica” usadas nos requisitos? [Measurability, Spec §NFR-002, NFR-005; Spec §SC-005, SC-008]

## Cobertura de Falhas, Recuperação e Conflitos

- [x] CHK028 As exceções de perda de voz, fechamento do aplicativo, queda do computador e falha de subprocesso definem responsabilidades e resultados sem contradição entre os fluxos de Discord, captura e acervo? [Consistency, Spec §Edge Cases; Spec §FR-021; Plan §Test Strategy]
- [x] CHK029 Estão definidos requisitos para retomada após interrupção que separem gravação (não reiniciada automaticamente) de processamento posterior (retomável), preservando resultados confirmados? [Clarity, Spec §FR-016; Spec §NFR-003; Data model §Session]
- [x] CHK030 Os requisitos estabelecem a resposta esperada quando o aplicativo conectado pertence a usuário autorizado, mas não é o usuário que emitiu o comando, ou quando há mais de um aplicativo elegível? [Gap, Spec §FR-019, FR-020; Spec §Clarifications]
- [x] CHK031 As premissas sobre avisos aos participantes estão delimitadas como responsabilidade do servidor e não entram em conflito com a exigência de termo de responsabilidade na instalação? [Consistency, Spec §Assumptions; Constitution §IV]
- [x] CHK032 Estão explicitamente delimitados os comportamentos fora do MVP — compartilhamento, sincronização, exportação, múltiplos operadores e idiomas — para evitar requisitos implícitos que enfraqueçam privacidade e acesso ao acervo? [Coverage, Spec §MVP Scope; Spec §FR-022]

## Notes

- Marque itens `[x]` somente após a revisão confirmar que o requisito está claro, completo, consistente e mensurável quando aplicável.
- Mantenha itens desmarcados quando ainda exigirem esclarecimento, correção ou decisão registrada.
- `$speckit-implement` lê o estado das caixas como gate e não deve alterar seus marcadores.
- `checklists/requirements.md` tem ciclo de vida separado, mantido por `$speckit-specify` e `$speckit-clarify`.
- Registre descobertas ou decisões junto ao item correspondente.
