# Camadas do apresentador e prévia curta

## Como usar

1. Escolha a referência clara/escura já modelada e seu vídeo bruto.
2. Marque **Camadas avançadas · recortar apresentador**.
3. Para conferir primeiro, marque **Testar primeiro · prévia de 12 segundos**.
4. Selecione música e efeitos, se desejar, e use **Executar instruções**.
5. Compare a referência e a edição. Para exportar tudo, desmarque a prévia e execute novamente.

Os comandos principais continuam sendo Executar instruções, Baixar MP4 editado e Remover vídeo sem salvar. Uma prévia aparece identificada como prévia e é baixada como `VISION_previa_12s.mp4`.

## Escopo

- Primeira versão: referência de cartões claros/escuros identificada pelo SHA-256 `ec3a813c20efeb6637c3c7de416e719e8f478186d363fbe79d120944f31f0101`.
- Apresentador separado do fundo com RVM MobileNetV3 em ONNX Runtime CPU; máscara natural combinada com a máscara circular nas cenas de avatar.
- Fundos, painel arredondado, apresentador, cartões e legendas em camadas. O painel fica atrás da cabeça, sem atravessar o rosto.
- Entrada do apresentador com movimento de desaceleração e destaque por palavra nas legendas. Textos adaptados ao assunto do bruto.
- Prévia: até 12 segundos em 540 × 960. Completo: duração do bruto em 1080 × 1920, 30 fps, com uma única faixa de voz.
- As opções de música e efeitos continuam usando o mixer existente.
- Outras referências continuam disponíveis na edição padrão. Ativar recorte para uma referência sem este modelo gera uma explicação antes da renderização, em vez de uma substituição silenciosa.

Não é reconstrução automática universal nem cópia pixel a pixel. O recorte deve ser revisado em cabelo, mãos e objetos. Material com outra fala usa trechos da própria transcrição, sem importar afirmações da referência.

## Desempenho e preservação

O primeiro recorte em CPU é demorado. A transcrição e as camadas são armazenadas por hash do bruto e versão/configuração do processamento. Uma prévia reaproveita o recorte completo, caso já exista; caso contrário, recorta apenas seu trecho. Uma renderização completa não usa um recorte parcial como se fosse completo.

Modelo externo: [Robust Video Matting](https://github.com/PeterL1n/RobustVideoMatting), GPL-3.0. Pesos obtidos da distribuição oficial, verificados por tamanho e SHA-256. Pesos e caches ficam fora do Git. Nenhum pacote já instalado é substituído.

O status informa transcrição, recorte e composição; o percentual da composição vem do tempo codificado pelo FFmpeg. As porcentagens representam cada etapa, não uma previsão do tempo total.

## Arquivos

- `modelo_camadas_n1.py`: plano, transcrição em cache, composição e validação do MP4.
- `recorte_n1.py`: inferência sequencial, máscara e cache verificado.
- `progresso_n1.py`: leitura limitada do log do trabalho atual.
- Os candidatos de interface e instalação ficam em `.artifacts/camadas-preview/`; os backups anteriores ficam em `.backups/`.

Publicação no GitHub exige a aprovação do responsável, conforme a instrução original do projeto.
