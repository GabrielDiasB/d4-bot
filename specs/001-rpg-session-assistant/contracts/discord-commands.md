# Contrato: comandos Discord

Todos os comandos respondem de modo efêmero quando contiverem diagnóstico operacional.
O conteúdo de sessão nunca é publicado em Discord.

| Comando | Entrada | Pré-condições | Resultado |
|---|---|---|---|
| `/sessao iniciar` | nenhuma | campanha selecionada no aplicativo, termo aceito pelo proprietário/admin no Discord neste servidor, política permite, autor no canal, app responsável vinculado ao autor e conectado, nenhuma captura na instalação | cria sessão na campanha selecionada e anuncia gravação/controladores |
| `/sessao encerrar` | nenhuma | sessão ativa e autor autorizado | encerra captura, preserva arquivos e anuncia estado pendente |
| `/sessao estado` | opcional campanha | política permite | estado sem conteúdo privado e próxima ação |
| `/d4 politica modo:<members|allowlist>` | modo/lista | administrador do servidor Discord | atualiza política local do servidor |
| `/d4 configurar` | nenhuma | bot conectado; proprietário ou administrador no canal selecionado | apresenta termo; confirma e registra no Discord apenas após aceite explícito |

Após adicionar o bot ao servidor, um proprietário ou administrador usa `/d4 configurar`
no canal escolhido e aceita o termo no Discord. O registro autoritativo no Discord contém
servidor, usuário, instante e versão. Se estiver ausente, inválido ou inacessível, a gravação
é bloqueada. O login Discord no aplicativo somente vincula a identidade local e não apresenta
nem registra aceite de termo. O administrador não precisa instalar o aplicativo, mas uma
instância local do bot precisa estar conectada.

O bot publica e fixa o registro no canal escolhido. A leitura deve conferir o autor do bot,
o servidor, a fixação e a versão vigente; a descoberta entre instalações não pode depender
de um cache local como fonte autoritativa. São necessárias permissões de ver e ler o histórico
do canal, enviar e fixar a mensagem. O registro fica visível a quem puder ler o canal.

Erros têm `code`, texto acionável e `next_action`; explicam o ocorrido, a operação afetada
e a próxima ação em linguagem não técnica; não incluem token, caminho completo
do usuário, transcrição ou áudio. Falha da aplicação responsável anuncia interrupção.
