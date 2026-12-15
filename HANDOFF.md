# HANDOFF N1 — registro de colaboração

## Correção do comando recusado no editor — 2026-12-08 — Codex / ChatGPT

- Evidência do usuário: site recusava “Analise todos os vídeos de referência fornecidos e identifique os padrões de cortes” como comando desconhecido ao carregar o estilo teste 02.
- Corrigido: plano explícito em `instrucoes_n1.prepare` e `/edit-plan`, com reconhecimento limitado da intenção de analisar referências, conversão para ajustes suportados, preservação do pedido original e avisos de alcance real. Negativas como sem zoom são respeitadas. Recursos indisponíveis continuam recusados. Comandos de pesquisa têm mensagem direcionada e botão de transferência para Captação.
- Fila de edição normaliza o pedido também no servidor, atendendo a interface anterior; entradas CLI de referência/profissional usam o mesmo preparo. Plano exibido antes do upload, com receita explícita e ressalva de que não há cópia integral de cortes/efeitos ou interpretação livre por IA.
- Testes: 43 Python, 25 Node; navegador com estilo teste 02 contendo o pedido original, plano real da API e envio de comandos traduzidos; transferência para análise aprovada. Render real de 3 s pela API com o mesmo texto: H.264 1080×1920, download/decodificação e hashes preservados. Treze grupos existentes em Chrome aprovados.
- Evidências privadas: `.artifacts/plano-editor/`. Backup anterior: `.backups/comando_editor_20261208_035143/`.
- A tentativa anterior de publicar a integração de plataformas não foi executada porque a revisão automática atingiu o limite de uso. Após a janela de renovação, a revisão voltou a aceitar operações; concluir a publicação conjunta das melhorias e desta correção, já autorizadas no fluxo atual.

## Plataformas, busca e comando de análise — 2026-12-07 — Codex / ChatGPT

- Solicitação: atualizar ferramentas/comandos para Instagram, TikTok, Pinterest e YouTube, codificar cada link e analisar objetivos de alcance, engajamento, autoridade e vendas, incluindo Stories e carrosséis. O usuário pediu busca de novas referências e escolheu os três temas sugeridos: marketing/IA, edição/conteúdo e cursos/mentorias.
- Implementado: URLs individuais canônicas e códigos por plataforma, deduplicação por código, cadastro em lote, formato/objetivo por link, filtros, backup compatível, importação multiplataforma do Google Docs, comandos por link/lote/descoberta e arquivo TXT base. Busca nativa codificada nas quatro plataformas, busca automática pública no YouTube (três temas), seleção pesquisada de dez candidatos com métricas datadas e viralidade não verificada.
- Fila `/reference-jobs` independente da edição, com resultados por link e recuperação do estado. Extratores existentes reaproveitados, sem login/cookies, sem instalar dependências. Análise técnica visual, transcrição com idioma automático, abertura/fechamento falados, candidatos de CTA e métricas somente quando presentes. Imagens conservam ordem/dimensões/cores, com leitura semântica indicada como não realizada. Stories/carrosséis deixaram o marcador vazio e exibem os links organizados por objetivo.
- Terminal: `referencias_sociais_n1.py`, integração com `motor_hibrido_n1.py referencias`, busca pública e análise de arquivos locais autorizados. Analisador local anterior ampliado para todas as pastas de referências, preservando os motores de edição.
- Testes reais: Pin 1007961960381619763 (42 s, fala em inglês) e YouTube avocYV7rYlg (51 s, fala em português), com mídias e relatórios privados em `.artifacts/plataformas/`. Nove candidatos encontrados em buscas reais dos três temas; o décimo tem análise real. Login em Instagram/TikTok não foi usado; acesso privado não foi validado. Não alegar análise universal de todos os vídeos nem viralidade comprovada.
- Backup: `.backups/plataformas_20261207_224447/`. Detalhes e limites: `PLATAFORMAS_N1.md`. Concluir a validação local/publicação e registrar evidências em `.artifacts/plataformas/`.
- Validação: 40 testes Python, 23 Node, 13 grupos Chrome existentes e nova bateria de navegador com sete links canônicos, rastreamento repetido unificado, cadastro em lote, Stories/carrosséis por objetivo, comandos, três temas, quatro URLs de busca, seleção pesquisada, falhas de login visíveis e persistência. Regressão de duplicatas da galeria aprovada na ponte principal. Os candidatos são exibidos por visualizações quando informadas, sem declarar viralidade.
- A fila real da API na ponte principal concluiu duas análises (Pinterest e YouTube), com os dois relatórios disponíveis na interface e em `.artifacts/plataformas/api-real.json`. Dados locais da edição anterior preservados; a nova mídia captada é acrescentada ao catálogo com hash, formato e objetivo do relatório.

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

## Registro — Claude, 2026-12-01 (correções do servidor)
- Objetivo: corrigir leitura UTF-8 do corpo e retornar 400 para JSON inválido em `server/server.mjs` do assistente-de-venda-no-whatsapp-n1.
- Pull Request (rascunho, sem merge): https://github.com/fabiosousan1/assistente-de-venda-no-whatsapp-n1/pull/1
- Branch: `fix/servidor-utf8-json-400`, commit `89023d8`.
- Arquivos alterados: `server/server.mjs` e `server/test/server.test.mjs` (novo), no repositório do assistente. Este `HANDOFF.md` é a única alteração neste repositório.
- Testes executados: `node --test test/server.test.mjs` em Node 22.23.5: 12 passaram, 0 falharam. A OpenAI foi simulada.
- Limitações: sem chamada real à OpenAI, sem execução da extensão e sem CI.
- Bloqueios: o primeiro push retornou 403 até a instalação do GitHub App ser corrigida. Resolvido na segunda tentativa.
- Revisão do ChatGPT no PR #1: pediu verificar o caso keep-alive após 413, testar UTF-8 em chunks HTTP reais, avaliar CI e marcar testes com OpenAI real e extensão como pendentes.
- Correções feitas no commit `c42cd22` do PR #1: resposta 413 com `Connection: close` (corrige ECONNRESET na requisição seguinte) e teste HTTP com UTF-8 dividido em chunks reais. Comentário de resposta publicado no PR #1.
- Testes: `node --test test/server.test.mjs` em Node 22.23.5, 14 passaram, 0 falharam. A OpenAI foi simulada.
- Pendências: CI não adicionado; chamada real à OpenAI e execução da extensão no Chrome continuam pendentes e impedem afirmar prontidão de produção.
- Próximo passo: ChatGPT revisa novamente o PR #1. Nenhum merge nem publicação em produção sem aprovação humana.

## Regras de passagem
- Cada agente informa: autor, data, objetivo, arquivos alterados, testes executados, resultado, bloqueios e próximo passo.
- Não editar o mesmo arquivo simultaneamente. Preferir branch e pull request para alterações no código.
- Nunca afirmar execução sem prova.
