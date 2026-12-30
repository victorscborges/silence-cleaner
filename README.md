# Silence Cleaner

No VS Code, abra esta pasta e selecione o Python 3.10 ou superior. No Windows, use o terminal para instalar a dependência com `py -m pip install -r requirements.txt`. Os executáveis ffmpeg e ffprobe devem estar no PATH. Se necessário, instale com `winget install Gyan.FFmpeg` e reinicie o VS Code.

Execute silence_cleaner.py com o botão Run Python File ou com `py silence_cleaner.py`. Escolha uma pasta. A busca inclui subpastas.

- Sim verifica todas as faixas até encontrar sinal. Só considera silencioso o áudio cujas amostras decodificadas são todas zero, em todos os canais. Ruído mínimo preserva o vídeo.
- Não verifica apenas se há uma faixa de áudio. Essa opção mantém vídeos com faixa silenciosa.
- Cancelar interrompe antes da busca.

Confira os caminhos no terminal. Na confirmação final, Não encerra sem alterar arquivos. Sim envia o conjunto selecionado à Lixeira. Use em disco local com Lixeira ativa. Arquivos com erros detectados ou alterações identificadas antes da remoção são ignorados. A análise não valida a integridade de cada quadro de vídeo. Use em arquivos cuja gravação já terminou.
