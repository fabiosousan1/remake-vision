# Edição com referências e processamento em lote — N1

Entrega local em 06/12/2026. Publicação desta funcionalidade aguardando aprovação do responsável.

## O que foi resolvido

Selecionar uma referência agora ativa **Editar com referência**. O editor envia os arquivos à ponte, mede seu estilo visual e aplica essas medidas a cada vídeo bruto. A referência deixa de ser apenas uma prévia consultiva nesse modo. Não é necessário digitar um prompt para usar a referência.

São aceitos até **30 vídeos brutos** e **10 referências** por lote, com **250 MB por arquivo**. Há fila sequencial, estado por vídeo, recuperação dos resultados e botões individuais para assistir e baixar. Um vídeo com falha não impede os seguintes de serem processados. Referências não são ignoradas silenciosamente caso outro motor esteja selecionado.

## O que é medido e aplicado

- Paleta de fundo e destaque a partir dos pixels da primeira referência.
- Contraste, saturação e movimento agregados do conjunto de referências.
- Intervalo visual medido a partir de mudanças de quadros e usado na cadência do zoom e dos painéis.
- Sugestão de composição com painel quando a referência apresenta múltiplos rostos em parte das amostras.
- Legendas sincronizadas com a fala do vídeo bruto, geradas pelo Whisper local existente.
- Normalização de áudio, animação das legendas e entrada/saída conforme os comandos opcionais.

A primeira referência define a paleta. As demais participam das medidas agregadas; referências de estilos contraditórios não são copiadas literalmente. As medidas são heurísticas e o painel usa trechos da transcrição, sem reescrever a fala. Não há promessa de reproduzir pessoas, cenários, 3D, B-roll, música ou todos os efeitos de uma referência. As limitações também constam no perfil JSON gerado.

## Implementação

O motor existente `remaker_pro_n1.py` foi integrado, preservando sua entrada CLI anterior. O adaptador `edicao_referencia_n1.py` faz a transcrição automática e passa o perfil medido ao renderizador. `estilo_referencia_n1.py` mede as referências. `arquivos_edicao_n1.py` cuida dos uploads e valida o lote.

A API mantém as rotas antigas e acrescenta:

| Rota | Finalidade |
| --- | --- |
| `POST /edit-assets?role=reference` | Receber e validar um MP4 de referência; devolver um identificador aleatório. |
| `POST /edit-assets?role=video` | Receber e validar um MP4 bruto. |
| `POST /edit-batch` | Iniciar a fila com os identificadores dos vídeos e referências. |
| `POST /edit-assets/discard` | Remover uploads temporários não usados, sem tocar em itens em processamento. |
| `GET /edit-status` | Consultar fila, perfil e resultados individuais. |
| `GET /edit-result?item=0` | Assistir/baixar um resultado específico. |

Os nomes recebidos do navegador não são usados como caminhos. Os temporários do lote aceito são removidos ao concluir; os arquivos originais permanecem intactos. O estado persistido recupera os vídeos concluídos após reiniciar a ponte. Itens interrompidos são identificados individualmente. Lotes usam os mesmos modelos e bibliotecas já instalados; não foi necessário instalar dependências.

A galeria continua no mesmo IndexedDB. Adicionar uma referência pela galeria preserva as já selecionadas, até o limite. Carregar um estilo salvo mantém o modo com referência. A interface informa a análise aplicada e apresenta os erros do lote separadamente.

## Validação dos controles

- **24 testes Python aprovados**, incluindo cores medidas, múltiplas referências, tokens, uploads corrompidos, limites, falha parcial, recuperação e downloads por índice.
- **16 testes Node aprovados**, incluindo seleção automática do modo, transporte de todos os arquivos e preservação das referências ao carregar um estilo.
- **12 grupos aprovados em Chrome real**, preservando a bateria anterior e acrescentando dois brutos com duas referências.
- Prévia e download testados contra a **API real**, com dois MP4 reais de tamanhos e durações diferentes. O arquivo retornado pela ponte principal foi conferido por hash.

Nos testes de botões, Google/Drive/Pinterest continuam simulados. Na edição com referência, os renders, a análise visual, a transcrição, a reprodução e os downloads foram reais.

## Testes reais de renderização

Foi processado um lote contendo o vídeo bruto selecionado pelo usuário (66,458771 s) e um vídeo sintético de fala (8,706939 s), usando a referência selecionada (26,4 s). Os resultados foram:

| Entrada | Duração final | Bytes | Resolução | Áudio/legendas |
| --- | --- | --- | --- | --- |
| Vídeo bruto do usuário | 66.525333 s | 29121056 | 1080×1920 | AAC e legendas reais |
| Vídeo de fala de teste | 8.800010 s | 2279014 | 1080×1920 | AAC e legendas reais |

A referência produziu destaque **#BAC707**, ritmo visual medido de **5,25 s** e composição com painéis. O vídeo completo do usuário recebeu seis intervalos de painéis. Os MP4 foram decodificados integralmente pelo FFmpeg, os quadros foram inspecionados e os hashes dos originais permaneceram iguais.

Um teste adicional usou o mesmo vídeo bruto com duas referências sintéticas diferentes. As cores medidas foram **#FEA400** e **#7F007E**. A diferença média entre os pixels renderizados foi **4.438**, confirmando que a referência influencia a imagem, além de aparecer no relatório.

O lote de dois vídeos levou 485.4 s nesta máquina, incluindo transcrição, renderização e validações. Esse tempo não é uma estimativa para outros arquivos.

Evidências locais, ignoradas pelo Git: `.artifacts/referencias/`. Incluem perfis, logs, relatórios, comparação de pixels, capturas do navegador e os MP4 de teste. Nenhum vídeo pessoal foi incluído nos arquivos a publicar.

## Uso e publicação

A ponte principal já foi atualizada localmente na porta 8765, sem interromper uma edição ativa. A interface para testar a função antes da publicação é **http://127.0.0.1:8765/**. O vídeo real validado está disponível no resultado recuperado pela ponte.

O site do GitHub continua com a versão anteriormente publicada até a aprovação desta entrega. As dependências existentes, as funções antigas e os originais foram preservados. Backup anterior às alterações: `.backups/referencias_20261206_163801/fontes.zip`; o estado anterior da ponte principal também foi guardado nessa pasta.

Para repetir a validação: comandos no README e `tests/render_reference_real.py`. Para verificar as duas prévias e os downloads reais de um lote de dois itens: `node tests/browser_reference_result.cjs http://127.0.0.1:8878/` com a ponte de testes correspondente aberta.
