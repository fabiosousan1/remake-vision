# Captação e comandos de análise N1

A atualização integra as ferramentas já instaladas ao projeto existente. Não houve troca de projeto nem reinstalação de dependências. Os links são organizados por plataforma, formato e objetivo; não é possível analisar todos os vídeos existentes nas redes sociais. Cada lote usa até 30 publicações individuais selecionadas.

## Usar no site

Abra **Captação de referências**. Cole um link ou use o cadastro em lote, com um link por linha. O sistema reconhece Instagram, TikTok, Pinterest e YouTube, remove parâmetros de rastreamento e fornece um código estável, como `YT-avocYV7rYlg`, `IG-CODIGO`, `IG-STORY-123`, `TT-123` ou `PIN-123`. Links de perfil, canal, playlist, domínios falsos e URLs internas não entram na captação automática. Facebook permanece disponível para consulta manual.

Selecione o objetivo: alcance/viral, engajamento, autoridade ou vendas. Selecione o formato: Reels, Stories, Carrosséis ou Vídeo. **Auto** mantém posts `/p/` sem uma suposição sobre carrossel: a quantidade de mídias é confirmada quando a publicação é acessada. Links curtos de TikTok/Pinterest são resolvidos apenas dentro da plataforma. Depois da resolução, o código e a URL da biblioteca são atualizados e duplicatas são unificadas.

O botão **Gerar comando deste link** cria o protocolo de análise para a referência. **Gerar comando de todos os links** reúne os códigos, fontes e objetivos no mesmo comando. É possível copiar e salvar em TXT. O arquivo base está em `COMANDO_REFERENCIAS_N1.txt`.

## Comando de análise no editor de MP4

O editor possui um plano separado da pesquisa de links. Um pedido como `Analise todos os vídeos de referência fornecidos e identifique os padrões de cortes, zoom e legendas` é reconhecido quando há MP4s de referência selecionados. Antes de enviar os arquivos, a interface mostra os ajustes disponíveis, preserva o pedido original em um campo somente leitura e envia a receita explícita ao motor. Esse reconhecimento segue regras locais, sem interpretação integral por IA.

A análise mede paleta, contraste, ritmo visual e composição. O modo com referência mantém a duração e a fala; não copia automaticamente todos os cortes, fontes, efeitos ou objetos 3D. Recursos não integrados continuam sendo recusados com uma explicação. Negativas reconhecidas, como `sem zoom`, são respeitadas no plano.

Protocolos longos de pesquisa, URLs e comandos de descoberta pertencem à aba Captação. O botão **Usar este texto na análise de links** encaminha o texto para essa área, sem iniciar downloads ou entrar em contas. A API `/edit-plan` permite verificar o plano sem enviar mídia. O tratamento também ocorre na fila de edição, para que clientes anteriores recebam o mesmo comportamento com o pedido reconhecido.

Os filtros **Stories** e **Carrosséis** da galeria exibem os links cadastrados nesses formatos, divididos por objetivo. Stories em MP4 captados e analisados também preservam o formato no catálogo local. Não há geração ou publicação automática de Stories/carrosséis.

## Buscar os três temas

Os atalhos cobrem os temas pedidos: marketing digital e IA; edição de vídeos e criação de conteúdo; vendas de cursos e mentorias. O campo de público é opcional e não presume um público específico.

- **Preparar buscas nas quatro plataformas** cria URLs de pesquisa com o tema, formato e objetivo codificados corretamente. A abertura é feita pelo usuário, sem entrar em contas automaticamente.
- **Buscar candidatos no YouTube** usa busca pública pelo extrator instalado. Com os três temas selecionados, pesquisa cada tema e unifica os candidatos repetidos.
- **Ver seleção pesquisada dos três temas** exibe dez candidatos do YouTube encontrados nesta entrega, com métricas da consulta de 07/12/2026. São candidatos por tema, não uma lista de viralidade comprovada. Vídeos maiores que cinco minutos são indicados; use um trecho ou o comando de consulta para esses casos.
- Em Instagram, TikTok e Pinterest, a descoberta ampla fica por busca na plataforma/comando de pesquisa. Os links individuais escolhidos podem ser captados e analisados quando públicos e acessíveis. Não foi implementada uma varredura automática universal dessas redes.

## O que a análise executa

O botão **Captar e analisar** inicia uma fila independente da renderização do editor. Usa `yt-dlp` para vídeos e `gallery-dl` para Pins, posts, Stories e galerias, conforme o tipo de link. A mídia fica em `Downloads/ESTILO_N1_Referencias/AnalisesSociais`, com um relatório por referência e estado recuperável após reabrir a página. O servidor não aceita caminhos arbitrários enviados pelo navegador.

Nos vídeos acessíveis, mede duração, cores, variação visual e cortes candidatos; transcreve a fala com detecção de idioma, extrai a abertura falada e o fechamento e marca candidatos de CTA **na fala**. Nas imagens, registra sequência, dimensões e cores. A leitura semântica do texto sobreposto e dos slides não é realizada automaticamente e fica indicada no relatório. A transcrição automática pode conter erros e deve ser revisada.

Metadados públicos como visualizações, curtidas e comentários são usados apenas quando retornados pela fonte. Ausência é `null`, não zero. A taxa parcial `(curtidas + comentários) / visualizações` só é calculada quando todos os campos existem e as visualizações são positivas. Não equivale à retenção, taxa completa de engajamento ou conversão.

As sugestões editoriais são separadas das observações. Não há classificação automática confiável de “viral”, nem acesso a métricas privadas. O comando orienta ferramentas de leitura a verificar gancho, promessa, estrutura, prova, CTA, sequência de Stories e progressão slide a slide de carrosséis, com fonte e limites explícitos.

Limites: 30 links por lote, 30 mídias por publicação, 250 MB por arquivo e cinco minutos por vídeo na análise automática. Uma falha em um link não impede analisar os seguintes. Contas privadas, Stories expirados, login e bloqueios da plataforma são informados por item. Não são importados cookies de navegadores nem senhas. O usuário pode abrir a fonte ou fornecer arquivos autorizados para análise local.

## Terminal

```powershell
# Identificar, codificar e normalizar um link, sem baixar
python ponte-windows/referencias_sociais_n1.py "https://www.youtube.com/watch?v=avocYV7rYlg"

# Buscar candidatos públicos por tema
python ponte-windows/motor_hibrido_n1.py referencias --search "edição de vídeos e criação de conteúdo"

# Captar e analisar pelo roteador existente
python ponte-windows/motor_hibrido_n1.py referencias --reference "https://www.pinterest.com/pin/1007961960381619763/" --goal "Vendas" --reference-format Reels

# Arquivos locais autorizados, para conteúdo indisponível na rede
python ponte-windows/referencias_sociais_n1.py --local "story.mp4" --format Stories --goal "Engajamento"
python ponte-windows/referencias_sociais_n1.py --local "slide1.png" --local "slide2.png" --format Carrosséis --goal "Vendas"
```

O comando `motor_hibrido_n1.py referencias` sem links mantém a análise local, agora incluindo o catálogo de todas as pastas de referência e as mídias sociais captadas, com duplicatas unificadas.

## Verificação desta entrega

Foram exercitados os extratores instalados para as rotas das quatro plataformas. Houve captação/análise real de um Pin com vídeo de 42 s (fala em inglês) e de um vídeo do YouTube de 51 s (fala em português), além de buscas reais dos três temas. Stories/carrosséis tiveram validação de URLs, imagens locais sequenciais, interface e falhas de acesso; não houve login em Instagram ou TikTok nem validação de conteúdo privado nessas redes.

Google Docs passou a importar links das plataformas, preservando o OAuth existente. Dados salvos anteriormente são mantidos e uma cópia anterior da lista é preservada no navegador antes da primeira gravação no novo formato. A seleção de links pesquisados é pública; mídias, transcrições e relatórios locais não são enviados ao GitHub.

Fontes das ferramentas: [yt-dlp](https://github.com/yt-dlp/yt-dlp#readme), [sites suportados](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md), [gallery-dl](https://github.com/mikf/gallery-dl) e [configuração](https://github.com/mikf/gallery-dl/blob/master/docs/configuration.rst). O suporte de sites depende de mudanças nas plataformas; não é garantia de acesso a todo conteúdo.
