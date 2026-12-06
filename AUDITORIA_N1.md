# Auditoria e manutenção — Remake Vision N1

Data: 06/12/2026. Responsável técnico desta etapa: Codex / ChatGPT.

A base oficial foi corrigida e os três motores web foram integrados ao mesmo roteador. Foram concluídos 15 testes Python, 12 testes Node, 11 grupos de verificações em Chrome real e renderizações reais nos três motores, além das duas rotas CLI de cortes e legendas. A instalação Node ativa foi atualizada para Remotion 4.0.548; o npm audit passou de 16 ocorrências para zero. A auditoria foi concluída antes da publicação; a aprovação para publicar foi recebida depois, nesta conversa.

## Comparação das pastas e backups

| Local | Constatação | Decisão |
| --- | --- | --- |
| `Downloads/remake-vision-oficial` | Repositório Git existente, HEAD `6bc0ce2`, alterações locais mais recentes e novos testes. | Base ativa para desenvolvimento e manutenção. |
| `Downloads/remake-vision-main/remake-vision-main` | Cópia anterior, com Remotion 4.0.300 instalado e sem as correções recentes. | Preservada integralmente como instalação anterior. |

O HTML publicado e o `index.html` remoto da branch main foram comparados por conteúdo: ambos coincidiam com o HEAD local antes das alterações desta etapa (55.568 bytes). Isso permitiu recuperar a galeria que havia sido removida das alterações locais em andamento. A escolha da base considerou o conteúdo, não apenas a data de modificação dos arquivos.

Backups anteriores às alterações: `.backups/20261206_020206/oficial.zip` e `main.zip`. Os ZIPs foram verificados; `manifest.json` registra hashes SHA-256. Foram preservados também `staged.patch`, `unstaged.patch` e `git-status.txt`. Os módulos instalados e o diretório `.git` não foram duplicados nos ZIPs; permaneceram no computador. A conferência final confirmou que os 71 arquivos-fonte da segunda pasta continuam idênticos ao backup. A instalação antiga continua em 4.0.300 e não é a base ativa.

## Auditoria do código e correções

| Falha encontrada | Correção aplicada | Evidência |
| --- | --- | --- |
| Iniciador dependia de um Python 3.12 que retornava acesso negado neste ambiente e fixava PyAV antigo. | Seleção de Python funcional, diagnóstico explícito e nenhuma reinstalação automática. Python 3.14 existente utilizado. | Inicialização e renderizações reais. |
| Diferentes caminhos de transcrição e incompatibilidade potencial da decodificação via PyAV. | Áudio decodificado por FFmpeg e transcrição compartilhada em `midia_n1.py`. | Fala sintética em português transcrita pelo Whisper real, sem mocks. |
| Instruções sem suporte falhavam depois de processamento custoso. | Validação antes do upload e da renderização; limite de 2.000 caracteres. | Testes HTTP e de instruções. |
| Motores web usavam caminhos diferentes; rotas CLI de cortes e legendas estavam reservadas. | Roteamento comum para básico, V14 e Remotion; implementação das rotas CLI. | Três renders HTTP e dois renders CLI. |
| Recuperação e prévias haviam sido removidas das alterações locais. | Prévia bruta/editada, reconexão, bloqueio de reenvio, salvamento e confirmação de remoção restaurados. | Node e Chrome real. |
| Galeria de referências do site publicado estava ausente localmente. | Galeria IndexedDB restaurada, mantendo nome do banco e estrutura dos registros. | Importação, filtro, seleção e persistência após reabrir. |
| Ponte não servia a interface local nem recuperava o resultado depois de reiniciar. | Rotas estáticas restritas, origem local exata e persistência de estado. | Testes HTTP e reinício real com recuperação do último resultado. |
| Porta 8765 já possuía uma ponte antiga; servidores podiam disputar a porta no Windows. | Bind exclusivo e mensagem de conflito; validação isolada na porta 8877. | Ponte antiga preservada e interface atual acessível separadamente. |
| Arquivos de saída existentes podiam ser sobrescritos por funções de edição. | Validação explícita de saída nova e preservação do original. | Testes de integridade e hash do MP4 de entrada. |
| Container inválido causava erro pouco claro. | Rejeição antes da transcrição com mensagem legível e log local. | Teste real do worker com arquivo corrompido, mantendo resultados anteriores. |
| Importação JSON podia aceitar categorias inválidas. | Normalização de categorias e limite de tamanho do backup. | Importação em navegador real com categoria numérica. |
| Instaladores de recursos baixavam e executavam código de outro repositório. | Execução dos módulos locais existentes, sem substituir scripts por downloads remotos. | Revisão de código; instaladores não executados contra recursos pessoais. |
| `editor_n1_v8.py` tinha erro de indentação. | Bloco de renderização corrigido. | Sintaxe dos 49 módulos Python verificada. |
| Remotion exportava cor em faixa completa (`yuvj420p`) apesar da configuração inicial. | BT.709 e faixa limitada explicitados. | Nova renderização e ffprobe: `yuv420p`. |

Os instaladores e o worker agora usam o Python selecionado, sem invocar uma instalação diferente pelo `py -3`. A ponte atualizada recusa o modo personalizado quando detecta uma versão antiga da API.

## Auditoria das dependências

A auditoria inicial apontou 16 ocorrências npm: 8 críticas, 3 altas e 5 baixas. A versão instalada do Remotion estava abaixo da correção da [vulnerabilidade de execução de código documentada no GitHub Advisory](https://github.com/advisories/GHSA-2jqp-f4gr-44fr). Havia também dependências transitivas antigas, incluindo [extract-zip sem correção publicada para o alerta identificado](https://github.com/advisories/GHSA-jmr9-qjv8-65gv).

A instalação original foi preservada na segunda pasta. A pasta oficial recebeu uma cópia independente e então foi atualizada: `remotion`, `@remotion/renderer` e `@remotion/bundler` em **4.0.548**, `ws` em **8.23.1** via override e `zod` em **4.6.7** na árvore atual. O novo lockfile fixa a resolução. O relatório final do npm audit contém **zero ocorrências**. Isso descreve os alertas retornados pelo registro nesta data, não uma garantia geral de ausência de vulnerabilidades.

Python, FFmpeg, bibliotecas Python e modelos Whisper já instalados foram mantidos. Os imports utilizados pelo projeto foram inspecionados. `fcntl` aparece somente nos ramos Unix; no Windows os módulos correspondentes utilizam `msvcrt`.

Evidências locais: `npm-audit.json`, `npm-audit-depois.json`, `dependency-versions.json` e `static-audit.json` em `.artifacts/validacao_n1/`.

## Validação dos botões do site

O navegador real utilizado foi Chrome headless, em perfil temporário isolado, sem acessar o perfil pessoal. Foram aprovados:

1. Abas, navegação por atalhos e configurações.
2. Seleção das cinco redes sociais, cadastro, busca e exclusão de links.
3. Exportação TXT, backup JSON, cópia e importação.
4. Galeria IndexedDB, filtros de formato, navegação e seleção de referência.
5. Conectar, importar e desconectar Google Docs.
6. Conectar, atualizar e baixar vídeo do Google Drive.
7. Confirmação e chamada de download de Pins.
8. Salvamento/carregamento de estilos, prévia bruta e envio ao motor selecionado.
9. Prévia final, salvamento do MP4, cancelamento e confirmação de remoção visual.
10. Layout de 1440 pixels e de 390 pixels sem rolagem horizontal nas três abas.
11. Persistência de estilos, links e referências ao reabrir a página.

Nenhuma exceção JavaScript foi detectada nesses cenários. Google Docs, Drive, Pinterest e a seleção de pasta de destino foram simulados nas fronteiras externas; o código da interface e o navegador foram reais. Não foi feita autenticação em contas pessoais nem download real de Pins. O processo de edição foi testado separadamente pela API real, sem simular motores.

Evidências: `browser-results.json`, `site_desktop.png` e `site_celular.png`.

## Testes reais de renderização

Foi gerada uma fala sintética em português com uma voz local do Windows e criado um MP4 de 8,706939 segundos com padrão visual de teste. Não foram usados vídeos pessoais. A transcrição real do modelo tiny identificou 17 palavras; a grafia do nome da marca apresentou variação, mostrando que a revisão humana de legendas continua necessária. O V14 utilizou seu modelo small configurado; os modelos existentes foram usados em modo offline.

| Motor | Duração do MP4 | Tempo nesta máquina | Resolução | Áudio / pixels | Resultado |
| --- | --- | --- | --- | --- | --- |
| Básico | 7.1 s | 29.3 s | 1080×1920 | AAC / yuv420p | Aprovado |
| Cinematográfico V14 | 7.200021 s | 96.5 s | 1080×1920 | AAC / yuv420p | Aprovado |
| Remotion 4.0.548 | 8.747 s | 272.6 s | 1080×1920 | AAC / yuv420p | Aprovado |

O teste do Remotion foi repetido após a atualização para 4.0.548. Os tempos são observações deste teste, não estimativas de desempenho para outros vídeos. Básico e V14 cortam silêncios; Remotion conserva a duração do vídeo preparado, por isso os tempos finais diferem.

Foram verificados container, H.264, áudio AAC, resolução, duração, formato de pixels e decodificação integral via FFmpeg. O segundo envio concorrente foi recusado com HTTP 409 em cada motor. O hash da entrada permaneceu inalterado.

As rotas CLI adicionais também geraram MP4 decodificáveis: cortes (7,1 segundos) e legendas (8,706939 segundos, mantendo a resolução da entrada). Quadros dos três motores foram extraídos e inspecionados visualmente.

Arquivos locais de revisão:

- `.artifacts/validacao_n1/resultado_basic.mp4`
- `.artifacts/validacao_n1/resultado_custom.mp4`
- `.artifacts/validacao_n1/resultado_remotion.mp4`
- `.artifacts/validacao_n1/resultado_cortes_cli.mp4`
- `.artifacts/validacao_n1/resultado_legendas_cli.mp4`

`render-results.json`, `validation-summary.json` e os logs individuais registram os resultados. Os comandos reproduzíveis estão no README.

## Limites e funcionalidades preservadas

A referência escolhida na galeria é consultiva: os três motores web não fazem cópia automática do estilo de um vídeo de referência. O V14 continua rejeitando trilha, SFX, B-roll e tela dividida quando solicitados. Carrosséis/Stories na galeria continuam identificados como áreas em desenvolvimento. Os protótipos locais da Central, REMAKER e HyperFrames foram preservados; sua sintaxe foi inspecionada, mas não foram certificados por uma bateria de renders de todos os módulos históricos. Geração em nuvem permanece sem provedor configurado.

A validação foi funcional e de segurança das dependências npm do projeto. Não houve auditoria global de todo o software instalado no Windows, nem publicação, nem uso de credenciais pessoais.

## Revisão e publicação

Interface atual para revisão local: `http://127.0.0.1:8877/`. A ponte antiga na porta 8765 não foi encerrada. O servidor de validação usa `.artifacts/validacao_n1/dados` para isolar seus resultados.

As alterações anteriores que já estavam preparadas no Git foram preservadas. Backups, dependências instaladas, vídeos e logs estão ignorados pelo Git. O código, o lockfile, os testes e esta documentação estão prontos para revisão. A aprovação explícita do responsável foi recebida nesta conversa após a revisão. Esta versão está liberada para publicação no repositório existente.
