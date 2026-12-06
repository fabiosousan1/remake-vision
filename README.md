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

Todos os modos passam pelo `motor_hibrido_n1.py`. O envio HTTP usa o mesmo roteador executado pelo terminal. Há também rotas CLI de cortes e legendas independentes:

```powershell
python ponte-windows/motor_hibrido_n1.py edicao --engine basic --video entrada.mp4 --saida saida_nova.mp4
python ponte-windows/motor_hibrido_n1.py edicao --engine custom --instructions premium --video entrada.mp4 --saida saida_nova.mp4
python ponte-windows/motor_hibrido_n1.py edicao --engine remotion --video entrada.mp4 --saida saida_nova.mp4
python ponte-windows/motor_hibrido_n1.py cortes --video entrada.mp4 --saida cortes_novos.mp4
python ponte-windows/motor_hibrido_n1.py legendas --video entrada.mp4 --saida legendado_novo.mp4
```

Os arquivos de saída devem ser novos. O arquivo original é preservado. Os módulos históricos e os protótipos da Central, REMAKER e HyperFrames continuam no projeto; não substituem os três motores web da tabela.

## Instruções e referências

No modo cinematográfico, separe os comandos por vírgulas. Exemplo: `premium, zoom, legendas por frases`. Os modos básico e Remotion mantêm seus próprios motores mesmo quando há instruções salvas no campo.

Estilos: `cinematografico`, `educativo`, `premium`. Ajustes: `cinema`, `laranja`, `zoom`, `legendas por frases`, `audio profissional`, `motion graphics`, `titulos animados`, `transicoes`. Acentos são aceitos. Sem instruções, aplica-se o estilo cinematográfico. São regras locais; não há interpretação livre por IA.

Trilha sonora, efeitos sonoros, B-roll e tela dividida ainda não estão integrados ao V14. A ponte rejeita esses pedidos antes de receber o vídeo.

A galeria de referências em IndexedDB foi preservada, com importação de MP4, objetivos, filtros e seleção para consulta. A referência pode ser assistida ao lado do vídeo bruto; ela não é aplicada automaticamente pelos três motores web. Os dados que já estavam salvos no site publicado continuam naquela origem; a interface local possui seu próprio armazenamento no navegador.

## Resultados e reconexão

MP4 de entrada: até 250 MB. O resultado pode ser assistido e baixado pelo editor. Remover da visualização exige confirmação e preserva o arquivo no computador.

Vídeos, logs e estado da última edição ficam em `Downloads/ESTILO_N1_Editados`. A recuperação funciona após reabrir a página e após reiniciar a ponte. Uma edição interrompida pelo encerramento da ponte é indicada como interrompida e pode ser reenviada; não há retomada de renderização parcial.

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
node tests/browser_n1.cjs http://127.0.0.1:8877/
```

O teste de navegador usa o Chrome e as bibliotecas do Remotion já instalados. A variável `REMOTION_BROWSER_EXECUTABLE` permite indicar outro Chrome/Edge. O teste real verifica os três motores pela API, reenvio concorrente, resolução, duração, áudio, formato de cor, decodificação e integridade do original. O smoke test curto simula a transcrição; o teste real não simula os motores.

`N1_DATA_DIR` permite isolar os dados da ponte durante testes. `HF_HUB_OFFLINE=1` limita o Whisper aos modelos em cache. `N1_WHISPER_MODEL` permite escolher explicitamente outro modelo durante diagnóstico.

Evidências desta auditoria: `.artifacts/validacao_n1/`. Backups das duas pastas e diferenças do Git: `.backups/20261206_020206/`. Essas pastas e os módulos instalados estão excluídos do Git. Consulte `AUDITORIA_N1.md` para resultados e limitações.

## Publicação

Nenhuma publicação é automática. Antes de atualizar o GitHub, revisar as alterações, executar as verificações e obter aprovação explícita do responsável. Esta etapa de manutenção mantém as alterações locais até essa aprovação.
