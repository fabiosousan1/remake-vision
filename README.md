# Remake Vision N1

Editor web existente com processamento local de MP4. A base de desenvolvimento é `Downloads/remake-vision-oficial`, vinculada ao repositório `fabiosousan1/remake-vision`. A pasta `Downloads/remake-vision-main/remake-vision-main` foi preservada como instalação anterior.

## Iniciar

Execute `ponte-windows/INICIAR_PONTE_N1.bat` e abra a **interface local** indicada no terminal. O iniciador usa um Python funcional com faster-whisper instalado; não impõe Python 3.12 nem reinstala pacotes automaticamente. Esta instalação foi validada com Python 3.14, FFmpeg e os modelos Whisper já presentes.

Pelo PowerShell, a partir da raiz:

```powershell
python ponte-windows/iniciar_n1.py --diagnostico
python ponte-windows/iniciar_n1.py
```

A porta padrão é 8765. Se uma ponte antiga já estiver usando essa porta, preserve a janela existente ou feche-a conscientemente antes de iniciar a nova. Para usar uma porta separada:

```powershell
$env:N1_PORT = "8877"
python ponte-windows/iniciar_n1.py
```

Abra `http://127.0.0.1:8877/` nesse caso. A interface local usa a mesma porta para as chamadas. O site publicado continua apontando para a ponte padrão na porta 8765.

A ponte aceita a origem oficial `https://fabiosousan1.github.io` e sua própria origem local. Somente os arquivos públicos da interface são servidos; arquivos do projeto e caminhos arbitrários não ficam expostos.

## Motores integrados

| Modo | Comportamento |
| --- | --- |
| Edição básica | Corta silêncios, adapta para 1080×1920 e aplica legendas sincronizadas. |
| Cinematográfico N1 | Executa o V14 com enquadramento, legendas, títulos, ajustes de cor, zoom e áudio. |
| Remotion | Usa a composição React existente com vídeo, áudio, legendas e títulos, exportando H.264/AAC em BT.709. |
| Editar com referência | Analisa os MP4 selecionados, adapta paleta, contraste, saturação, ritmo visual, zoom e composição, e gera um MP4 por vídeo bruto. |
| Profissional em camadas | Usa o modelo de comparação inspirado em TESTE_V14: duas janelas sincronizadas, grade, brilho, fonte Montserrat local, legendas, grafismos vetoriais e moldura de celular. |

Todos os modos passam pelo `motor_hibrido_n1.py`. Selecionar uma referência ativa automaticamente **Editar com referência**. É possível enviar até 30 vídeos brutos e 10 referências por lote. Os arquivos são processados em sequência; se um falhar, os seguintes continuam e cada resultado tem seu próprio download. O envio HTTP usa o mesmo roteador executado pelo terminal. Há também rotas CLI de cortes e legendas independentes:

```powershell
python ponte-windows/motor_hibrido_n1.py edicao --engine basic --video entrada.mp4 --saida saida_nova.mp4
python ponte-windows/motor_hibrido_n1.py edicao --engine custom --instructions premium --video entrada.mp4 --saida saida_nova.mp4
python ponte-windows/motor_hibrido_n1.py edicao --engine remotion --video entrada.mp4 --saida saida_nova.mp4
python ponte-windows/motor_hibrido_n1.py edicao --engine reference --reference exemplo.mp4 --video entrada.mp4 --saida referencia_nova.mp4
python ponte-windows/motor_hibrido_n1.py edicao --engine professional --reference exemplo.mp4 --video entrada.mp4 --saida profissional_novo.mp4
python ponte-windows/motor_hibrido_n1.py cortes --video entrada.mp4 --saida cortes_novos.mp4
python ponte-windows/motor_hibrido_n1.py legendas --video entrada.mp4 --saida legendado_novo.mp4
```

Os arquivos de saída devem ser novos. O arquivo original é preservado. O modo com referência integra o REMAKER existente, com transcrição automática. A Central e os protótipos HyperFrames continuam preservados.

Para a montagem profissional, selecione a referência e escolha **Profissional em camadas**. Esse modelo mantém a duração completa e uma só faixa de voz. A geometria das janelas e os desenhos são definidos no modelo; a referência ajusta a cor de destaque e o ciclo visual. Não é uma reconstrução automática de qualquer efeito ou objeto 3D. Consulte `MODELO_PROFISSIONAL_N1.md` para prévia, estrutura e manutenção.

## Instruções e referências

A captação agora reconhece links de Instagram, TikTok, Pinterest e YouTube, fornece códigos estáveis, aceita cadastro em lote e organiza Reels, Stories, carrosséis e vídeos por objetivo. A aba **Captação de referências** inclui buscas dos três temas escolhidos, geração/cópia de comandos, candidatos do YouTube e fila de análise técnica. Consulte `PLATAFORMAS_N1.md` para uso, limites de acesso, análises reais e comandos do terminal. O protocolo base está em `COMANDO_REFERENCIAS_N1.txt`.

No modo cinematográfico, separe os comandos por vírgulas. Exemplo: `premium, zoom, legendas por frases`. O modo com referência aceita os mesmos comandos como ajustes opcionais. Os modos básico e Remotion mantêm seus próprios motores mesmo quando há instruções salvas no campo. Referências selecionadas precisam ser aplicadas no modo correspondente ou removidas; não são ignoradas silenciosamente.

Pedidos reconhecidos para analisar os MP4s de referência geram um plano explícito antes do upload. O pedido original é preservado, as limitações são exibidas e somente os ajustes disponíveis são enviados ao motor. Comandos de pesquisa de links podem ser encaminhados à aba Captação pelo botão ao lado do campo. Isso evita o erro de tratar o protocolo de análise como uma lista de comandos do editor; não oferece interpretação livre de qualquer texto por IA.

Estilos: `cinematografico`, `educativo`, `premium`. Ajustes: `cinema`, `laranja`, `zoom`, `legendas por frases`, `audio profissional`, `motion graphics`, `titulos animados`, `transicoes`. Acentos são aceitos. Sem instruções, aplica-se o estilo cinematográfico. São regras locais; não há interpretação livre por IA.

Trilha sonora, efeitos sonoros, B-roll e tela dividida ainda não estão integrados ao V14. A ponte rejeita esses pedidos antes de receber o vídeo.

A galeria de referências em IndexedDB foi preservada, com importação de MP4, objetivos, filtros e seleção para consulta. A primeira referência define a paleta de destaque e fundo. Ritmo, contraste, saturação e movimento usam as medidas agregadas do conjunto. A detecção de mais de um rosto pode selecionar uma composição com painel de texto e vídeo. A análise é heurística: não copia cenários, pessoas, falas, 3D ou B-roll da referência. O áudio e a duração do bruto são preservados neste modo. Os dados que já estavam salvos no site publicado continuam naquela origem; a interface local possui seu próprio armazenamento no navegador.

A seção **Reels** também mostra os MP4 existentes em `Downloads/videos de referencias` e `Downloads/ESTILO_N1_Referencias`, incluindo subpastas. As categorias já presentes nas pastas são respeitadas; arquivos sem categoria aparecem em Outras referências de Reels. Cópias idênticas são unificadas por SHA-256. Os originais são lidos sem mover ou alterar arquivos e não são enviados ao GitHub. Cada cartão permite assistir e adicionar o vídeo à seleção da edição. Use **Atualizar referências do computador** após acrescentar arquivos nessas pastas. As importações já salvas em IndexedDB continuam disponíveis. A ponte fornece a lista e os vídeos por identificadores; não aceita caminhos arbitrários. A reprodução usa HTTP Range para permitir avançar e retroceder.

As referências desta instalação receberam títulos e categorias sugeridas após inspeção dos quadros, preenchendo Alcance / viral, Autoridade, Engajamento e Vendas. O catálogo editorial fica em `ponte-windows/catalogo_reels_n1.json`, sem incorporar os arquivos de vídeo. A categoria explícita da pasta tem prioridade. Em **Categoria deste Reel**, cada vídeo pode ser reclassificado pelo usuário; a escolha fica salva neste navegador e prevalece na galeria. A categoria indica uma organização editorial, sem prometer resultados de audiência. Na página publicada, a Ponte N1 atualizada precisa estar aberta para acessar os vídeos locais.

A galeria unifica também os vídeos das pastas com os importados no navegador por SHA-256, independentemente do nome ou da categoria. Importações antigas recebem a identificação de conteúdo sem excluir os arquivos armazenados. Reimportar a mesma mídia não cria outro registro. Versões equivalentes inspecionadas podem ser agrupadas explicitamente pelo campo `duplicateOf` do catálogo: nesta instalação, a cópia da referência com legendas em português é preferida, resultando em 21 referências visíveis. Os arquivos originais e os links de reprodução das versões anteriores continuam preservados.

## Resultados e reconexão

MP4 de entrada: até 250 MB. O resultado pode ser assistido e baixado pelo editor. Remover da visualização exige confirmação e preserva o arquivo no computador.

Vídeos, logs, perfis das referências e estado da última edição ficam em `Downloads/ESTILO_N1_Editados`. Cada MP4 do modo com referência possui um relatório JSON com as medidas utilizadas. Os uploads recebem identificadores aleatórios, são verificados por FFprobe e os temporários aceitos no lote são removidos ao concluir. Os arquivos originais selecionados não são modificados. A recuperação funciona após reabrir a página e após reiniciar a ponte, incluindo os itens já concluídos de um lote. Itens que estavam pendentes são identificados como interrompidos. Uma edição interrompida pelo encerramento da ponte é indicada como interrompida e pode ser reenviada; não há retomada de renderização parcial.

Uma resposta de upload perdida não libera imediatamente outro envio. O editor consulta a ponte e bloqueia duplicação enquanto houver um trabalho em execução.

## Dependências e manutenção

Remotion, renderer e bundler estão fixados em **4.0.548**. A dependência `ws` é fixada em **8.23.1** por override. O lockfile está versionável e a instalação antiga do Remotion 4.0.300 foi preservada na segunda pasta. As dependências Python e os modelos Whisper existentes não foram substituídos.

`INSTALAR_REMOTION.bat` reaproveita a instalação se as versões coincidirem com o manifesto; caso contrário, usa `npm ci` para instalar o lockfile. A instalação comum da ponte não atualiza pacotes automaticamente. A primeira transcrição de um modelo ainda não disponível poderá exigir seu download.

Google Docs/Drive exigem a autorização do usuário e uma origem habilitada no cliente OAuth do projeto. Os testes automatizados simulam esses serviços e o Pinterest; não acessam contas pessoais nem baixam Pins reais.

## Verificações

Na raiz:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
node --test tests/editor-n1.test.cjs
python tests/render_smoke.py
```

Com a ponte atualizada aberta na porta 8877 e um MP4 de teste com fala:

```powershell
python tests/render_real_n1.py caminho/entrada_fala.mp4 --url http://127.0.0.1:8877
node tests/browser_n1.cjs http://127.0.0.1:8877/ caminho/entrada_fala.mp4
python tests/render_reference_real.py --url http://127.0.0.1:8877 --video bruto1.mp4 --video bruto2.mp4 --reference exemplo.mp4
```

O teste de navegador usa o Chrome e as bibliotecas do Remotion já instalados. A bateria inclui seleção múltipla, envio de duas referências para dois vídeos, exibição da análise e download individual após falha parcial. A variável `REMOTION_BROWSER_EXECUTABLE` permite indicar outro Chrome/Edge. O teste real verifica os três motores pela API, reenvio concorrente, resolução, duração, áudio, formato de cor, decodificação e integridade do original. O smoke test curto simula a transcrição; o teste real não simula os motores.

`N1_DATA_DIR` permite isolar os dados da ponte durante testes. `HF_HUB_OFFLINE=1` limita o Whisper aos modelos em cache. `N1_WHISPER_MODEL` permite escolher explicitamente outro modelo durante diagnóstico.

Evidências desta auditoria: `.artifacts/validacao_n1/`. Backups das duas pastas e diferenças do Git: `.backups/20261206_020206/`. Essas pastas e os módulos instalados estão excluídos do Git. Consulte `AUDITORIA_N1.md` para a auditoria anterior e `REFERENCIAS_N1.md` para a integração de referências e lotes.

## Publicação

Nenhuma publicação é automática. Antes de atualizar o GitHub, revisar as alterações, executar as verificações e obter aprovação explícita do responsável. Esta etapa de manutenção mantém as alterações locais até essa aprovação.
