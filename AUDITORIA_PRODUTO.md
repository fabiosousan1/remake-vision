# Auditoria do VISION — 17/12/2026

## P0 observado antes de alterar o visual

- Sessão nova na interface local recupera automaticamente o lote anterior, sem arquivos selecionados. Corrigir com recuperação explícita, preservando o arquivo.
- Executar habilitado sem vídeo. Já existe validação ao clicar e no servidor; falta estado desabilitado na interface.
- Erros do motor e pastas internas podem chegar à interface. Manter relatórios locais e entregar mensagens e identificadores públicos.
- Página publicada não conecta ao motor local no navegador auditado. Interface local conecta. CORS respondeu corretamente no teste HTTP; não foi provada a causa do bloqueio no navegador. Orientar acesso local e não prometer execução no celular.
- Contagem informada no pedido (46, com 9 falhas) não reproduzida: catálogo atual contém 42 referências únicas. Todas responderam com MP4 e passaram pela decodificação completa de vídeo/áudio com FFmpeg (-xerror). Zero falhas nos 42 arquivos.
- Galeria instancia todos os vídeos sem poster nem fallback. Adiar carregamento e apresentar falha recuperável.

## Evidências e limites

Capturas novas da sessão existente, acesso novo e página publicada; estados do navegador; hashes da interface servida; consultas GET à Ponte; 42 respostas HTTP e 42 decodificações completas. Evidências locais em `.artifacts/auditoria-20261217` no checkout original; não publicar mídias privadas.

A interface da porta 8765 corresponde à pasta oficial. A cópia simplificada preparada anteriormente em outra instalação não está sendo servida nessa porta. A branch de correção parte da última publicação, preservando o checkout original e suas alterações.

Renderizar com sucesso não demonstra fidelidade a uma referência. O modo genérico mede cor/ritmo e não reconstrói automaticamente todas as camadas. Testes de qualidade precisam inspecionar imagens, palavras, movimentos e áudio do resultado.

## Critérios de aceite

Sessão vazia não baixa resultado antigo; recuperação explícita preservada; ações bloqueadas sem arquivos; erro técnico sem caminhos; upload, render e exportação funcionais; prévia com som acionado pelo usuário; vertical 1080×1920; transcrição corrigível; fonte licenciada; sons guiados pela mesma timeline dos efeitos.

## Decisões do responsável

Preço, canal de contratação e provas nomeadas aguardam dados reais. Não inserir preço, promessa de prazo, depoimento ou métrica fictícios. A arquitetura atual processa no Windows local; execução autônoma pelo celular requer um motor remoto e decisão de hospedagem/custo.
