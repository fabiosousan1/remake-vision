# HANDOFF N1 — registro de colaboração

## Remoção de Reels repetidos — 2026-12-07 — Codex / ChatGPT

- Solicitação: retirar vídeos repetidos da galeria já publicada. Continuação da atualização do site autorizada nesta conversa.
- Encontrada a mesma montagem em duas versões (Pinterest e TESTE_V14 com legendas em português); mantida a versão em português na galeria. Agrupamento editorial explícito em `duplicateOf`, sem reconhecimento automático que possa ocultar vídeos distintos por semelhança.
- Galeria agora combina o catálogo local e IndexedDB por SHA-256, oculta cópias renomeadas/entre categorias, identifica importações antigas e impede novas importações duplicadas. Escolhas de categoria existentes são preservadas entre os registros agrupados. Não apaga arquivos nas pastas nem os registros antigos do navegador.
- Catálogo ativo: 21 referências (4 alcance, 8 autoridade, 6 engajamento, 3 vendas). Os arquivos de todas as versões continuam disponíveis no computador; URLs antigas por hash continuam funcionando.
- Testes: 30 Python, 18 Node; navegador real com cópias renomeadas em categorias diferentes, cópias de arquivos locais dentro do IndexedDB, migração de hashes e bloqueio de reimportação. Os quatro registros antigos usados no teste permaneceram intactos, com somente um cartão para cada conteúdo. Evidências: `.artifacts/reels-dedup/`.
- Backup: `.backups/dedup_reels_20261207_222608/`. Atualização de scripts para `20261207-reels3`. Confirmar a publicação no GitHub Pages nas evidências finais.

## Reels por categoria e publicação autorizada — 2026-12-07 — Codex / ChatGPT

- Solicitações atuais: “atualizar o reels de cada um” e “e atualiza o site”. Esta última autoriza publicar as melhorias locais já demonstradas; substitui o aguardo de aprovação registrado nas etapas anteriores.
- Organizados os 22 vídeos únicos após inspeção de quatro quadros por vídeo. Classificação editorial sugerida: 4 de alcance, 8 de autoridade, 6 de engajamento e 4 de vendas. Títulos descritivos substituem nomes opacos. Pastas com categoria explícita preservadas. Metadados por hash em `catalogo_reels_n1.json`; vídeos originais continuam somente no computador.
- Cada cartão ganhou seletor de categoria persistido neste navegador. A classificação pode ser ajustada sem alterar ou mover o arquivo original. Os scripts publicados usam versão na URL para renovar o cache.
- Backup anterior às alterações: `.backups/publicacao_reels_20261207_220047/`. Inspeção privada e manifestos em `.artifacts/reels/classificacao/`. Nada desses vídeos ou quadros integra a publicação.
- Entrega inclui as melhorias de referência/lotes, modelo profissional e galeria local anteriormente testadas, no mesmo repositório existente. Registrar a confirmação da publicação e do GitHub Pages nas evidências da entrega.

## Referências locais na seção Reels — 2026-12-07 — Codex / ChatGPT

- Solicitação: colocar os vídeos de referência existentes na seção de Reels do editor.
- Implementado: catálogo somente leitura das duas pastas de referências em Downloads; 25 MP4 encontrados, 22 conteúdos únicos após SHA-256. Categorias das subpastas preservadas; os demais ficam em Outras referências de Reels. Cartões com reprodução, avanço/retrocesso, nome e botão Adicionar referência. Atualização manual da lista. Importações existentes em IndexedDB preservadas.
- Arquivos: `biblioteca_reels_n1.py`, rotas `/reference-library` e `/reference-library/<hash>.mp4`, `referencias-n1.js`, galeria/CSS em `index.html`, testes HTTP e `browser_reels.cjs`, README.
- Testes: 29 Python e 18 Node aprovados; 13 grupos Chrome existentes aprovados. Navegador real na porta 8765: 22 cartões locais, reprodução de MP4, seleção com arquivo completo e modo correto, atualização, reabertura e ausência de rolagem horizontal em 390 px. Streaming com Range, unificação de duplicatas e rejeição de origem/caminho inválidos testados. Fechamento normal de conexões de vídeo tratado sem traceback.
- Backups: `.backups/reels_20261207_210217/`. Evidências: `.artifacts/reels/`. Arquivos originais lidos, sem mover, modificar ou incorporar mídia privada no Git.
- Disponível localmente em `http://127.0.0.1:8765/#reels-references`. Ainda sem publicação no GitHub; permanece necessária aprovação explícita.

## Modelo profissional validado em 2026-12-07 — Codex / ChatGPT

- Implementado no projeto existente: composição `N1Professional`, modelo JSON editável, fonte Montserrat local licenciada, duas janelas sincronizadas, grade/brilho, legendas, cartão vetorial, palavras em destaque e moldura de celular. A geometria é um modelo inspirado em TESTE_V14; não há reconstrução automática de qualquer referência ou objetos 3D.
- Integração: modo **Profissional em camadas** no editor, API de lotes e roteador CLI `--engine professional`. Preservados os modos existentes e a seleção de referências. O instalador verifica todas as dependências declaradas antes de reutilizar a instalação.
- Testes: 28 Python e 18 Node aprovados; 13 grupos Chrome, incluindo envio profissional. Quatro quadros inspecionados. Prévia real de 12 s/540×960 reproduzida no Chrome; render real de 3 s/1080×1920 pela API com Whisper, download e decodificação aprovados. Volume médio da prévia e do trecho original: −10,4 dB em ambos. Hashes dos arquivos de origem preservados. npm audit: zero vulnerabilidades reportadas após instalar os módulos de fonte, mídia e Studio.
- Evidências privadas: `.artifacts/modelo-profissional/`. Prévia: `preview.mp4`; exportação HTTP: `api/resultado_referencia_1.mp4`. A prévia curta condensa o ciclo de efeitos; o editor exporta a duração completa. Não foi exportado o vídeo integral de 66 s neste modelo.
- Backup anterior: `.backups/modelo_20261206_171146/fontes.zip`; estado principal anterior ao reinício salvo na mesma pasta. A segunda instalação e o resultado anterior foram preservados.
- Detalhes: `MODELO_PROFISSIONAL_N1.md`. Alterações locais, sem commit/push/publicação. A aprovação anterior do commit e5187bc não se estende a estas mudanças.

## Referências e lotes integrados em 2026-12-06 — Codex / ChatGPT

- Objetivo autorizado: resolver a limitação do vídeo de referência ser somente consultivo e permitir sua aplicação ao conjunto de brutos.
- Implementado: modo Editar com referência, seleção múltipla (30 brutos/10 referências), uploads validados por identificador, fila com isolamento de falhas, resultado/download por item, análise visual agregada e transcrição automática no REMAKER existente.
- Referência selecionada ativa o modo correspondente. Cores, contraste, saturação, cadência de zoom e composição são aplicados; limites heurísticos explicitados. Clipe completo e áudio/fala preservados neste modo.
- Testes: 24 Python, 16 Node, 12 grupos Chrome; lote real de dois vídeos com a referência do usuário, dois downloads/prévias reais, comparação de pixels com duas referências, hashes dos originais e decodificação integral. Todos aprovados.
- Ponte principal atualizada localmente na porta 8765. Resultado real disponível na interface local http://127.0.0.1:8765/.
- Backups: `.backups/referencias_20261206_163801/`. Evidências: `.artifacts/referencias/`. Detalhes em `REFERENCIAS_N1.md`.
- Publicação: esta nova funcionalidade ainda não foi enviada ao GitHub. Aguardar aprovação explícita do responsável antes de publicar. Não confundir com a aprovação da auditoria anterior.


## Auditoria concluída em 2026-12-06 — Codex / ChatGPT

- Base ativa: `Downloads/remake-vision-oficial`. Segunda pasta preservada; 71 arquivos-fonte conferidos por SHA-256 contra o backup.
- Backups: `.backups/20261206_020206/`, com ZIPs das duas pastas, manifestos e diffs preparados/não preparados do Git.
- Motores web básico, V14 e Remotion passam pelo roteador comum; cortes e legendas CLI implementados. Transcrição compartilhada por FFmpeg/Whisper. Inicialização usa o Python funcional existente sem downgrade/reinstalação automática.
- Interface: galeria publicada restaurada, prévias, estilos, reconexão, salvamento, remoção com confirmação e recuperação persistida. Interface local servida pela ponte com origem restrita. Bind exclusivo no Windows; a ponte antiga da porta 8765 foi preservada.
- Dependências: instalação antiga 4.0.300 mantida na segunda pasta; pasta oficial independente em Remotion 4.0.548 e ws 8.23.1. npm audit: 16 ocorrências antes, zero depois. Python e modelos existentes preservados.
- Testes: 15 Python, 12 Node, 11 grupos em Chrome real, três renderizações HTTP com fala e motores reais, duas renderizações CLI. Todos aprovados. Remotion repetido após atualização. 49 módulos Python com sintaxe válida. Entrada preservada por hash.
- Evidências: `.artifacts/validacao_n1/`; detalhes e limites em `AUDITORIA_N1.md`. Serviços externos Google/Drive/Pinterest simulados na bateria de botões; nenhuma conta pessoal acessada.
- Revisão local: http://127.0.0.1:8877/; dados isolados em `.artifacts/validacao_n1/dados`.
- Publicação: aprovação recebida do usuário nesta conversa em 06/12/2026 após a revisão; versão liberada para publicação no repositório existente.
- Próxima etapa: revisar o relatório e os MP4; somente depois da aprovação preparar a publicação no repositório existente.


## Entrega em 2026-12-06 — Codex / ChatGPT

- Objetivo: continuar o editor Remake Vision a partir das alterações locais existentes, preservando o visual laranja e a integração do modo personalizado.
- Implementado: prévias do vídeo bruto e editado; recuperação automática do resultado e reconexão; bloqueio de reenvio durante edição e após resposta perdida; confirmação de remoção apenas da visualização; restauração dos estilos salvos; seleção explícita dos motores.
- Validação de instruções centralizada: comandos desconhecidos, recursos ainda indisponíveis e texto acima de 2000 caracteres são recusados antes do upload e do processamento. A API informa dependências ausentes. O iniciador inclui OpenCV e fontTools.
- Arquivos: `index.html`, novo `editor-n1.js`, `ponte-windows/ponte_n1.py`, `ponte-windows/instrucoes_n1.py`, `ponte-windows/editor_n1_v14.py`, `ponte-windows/INICIAR_PONTE_N1.bat`, `tests/`, `.gitignore` e `README.md`.
- Validação: testes Node do controle da interface; testes Python com servidor HTTP temporário; renderização real de mídia sintética pelo motor premium, com transcrição simulada, em 1080x1920/yuv420p, áudio, duração e decodificação verificados. Comandos reproduzíveis no README.
- Limites: sem publicação nesta etapa; não foi validada a transcrição de um vídeo real nem a aparência em navegador real. O teste sintético não mede qualidade criativa. As alterações previamente preparadas no Git foram preservadas.
- Encontrado fora da rota ativa: `ponte-windows/editor_n1_v8.py` tem erro preexistente de indentação na linha 215. Não é importado pelos motores desta entrega e não foi alterado.
- Próximo passo: testar o fluxo com um MP4 de fala autorizado na interface publicada e avaliar legendas e enquadramento antes de ampliar recursos.

## Estado em 2026-12-01
- ChatGPT criou CLAUDE.md no repositório ESTILO-CLOUD-N1.
- O responsável relatou que Claude leu e reproduziu corretamente os valores do Evangelho, a orientação dos 10% e a prioridade WhatsApp antes do CRM.
- A leitura pelo Claude foi relatada pelo usuário; não há comunicação automática entre modelos nem integração de API confirmada.
- Prioridade: IA Vendas N1, com atendimento, qualificação, agendamento, follow-up autorizado, transferência humana e registro de oportunidades.
- Repositório existente para avaliar: fabiosousan1/assistente-de-venda-no-whatsapp-n1. Não presumir que esteja funcional.

## Próxima tarefa — Claude
1. Inspecionar o repositório assistente-de-venda-no-whatsapp-n1, sem modificar arquivos inicialmente.
2. Documentar arquitetura existente, componentes funcionais, lacunas e riscos.
3. Propor o menor teste verificável de atendimento WhatsApp, preferindo integração oficial.
4. Registrar neste arquivo ou em um relatório novo suas descobertas e testes, com data e links.
5. Não incluir chaves, tokens, mensagens privadas nem dados pessoais.

## Próxima tarefa — ChatGPT
- Revisar diagnóstico do Claude e comparar com o código disponível.
- Propor plano de implementação e testes.
- Atualizar este registro após cada etapa concluída.

## Regras de passagem
- Cada agente informa: autor, data, objetivo, arquivos alterados, testes executados, resultado, bloqueios e próximo passo.
- Não editar o mesmo arquivo simultaneamente. Preferir branch e pull request para alterações no código.
- Nunca afirmar execução sem prova.
