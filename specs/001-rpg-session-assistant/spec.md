# Feature Specification: Assistente de Sessões de RPG

**Feature Branch**: `001-rpg-session-assistant`

**Created**: 2026-12-22

**Status**: Approved

**Plan Approval**: Approved by the project owner on 2026-12-23, before implementation.

**Input**: Bot local para Discord que grava participantes de sessões de RPG, transcreve cada participante, resume a sessão e oferece aplicativo de desktop para consulta por chat.

## Clarifications

### Session 2026-12-22

- Q: Enquanto o mestre não está com o aplicativo de PC aberto, como o bot deve se comportar para permitir a gravação no Discord? → A: O bot é adicionado ao servidor, mas a gravação requer o aplicativo local do usuário autorizado em execução e conectado à sua conta Discord.
- Q: Como o áudio gravado pelo bot deve chegar ao aplicativo local do mestre? → A: O aplicativo instalado e conectado à conta Discord do usuário recebe a ordem de gravação e captura o áudio diretamente no PC, sem transferir ou armazenar áudio em nuvem.
- Q: Em uma sessão, qual aplicativo local deve ser responsável por gravar todos os participantes do canal de voz? → A: O aplicativo de quem executa o comando de iniciar gravação registra a sessão.
- Q: Se o aplicativo do usuário que iniciou a gravação fechar, travar ou perder conexão durante a sessão, como a gravação deve terminar? → A: Interromper, preservar o que foi gravado e avisar que a sessão está incompleta.
- Q: Se a pessoa que gravou a sessão não for o mestre, como o mestre deve acessar o áudio, as transcrições e os resumos dessa sessão? → A: O acervo permanece exclusivamente no computador de quem iniciou a gravação. O produto não fornece acesso remoto, sincronização nem compartilhamento entre computadores; qualquer compartilhamento manual de arquivos é externo ao produto.
- Q: O aceite do termo também ocorre quando uma pessoa entra no aplicativo com Discord? → A: Não. Após adicionar o bot, o proprietário ou administrador aceita o termo no Discord para o servidor; cada operador entra no aplicativo apenas para vincular sua identidade Discord local.
- Q: Qual é o limite de gravações simultâneas no MVP? → A: Há no máximo uma gravação ativa por instalação/aplicativo local, independentemente de servidor, canal ou campanha.
- Q: Quem pode alterar a política de autorização do servidor? → A: Somente administradores do servidor Discord; o operador local pode consultá-la e só a altera se também for administrador.
- Q: O que ocorre quando arquivos do acervo são apagados manualmente fora do aplicativo? → A: O aplicativo preserva os demais dados e artefatos, marca o item ausente e bloqueia somente operações que dependam dele; não há funcionalidade de exclusão no aplicativo no MVP.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Registrar sessão com responsabilidade do servidor (Priority: P1)

Como mestre ou administrador de um servidor, quero iniciar e encerrar pelo Discord o registro simultâneo de uma sessão em um canal de voz pelo aplicativo local conectado à minha conta Discord, para preservar a conversa da mesa no meu computador.

**Why this priority**: Sem uma gravação consentida e organizada, não há material confiável para transcrição, resumo ou consulta.

**Independent Test**: Em um servidor de teste, o proprietário ou administrador aceita o termo no Discord após adicionar o bot; com o aplicativo local conectado à conta Discord de um usuário autorizado, ele inicia uma sessão; participantes falam no canal; ao encerrar, os áudios separados por participante ficam disponíveis na pasta da data da sessão, sem armazenamento ou trânsito de áudio por nuvem.

**Acceptance Scenarios**:

1. **Given** que o bot foi adicionado ao servidor e há uma instância local conectada, **When** o proprietário ou um administrador usa `/d4 configurar` em um canal acessível e aceita o termo no Discord, **Then** o aceite é registrado no Discord em nome do servidor e a gravação pode ser autorizada; o servidor é responsável por obter as permissões dos participantes. Outros usuários não precisam aceitar individualmente.
2. **Given** que o termo foi aceito, o solicitante está em um canal de voz e seu aplicativo local está conectado à sua conta Discord, **When** ele inicia uma sessão por comando, **Then** esse aplicativo local torna-se o responsável pela gravação, o bot confirma visualmente que está gravando e identifica a sessão pela data e hora de início.
3. **Given** que uma sessão está em gravação, **When** dois ou mais participantes falam ao mesmo tempo ou em momentos diferentes, **Then** o aplicativo local captura simultaneamente uma faixa de áudio individual para cada participante, sem misturar falas de participantes diferentes nem enviar ou armazenar o áudio em nuvem.
4. **Given** que uma sessão está em gravação, **When** um participante entra, sai ou retorna ao canal, **Then** os trechos capturados permanecem associados à identidade exibida daquele participante na sessão.
5. **Given** que uma sessão está em gravação, **When** um usuário autorizado encerra a sessão, **Then** novas capturas são interrompidas, os arquivos já registrados são preservados e o Discord recebe uma confirmação clara.
6. **Given** que o aplicativo responsável pela gravação fecha, falha ou perde conexão durante uma sessão, **When** essa condição é detectada, **Then** a captura é interrompida, o áudio já registrado é preservado como sessão incompleta e o Discord informa a interrupção.

---

### User Story 2 - Gerar transcrição e resumo local (Priority: P1)

Como operador que iniciou a gravação, quero escolher no aplicativo de PC quando processar os áudios da minha sessão em transcrições separadas por participante e em um resumo consultável, para controlar o uso de recursos locais e recuperar o que aconteceu na mesa sem contratar serviços externos.

**Why this priority**: Este é o resultado prático principal do registro: converter uma conversa extensa em memória útil de jogo.

**Independent Test**: Com uma sessão gravada contendo falas identificáveis de ao menos dois participantes, o operador que a iniciou vê a sessão pendente no aplicativo, escolhe transcrevê-la em momento posterior e, depois, gerar o resumo e conferir os artefatos na pasta correspondente.

**Acceptance Scenarios**:

1. **Given** que uma sessão encerrada possui áudio de participantes e não foi processada, **When** o operador que a iniciou escolhe no aplicativo iniciar a transcrição, **Then** o sistema produz uma transcrição separada para cada participante com identificação da sessão e da pessoa.
2. **Given** que uma sessão gravada está pendente de processamento, **When** o operador que a iniciou opta por não processá-la naquele momento, **Then** seus áudios permanecem disponíveis, o estado pendente fica visível no aplicativo e nenhuma transcrição ou resumo é iniciado automaticamente.
3. **Given** que as transcrições de uma sessão foram concluídas, **When** o operador que a iniciou escolhe gerar o resumo no aplicativo, **Then** ele cria um arquivo Markdown associado à sessão, com seções para acontecimentos relevantes, personagens ou entidades mencionados, decisões, pendências, ganchos para a próxima sessão e incertezas; cada seção sem evidência deve declarar essa ausência, sem necessidade de citar transcrições individuais.
4. **Given** que uma parte do áudio não pode ser compreendida, **When** a transcrição é finalizada, **Then** o trecho é sinalizado como incerto sem atribuir fala inventada a um participante.
5. **Given** que o processamento local falha ou é interrompido, **When** o operador que iniciou a sessão consulta o estado no aplicativo, **Then** ele recebe uma mensagem acionável, os artefatos concluídos permanecem disponíveis e o trabalho pode ser retomado sem sobrescrever resultados confirmados.

---

### User Story 3 - Vincular participantes aos personagens (Priority: P2)

Como operador com acesso ao acervo da campanha, quero informar qual personagem de RPG cada participante interpreta em uma sessão ou campanha, para que transcrições, resumos e consultas usem os nomes corretos da mesa.

**Why this priority**: A identificação por personagem melhora substancialmente a leitura do material, sem impedir a captura e a transcrição pela identidade do Discord.

**Independent Test**: Após uma sessão com dois participantes, o mestre associa cada um a um personagem e confirma que os nomes dos personagens aparecem junto às respectivas transcrições e são usados no resumo.

**Acceptance Scenarios**:

1. **Given** que uma sessão possui participantes identificados pelo Discord, **When** o mestre associa um participante a um personagem pelo aplicativo, **Then** a associação fica registrada na campanha e é exibida junto às transcrições desse participante.
2. **Given** que um participante não possui personagem associado, **When** a sessão é transcrita ou resumida, **Then** o sistema usa a identidade do participante e não inventa um personagem.
3. **Given** que o mestre altera a associação de personagem antes de gerar um resumo, **When** o resumo é solicitado, **Then** o sistema usa a associação atual e preserva a identificação original do participante para rastreabilidade.

---

### User Story 4 - Consultar memória da campanha no aplicativo (Priority: P2)

Como operador com acesso ao acervo da campanha, quero conversar no aplicativo de PC sobre sessões anteriores, para obter respostas baseadas nos resumos e, quando necessário, nas transcrições da campanha.

**Why this priority**: A consulta torna o acervo utilizável durante o preparo e a condução da campanha, mas depende das sessões já processadas.

**Independent Test**: Com resumos e transcrições de sessões locais, o mestre faz perguntas no aplicativo e verifica que as respostas recuperam informações pertinentes e indicam a sessão de origem.

**Acceptance Scenarios**:

1. **Given** que há uma campanha com sessões processadas, **When** o mestre pergunta sobre um evento, personagem ou pendência, **Then** o aplicativo responde com base nos resumos relevantes e informa as sessões que fundamentaram a resposta.
2. **Given** que o resumo não contém detalhes suficientes, **When** há transcrições relevantes disponíveis, **Then** o aplicativo pode usar esses trechos para complementar a resposta e diferencia fato registrado de inferência.
3. **Given** que não existe evidência nos arquivos da campanha, **When** o mestre faz uma pergunta, **Then** o aplicativo declara que não encontrou informação suficiente em vez de apresentar uma lembrança como fato.

---

### User Story 5 - Definir e navegar o acervo local (Priority: P2)

Como operador local, quero escolher onde guardar o acervo e encontrá-lo por tipo e data, para manter o controle dos dados de jogo e fazer cópias de segurança quando desejar.

**Why this priority**: O armazenamento previsível é essencial para privacidade e para o uso continuado, mas a gravação ainda entrega valor antes da consulta avançada.

**Independent Test**: O operador seleciona um local vazio, conclui uma sessão e confirma que áudios, transcrições e resumos foram criados em categorias próprias e em subpastas da data da sessão.

**Acceptance Scenarios**:

1. **Given** que o aplicativo é configurado pela primeira vez, **When** o operador seleciona uma pasta de armazenamento válida, **Then** ela é usada como raiz do acervo local e o aplicativo exibe o local escolhido.
2. **Given** que uma sessão gera artefatos, **When** os arquivos são salvos, **Then** o sistema os organiza primeiro em `audios`, `transcricoes` e `resumos`, e dentro de cada categoria em uma pasta com a data da sessão.
3. **Given** que a pasta escolhida não está disponível ou não permite gravação, **When** o operador tenta iniciar uma sessão ou processar arquivos, **Then** o sistema não perde dados, explica o problema e permite selecionar outro local.

### Edge Cases

- Tentativa de iniciar gravação antes da aceitação do termo, por pessoa sem autorização ou fora de um canal de voz.
- Queda da conexão de voz, reinício do aplicativo ou encerramento inesperado do computador durante a sessão.
- Falha, fechamento ou desconexão do aplicativo responsável pela gravação durante a sessão: preservar o material capturado, marcar a sessão como incompleta e interromper novas capturas.
- Participante sem fala, alteração de nome durante a sessão, duas pessoas com nomes semelhantes e entrada/saída repetida do canal.
- Participantes falando simultaneamente, participante sem personagem associado, personagem alterado entre sessões ou vários participantes usando personagens com nomes semelhantes.
- Mestre solicita um resumo antes da conclusão da transcrição, tenta iniciar novamente uma transcrição já em curso ou deixa sessões pendentes por longo período.
- Disco sem espaço, pasta movida/removida, arquivo de áudio danificado ou sessão com duração muito longa.
- Áudio com sobreposição de vozes, ruído, idioma diferente do esperado ou conteúdo que não possa ser transcrito com confiança.
- Pergunta no chat que não encontra sessão relevante, campanha sem resumos ou transcrições incompletas.
- Mestre diferente do usuário que iniciou a gravação: o acervo permanece no computador gravador, sem rota de acesso remoto ou entre computadores; o compartilhamento manual de arquivos ocorre fora do produto.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-026 — Distribuição**: A versão para usuário final DEVE ser instalável e executável sem acesso ao repositório ou entrega de arquivos-fonte editáveis do projeto; DEVE respeitar licenças de dependências e NÃO DEVE conter segredos compartilhados.
- **FR-027 — Evolução de implantação**: As funcionalidades de domínio DEVEM manter fronteiras substituíveis para permitir futura execução parcialmente ou totalmente remota. O MVP mantém os requisitos locais FR-004, FR-015 e FR-022; este requisito não autoriza serviços em nuvem.
- **FR-028 — Transparência**: A documentação DEVE explicar que um repositório público expõe seus fontes e que compilação, ofuscação ou criptografia de aplicativo instalado não impedem necessariamente engenharia reversa.

- **FR-001**: O sistema DEVE disponibilizar comandos escritos no Discord para usuários autorizados iniciarem e encerrarem sessões e consultarem seu estado; a captura e o processamento são executados pelo aplicativo de PC do usuário autorizado, conectado à sua conta Discord.
- **FR-002**: Após adicionar o bot ao servidor e antes de qualquer gravação, o proprietário ou administrador DEVE poder iniciar `/d4 configurar` em um canal Discord existente e aceitar o termo dentro do Discord, esclarecendo a responsabilidade do servidor pelas permissões de gravação e processamento. O registro no Discord DEVE conter servidor, usuário aceitante, data/hora e versão; sua ausência, inacessibilidade ou invalidade DEVE bloquear novas gravações. Usuários comuns não precisam aceitar o termo; o login no aplicativo NÃO DEVE apresentá-lo nem registrá-lo. Uma instância local do bot deve estar conectada para responder.
- **FR-003**: O sistema DEVE comunicar no Discord, de forma clara, quando a gravação é iniciada, encerrada ou interrompida e quem pode controlar a sessão.
- **FR-004**: O aplicativo de PC DEVE registrar simultaneamente e localmente uma faixa de áudio separada para cada participante de um canal de voz, associando-a à sessão e à identidade exibida do participante no momento da fala, inclusive quando houver falas sobrepostas; o áudio NÃO DEVE ser transferido nem armazenado em nuvem.
- **FR-005**: O sistema DEVE impedir que uma nova sessão de um mesmo canal substitua arquivos de uma sessão anterior e permitir no máximo uma gravação ativa por instalação/aplicativo local, independentemente de servidor, canal ou campanha.
- **FR-006**: O sistema DEVE permitir que usuários autorizados encerrem a gravação e interromper novas capturas.
- **FR-007**: Após o encerramento da gravação, o aplicativo de PC DEVE listar a sessão como pendente e permitir que somente o operador que a iniciou escolha iniciar sua transcrição imediatamente ou adiá-la; o sistema NÃO DEVE iniciar a transcrição automaticamente.
- **FR-008**: Quando solicitado no aplicativo pelo operador que iniciou a sessão, o sistema DEVE produzir, a partir do áudio local de uma sessão encerrada, uma transcrição separada por participante, preservando vínculo com a sessão e sinalizando trechos de baixa confiança ou inaudíveis.
- **FR-009**: Quando solicitado no aplicativo pelo operador que iniciou a sessão e somente após existirem transcrições disponíveis, o sistema DEVE gerar um resumo local em Markdown associado à sessão, com seções para acontecimentos, personagens ou entidades mencionados, decisões, pendências, ganchos e incertezas. O resumo DEVE indicar ausência de evidência em sua respectiva seção quando uma conclusão não estiver sustentada pelo material transcrito, mas NÃO precisa citar a transcrição de origem individualmente.
- **FR-010**: O aplicativo DEVE permitir que o operador com acesso ao acervo da campanha associe cada participante identificado no Discord a um personagem de RPG por campanha, altere essa associação e a utilize para apresentar transcrições, resumos e respostas do chat, sem apagar a identidade original do participante.
- **FR-011**: O aplicativo de PC DEVE permitir que o operador escolha e altere a pasta-raiz do acervo; ao alterá-la, DEVE informar os efeitos e exigir que o operador escolha entre mover o acervo existente para o novo local ou mantê-lo no local anterior.
- **FR-012**: O sistema DEVE organizar os arquivos na pasta-raiz em categorias `audios`, `transcricoes` e `resumos`; cada categoria DEVE conter subpastas identificadas pela data da sessão.
- **FR-013**: O aplicativo de PC DEVE oferecer um chat no qual o operador com acesso ao acervo da campanha possa consultar seu conteúdo usando primeiro resumos e recorrendo às transcrições somente quando necessário para responder com fidelidade.
- **FR-014**: Toda resposta do chat baseada no acervo DEVE identificar as sessões de origem e declarar ausência de evidência quando o acervo não sustentar uma resposta.
- **FR-015**: O sistema DEVE executar localmente a gravação, o armazenamento, a transcrição, a geração de resumos e a consulta do chat, sem enviar áudio, transcrições, resumos ou perguntas para serviços externos por padrão.
- **FR-016**: O sistema DEVE manter áudios, transcrições e resumos já concluídos quando houver falha, permitindo ao usuário identificar o que falta processar e retomar a operação sem perda ou sobrescrita não intencional.
- **FR-017**: O sistema DEVE permitir que cada servidor defina sua própria política de autorização para comandos, podendo restringi-los a um conjunto definido de usuários ou deixá-los disponíveis aos membros do servidor; somente administradores do servidor Discord podem alterar essa política. O operador local pode consultá-la e somente a altera se também for administrador. A política não concede acesso ao acervo: no MVP, ele permanece no computador e sob controle do usuário que iniciou a gravação.
- **FR-018**: O sistema DEVE permitir múltiplas campanhas independentes por instalação, mantendo sessões, arquivos e consultas separados por campanha.
- **FR-018a**: O aplicativo DEVE permitir ao operador local criar, listar, renomear e selecionar campanhas. Uma campanha selecionada é pré-condição para iniciar uma nova sessão; a seleção NÃO DEVE alterar nem expor o acervo de outras campanhas.
- **FR-019**: Para iniciar uma gravação, o sistema DEVE verificar que existe um aplicativo local conectado à conta Discord do usuário autorizado; se não existir, DEVE informar que a gravação não pode ser iniciada até que o aplicativo seja conectado.
- **FR-020**: O aplicativo local do usuário que inicia uma sessão por comando DEVE ser o único responsável por capturar, guardar e disponibilizar o acervo daquela sessão.
- **FR-021**: Se o aplicativo responsável pela gravação fechar, falhar ou perder conexão, o sistema DEVE interromper a captura, preservar os arquivos já criados, marcar a sessão como incompleta e informar a interrupção no Discord.
- **FR-022**: No MVP, o acervo de uma sessão DEVE permanecer exclusivamente no computador que a gravou. O produto NÃO DEVE fornecer rede, exportação, importação, sincronização, compartilhamento automático nem qualquer rota de acesso entre computadores; as permissões do sistema operacional protegem o acervo para o usuário local que o configurou.
- **FR-023**: No MVP, pressupõe-se que o operador mantenha somente um aplicativo local ativo por conta Discord. Não há detecção ou coordenação entre instalações; se essa hipótese não for respeitada, não há garantia de qual instalação receberá o comando. A instalação responsável deve estar conectada à conta do autor, conforme FR-019 e FR-020.
- **FR-024**: Durante a configuração inicial, o sistema DEVE instalar automaticamente os binários e modelos aprovados no manifesto local: `llama.cpp` de `https://github.com/ggml-org/llama.cpp/releases`, `whisper.cpp` de `https://github.com/ggml-org/whisper.cpp`, `ggml-small.bin`, `Qwen3-4B-GGUF` em `Q4_K_M` e `colibri-embed-ptbr-GGUF` em `Q8_0`. Antes de usar cada artefato, DEVE validar origem, versão, licença e SHA-256 registrados no manifesto. Quando Discord/OAuth, conexão de voz/DAVE, binário ou modelo necessário estiver indisponível, o sistema DEVE bloquear somente a operação dependente, preservar o acervo e informar uma próxima ação, sem recorrer a serviço remoto.
- **FR-025**: Quando o aplicativo identificar que um artefato foi removido manualmente fora do produto, DEVE marcá-lo como ausente, preservar os demais dados e artefatos e bloquear somente as operações que dependam dele; o MVP NÃO DEVE oferecer exclusão de arquivos pelo aplicativo.

### Non-Functional Requirements

- **NFR-001 — Privacidade**: Dados de sessão e credenciais DEVEM permanecer no computador do operador por padrão; o registro mínimo do termo é armazenado no Discord. O sistema NÃO DEVE expor conteúdo privado em mensagens de erro ou registros operacionais.
- **NFR-002 — Usabilidade**: Mensagens de comando e do aplicativo DEVEM explicar estados, permissões, falhas e próxima ação em linguagem compreensível por mestres e jogadores não técnicos.
- **NFR-003 — Confiabilidade**: Uma interrupção não planejada NÃO DEVE corromper artefatos de sessões já concluídos nem iniciar gravação automaticamente após reinício.
- **NFR-004 — Integridade**: Cada artefato DEVE ser rastreável a uma sessão, data e origem; arquivos de participantes distintos NÃO DEVEM ser misturados silenciosamente.
- **NFR-005 — Desempenho percebido**: O sistema DEVE informar o início, avanço, conclusão ou falha do processamento de sessão, para que o usuário não precise supor que uma operação longa ainda está em curso.
- **NFR-006 — Portabilidade dos dados**: O acervo DEVE ser navegável pelo operador como arquivos e pastas organizados, sem depender exclusivamente do aplicativo para localizar áudios, transcrições e resumos.
- **NFR-007 — Proteção local**: Quando o sistema operacional suportar, o aplicativo DEVE criar e manter o acervo com permissões restritas ao usuário local que o configurou; se a pasta-raiz não permitir essa restrição, DEVE avisar antes de usá-la. Tokens e credenciais DEVEM permanecer exclusivamente no cofre do sistema operacional. Criptografia de arquivos em repouso não faz parte do MVP.
- **NFR-008 — Ciclo de vida de recursos**: Conexão de voz, recursos DAVE/Opus, tarefas de eventos, arquivos parciais e subprocessos de IA DEVEM ser encerrados deterministicamente em parada normal, falha, cancelamento ou desligamento, impedindo captura residual e preservando apenas artefatos recuperáveis.
- **NFR-009 — Comunicação operacional**: Toda mensagem de estado, falha ou bloqueio DEVE informar, em linguagem não técnica, o que ocorreu, qual operação foi afetada e qual próxima ação o usuário pode tomar.

### Key Entities

- **Campanha**: Conjunto lógico de sessões e seu acervo consultável, associado ao mestre ou operador local.
- **Sessão**: Ocorrência de jogo registrada, identificada por data/hora, canal de voz, campanha, estado e registro do termo de responsabilidade.
- **Participante**: Pessoa presente em uma sessão, com sua identidade exibida no Discord e seus arquivos de áudio e transcrição associados.
- **Personagem**: Personagem de RPG associado pelo mestre a um participante em uma campanha, preservando a identidade original do Discord.
- **Aceitação do termo**: Evidência registrada no Discord de qual proprietário ou administrador aceitou, para qual servidor, quando e qual versão, após a adição do bot e antes da gravação. Não pertence ao login de operador no aplicativo.
- **Áudio de participante**: Registro de fala separado, pertencente a um participante e a uma sessão.
- **Transcrição**: Texto derivado de um áudio de participante, com indicação de trechos incertos.
- **Resumo de sessão**: Síntese consultável dos fatos da sessão e das respectivas limitações de evidência.
- **Consulta de campanha**: Pergunta do operador com acesso ao acervo e resposta fundamentada nele, com referências às sessões usadas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Em testes com uma sessão de 60 minutos e até 6 participantes, 100% dos participantes que falaram possuem um arquivo de áudio separado, sem atribuição de fala de outra pessoa.
- **SC-002**: Em uma avaliação com 10 trechos de fala claramente audíveis por participante, pelo menos 9 em cada 10 são atribuídos ao participante correto na transcrição.
- **SC-003**: Para 10 perguntas factuais cujas respostas estejam nos resumos de uma campanha, o mestre encontra uma resposta com pelo menos uma sessão de origem indicada em 9 das 10 perguntas.
- **SC-004**: Para perguntas cujo conteúdo não conste do acervo, o chat informa insuficiência de evidência em 100% dos testes, sem apresentar o conteúdo ausente como fato registrado.
- **SC-005**: Em teste de uso com um operador, a seleção da pasta e a localização dos três tipos de artefato por data são concluídas em até 3 minutos, sem assistência técnica.
- **SC-006**: Em todos os testes de gravação, nenhuma captura começa antes da aceitação registrada do termo pelo administrador do servidor.
- **SC-007**: Em teste com 6 participantes, incluindo dois que falam simultaneamente, 100% dos arquivos de áudio capturados são associados ao participante correto e permanecem separados.
- **SC-008**: Em uma sessão encerrada, o mestre consegue localizar seu estado pendente e iniciar ou adiar a transcrição pelo aplicativo em até 1 minuto; nenhuma transcrição é iniciada antes dessa escolha.
- **SC-009**: A avaliação de SC-001 a SC-008 DEVE usar um ambiente de referência documentado, corpus PT-BR consentido e rotulado quando aplicável, roteiro de perguntas, papel do avaliador e método registrado para medir tempo e resultado.

## MVP Scope

O MVP inclui registro consentido em um canal de voz por vez, termo ao adicionar o bot, comandos essenciais do Discord, política de autorização configurável em cada servidor, captura simultânea de áudio separado por participante no aplicativo do usuário que iniciou a sessão, associação participante–personagem, processamento posterior sob escolha desse usuário no aplicativo de PC, transcrição e resumo locais por sessão, organização local por tipo e data, e chat que consulta o acervo de múltiplas campanhas independentes.

Ficam fora do MVP: transmissão ao vivo, edição de áudio, publicação ou sincronização em nuvem, exportação ou importação de sessões, compartilhamento automático entre computadores, colaboração multioperador, aplicativo móvel, automações de backup, integração com plataformas de mesa virtual e suporte a múltiplos idiomas garantido.

## Assumptions

- O bot é adicionado ao servidor Discord; posteriormente o proprietário ou um administrador aceita o termo no próprio Discord antes da gravação. O aceite é distinto do login no aplicativo.
- O usuário que inicia a gravação possui o aplicativo de PC instalado, em execução e conectado à sua conta Discord apenas para vincular sua identidade local; esse login não solicita nem registra aceite do termo. Os modelos, áudios e demais artefatos permanecem no computador desse usuário.
- O servidor Discord já existe, o bot possui as permissões mínimas necessárias para operar nele e os participantes são avisados pelos mecanismos acordados pelo grupo.
- Uma sessão é vinculada a um único canal de voz e não há gravações simultâneas no MVP.
- A instalação mantém no máximo uma gravação ativa; campanhas, canais e servidores não alteram esse limite.
- A gravação captura de forma simultânea as faixas individuais dos participantes presentes; o processamento de transcrição e resumo ocorre somente após o encerramento da sessão e por solicitação explícita do operador que a iniciou no aplicativo.
- A data da sessão é a data local do computador do operador; a identificação também inclui horário para evitar colisões entre sessões no mesmo dia.
- Não há exclusão automática de áudios, transcrições ou resumos; retenção, cópias de segurança e exclusão manual serão planejadas posteriormente.
- O gravador pode remover arquivos manualmente no sistema operacional; essa ação não é uma funcionalidade do aplicativo e o aplicativo não remove automaticamente os demais artefatos ou metadados.
- A qualidade da transcrição varia conforme áudio, idioma, sobreposição de vozes e desempenho do computador; trechos incertos são preferíveis a conteúdo inventado.

