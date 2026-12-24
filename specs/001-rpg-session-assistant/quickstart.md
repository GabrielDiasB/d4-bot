# Quickstart de validação

## Pré-requisitos

Windows/Linux x64, 16 GB RAM, 10 GB livres, servidor e contas Discord de teste,
participantes consentidos, app instalado, cofre de token configurado e modelos
locais já baixados/verificados.

## Captura

1. Adicione o bot ao servidor de teste. Com uma instância do bot conectada, o proprietário
   ou administrador executa `/d4 configurar` em um canal existente e aceita o termo no Discord.
2. Como operador, instale/abra o app, escolha uma raiz vazia e entre com Discord;
   esse login não exibe nem pede aceite de termo.
3. Configure a política, associe dois personagens e entre no canal de voz.
4. Execute `/sessao iniciar`; fale simultaneamente; execute `/sessao encerrar`.

Esperado: confirmação no Discord, sessão pendente e WAV distinto por falante em
`audios/<data>/`. Ao simular queda, estado é `interrupted`, artefatos completos
permanecem e Discord recebe aviso.

## Processamento e consulta

1. Confirme que uma sessão pendente não inicia trabalho sozinha.
2. Inicie transcrição, depois resumo; interrompa um job e reinicie o app.
3. Faça pergunta parafraseada de uma sessão e outra sem evidência.

Esperado: transcrições individuais/incertezas marcadas, artefatos não sobrescritos,
retomada disponível; busca semântica retorna sessões-fonte e a ausência de evidência
é declarada.

```text
python -m pytest tests/unit tests/contract
python -m pytest tests/integration
python -m pytest -m discord_e2e
```

O E2E é opt-in, com credenciais de teste, nunca de produção.
