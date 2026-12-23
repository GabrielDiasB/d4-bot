# Contrato: comandos Discord

Todos os comandos respondem de modo efêmero quando contiverem diagnóstico operacional.
O conteúdo de sessão nunca é publicado em Discord.

| Comando | Entrada | Pré-condições | Resultado |
|---|---|---|---|
| `/sessao iniciar` | nenhuma | campanha selecionada no aplicativo, termo aceito pelo admin na instalação do bot neste servidor, política permite, autor no canal, exatamente um app local vinculado ao autor, nenhuma captura na instalação | cria sessão na campanha selecionada e anuncia gravação/controladores |
| `/sessao encerrar` | nenhuma | sessão ativa e autor autorizado | encerra captura, preserva arquivos e anuncia estado pendente |
| `/sessao estado` | opcional campanha | política permite | estado sem conteúdo privado e próxima ação |
| `/d4 politica modo:<members|allowlist>` | modo/lista | administrador do servidor Discord | atualiza política local do servidor |

Ao adicionar o bot ao servidor, o administrador aceita o termo antes de confirmar
a instalação. Esse fluxo grava localmente `guild`, administrador, instante e versão
do termo; portanto não há comando Discord para aceite de responsabilidade. O login Discord no
aplicativo, feito posteriormente por cada operador, somente vincula sua identidade
local e não apresenta nem registra aceite de termo.

Erros têm `code`, texto acionável e `next_action`; explicam o ocorrido, a operação afetada
e a próxima ação em linguagem não técnica; não incluem token, caminho completo
do usuário, transcrição ou áudio. Falha da aplicação responsável anuncia interrupção.
