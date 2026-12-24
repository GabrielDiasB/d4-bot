# Research

## Decisões

### Uma instalação ativa por operador no MVP

**Decisão**: pressupor que cada operador mantenha somente uma instalação ativa vinculada à
sua conta Discord. Não há detecção nem coordenação entre computadores no MVP; caso duas
instalações estejam ativas, não há garantia sobre qual receberá o comando. O limite de uma
gravação ativa por instalação continua válido. Decisão aprovada pelo proprietário em 2026-12-24.

### Python 3.12 e PySide6

**Decisão**: Python, por direcionamento do produto, e PySide6 para a UI.

**Racional**: PySide6 é a ligação oficial de Qt para Python, funciona em Windows e
Linux e oferece empacotamento standalone. Python orquestra bem o bot e os processos
de IA.

**Alternativas**: Rust/Tauri consumiria menos e tem voz mais madura, mas foi rejeitado;
Electron/TS aumenta RAM sem resolver voz; Tkinter não atende bem UX/deploy.

### Discord, DAVE e captura

**Decisão**: Py-Cord com recepção DAVE fixada após um spike de áudio, escondido por
`RecordingPort` e `DiscordPort`.

**Racional**: mantém comandos e bot no processo Python. DAVE é obrigatório pelo
Discord desde 2026, portanto o teste real de captura é gate de release.

**Alternativas**: `discord.py` com extensões de receive permanece experimental;
`discord.py-self` automatiza conta de usuário e é excluído; serviço Rust separado
amplia IPC e não segue a escolha de Python.

### Faixas por falante

**Decisão**: PCM/WAV mono 16 kHz por SSRC/membro Discord, em segmentos recuperáveis.

**Racional**: SSRC identifica a origem, tornando diarização ML desnecessária, mais
cara e menos confiável. WAV facilita recuperação e Whisper. Estimativa: ~115 MB/h
por participante; seis participantes consomem ~0,7 GB/h.

**Alternativas**: Opus economiza disco, mas aumenta complexidade; pyannote adiciona
modelo pesado sem benefício quando as faixas já são individuais.

### Transcrição CPU-first

**Decisão**: `whisper.cpp` e modelo GGUF multilíngue pequeno/base quantizado.

**Racional**: CPU local como padrão, com CUDA/Vulkan opcional, sem a matriz de
PyTorch/cuBLAS/cuDNN. Processamento posterior torna aceitável ser mais lento.

**Alternativas**: `faster-whisper` pode ser mais rápido em CUDA, mas torna empacotamento
Windows/Linux CPU mais frágil; APIs remotas violam local-first.

### Busca semântica e geração local

**Decisão**: `llama.cpp` para chat e embeddings; modelo gerador 3–4B Q4, embedding
multilíngue compacto, `sqlite-vec` e FTS5. Buscar resumo primeiro, transcrição depois.

**Racional**: busca semântica desde MVP, sem enviar texto para fora. Em 16 GB, os
modelos executam um por vez para conter RAM. FTS5 é complemento explicável e fallback.

**Alternativas**: Ollama adiciona serviço instalado; sentence-transformers traz PyTorch;
apenas FTS5 não cumpre a decisão por semântica.

### Armazenamento e testes

**Decisão**: SQLite WAL + arquivos portáveis; pytest/pytest-qt/Hypothesis e E2E opt-in.

**Racional**: transações/consulta sem servidor, mantendo acervo navegável. E2E real é
necessário para Discord, mas não deve tornar os testes cotidianos instáveis.

**Alternativas**: JSON puro não garante consulta/retomada; Postgres adiciona serviço;
banco/cloud viola escopo.

## Perfil econômico

| Recurso | Orçamento |
|---|---|
| CPU | 4 núcleos modernos; captura prioritária; IA posterior em fila única |
| RAM | 16 GB; gerador Q4 ~2,5–3,5 GB e embedding ~0,5–1 GB, nunca simultâneos |
| GPU | Não exigida; aceleração é oportunista |
| Disco | Mínimo 10 GB livre para modelos e sessões; aviso preventivo |
| Custo | Sem API/servidor; apenas disco, download inicial e energia |

## Fontes

- [Discord Voice Connections](https://docs.discord.com/developers/topics/voice-connections) e [OAuth2](https://docs.discord.com/developers/topics/oauth2).
- [PySide6 deployment](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html).
- [whisper.cpp](https://github.com/ggml-org/whisper.cpp) e [faster-whisper](https://github.com/SYSTRAN/faster-whisper).
- [llama.cpp server/embeddings](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).
