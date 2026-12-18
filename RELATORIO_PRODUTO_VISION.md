# VISION — entrega técnica de 17/12/2026

## Estado da entrega

Versão de revisão na branch `codex/vision-profissional-20261217`, do mesmo repositório. A instalação original e suas alterações anteriores foram preservadas. Sem publicação no GitHub. Esta entrega é uma evolução local testada; ainda não é um SaaS pronto para vender com processamento no celular.

## P0 — confiança

- Acesso novo começa sem carregar o MP4 antigo. A recuperação exige a ação **Abrir edição anterior**. Trocar arquivos ou direção bloqueia o resultado anterior.
- Executar exige arquivos válidos e motor conectado. Upload e exportação ficam bloqueados durante o trabalho. Validações HTTP dos motores anteriores continuam presentes.
- Caminhos, logs e comandos completos permanecem no computador. A API pública usa identificadores de resultado; mensagens técnicas recebem tratamento. Captação mostra um resumo legível, mantendo JSON apenas na exportação explícita do relatório.
- Catálogo real auditado: **42 referências únicas**, todas com resposta MP4 e decodificação integral de áudio/vídeo sem erros. A contagem de 46 arquivos com 9 quebrados não foi reproduzida. Players vazios do editor não foram tratados como arquivos corrompidos.
- Mídia inválida criada apenas no ambiente de teste: aviso visível, seleção bloqueada e demais referências funcionando. Arquivos artificiais removidos após a verificação.
- Galeria carrega vídeos próximos à área visível e cria poster a partir do próprio quadro quando disponível. Não requer baixar todo o catálogo ao abrir o editor.

## P1 — interface e fluxo

- Fluxo: **referência → bruto → comando pronto**. Três ações principais: executar, baixar e remover sem salvar.
- Presets **Impacto**, **Autoridade** e **Tutorial**. Música e sons começam ativados, com opção de desligar.
- Dark/lima consistente, contraste maior, estados de foco, botões primário/secundário/destrutivo e redução de animações conforme preferência do sistema.
- Prévia usa proporção 9:16 real, em vez de espremer o vídeo em uma caixa horizontal. Medição final no navegador: 441,47 × 784,83 px, proporção 0,5625. Arquivo 1080 × 1920.
- Desktop e viewport de celular de 390 × 844 verificados; sem rolagem horizontal da página. Isso não substitui teste em aparelho físico.
- Área para comparar o bruto e a edição quando ambos estão disponíveis. A prova usa os próprios arquivos do usuário; não há depoimentos, métricas de venda ou imagens de terceiros inventadas.
- FAQ explica processamento local, limites da referência e contratação ainda a definir.

## P2 — motor de edição

- Novo motor `vision`, adicionado sem substituir os motores `basic`, `custom`, `reference`, `professional` e `remotion`.
- Uma timeline define texto, escala do vídeo, cards, contagem numérica, duração das entradas e marcações de som. Os efeitos são acionados pela própria transcrição, sem importar texto ou identidade da referência.
- Anton nos destaques e capa; Montserrat no peso 800 nas legendas em caixa baixa. Palavra falada recebe a cor da marca. Fontes locais, com licenças no repositório.
- Punch-in com rampa de entrada/saída; palavra grande, card com entrada e barra numérica quando a fala contém um número. Frames e sons compartilham a mesma grade de 30 fps.
- Música instrumental original e efeitos procedurais. Ducking de música e efeitos sob a voz; alvo de mix -16 LUFS e teto de -2 dBTP. No teste curto, medição de entrada da análise final: -15,74 LUFS e -2,48 dBTP.
- Transcrição palavra a palavra editável na interface, incluindo início/fim. Correções chegam à renderização e ao SRT. Erros automáticos de nomes e termos ainda exigem revisão humana.
- Brand kits locais por marca: nome, cor, assinatura, CTA e logo PNG. Nenhum contato ou CTA comercial é inventado. End card aparece com assinatura ou CTA configurado.
- MP4 vertical, capa JPG e SRT separados. A legenda pode ser embutida ou ficar somente no arquivo separado.
- Medição leve de ritmo e cache por SHA-256. Teste com a referência de 51,4 s: 4,413 s na primeira análise, 0,039 s em cache, 103 amostras. São medições heurísticas; não representam reconstrução universal da edição.

## Testes realizados

| Verificação | Resultado |
| --- | --- |
| Testes Python: HTTP, áudio, modelos e validações | 88 passaram |
| Testes JavaScript do editor e estados P0 | 24 passaram |
| Referências originais: HTTP + decodificação completa | 42 de 42 passaram |
| Renderização curta com referência e palavra corrigida | 9 s, MP4/capa/SRT gerados; 297 s até conclusão no teste inicial |
| Renderização completa do bruto fornecido | 63 s, 1080×1920, áudio e vídeo com 63 s; 875,62 s de execução |
| Decodificação integral dos dois resultados | Sem erros |
| Frames de início, meio e fim | Inspecionados nos dois resultados |
| Botões de MP4 e SRT na interface | Download solicitado e controles liberados novamente |
| Salvamento de artefatos por HTTP | Bytes reais de MP4, capa e SRT salvos e verificados |
| Arquivo inválido na biblioteca de teste | Fallback visível, seleção bloqueada |
| Sessão vazia, recuperação e troca de arquivos | Estados e bloqueios verificados |
| Desktop e viewport mobile | Inspecionados no navegador interno |

O diálogo de pasta do cliente embutido bloqueava o salvamento. O botão agora usa o download padrão do navegador. A automação do evento de download do navegador expirou; não foi usada como prova de arquivo salvo. A interface confirmou a solicitação; os conteúdos completos foram baixados e validados por HTTP. Não houve teste em telefone físico nem avaliação auditiva humana formal. Não chamar essas verificações de conformidade completa de acessibilidade.

As evidências privadas e os MP4s ficam em `.artifacts/vision-profissional` no checkout original: `exportacao-real.json`, `longo-test.json`, `ritmo-test.json`, capturas desktop/mobile e frames extraídos. Não publicar esses vídeos ou transcrições sem autorização específica.

## Como testar

1. Abrir a interface local da versão de revisão. A porta usada nesta sessão é `http://127.0.0.1:8878/`; a instalação anterior continua na porta 8765.
2. Selecionar referência e vídeo bruto. Escolher um dos três presets.
3. Em **Revisar palavras e tempos**, transcrever, corrigir os termos necessários e conferir os tempos. Essa etapa é recomendada, especialmente para nomes.
4. Opcionalmente escolher/salvar a marca. Conferir as instruções prontas e executar.
5. Assistir ao resultado com som; escolher MP4, capa ou SRT e baixar. Os controles voltam a ficar disponíveis após a solicitação.
6. Para remover, usar somente o resultado de teste desejado. O original é preservado. Não testar remoção no arquivo de trabalho do responsável.

## Pendências para comercializar

- **Desempenho:** 63 s levaram cerca de 14 min e 36 s nesta máquina. A medição da referência foi acelerada; a renderização completa ainda precisa otimização. Não prometer edição instantânea.
- **Fidelidade:** os presets são autorais, guiados pela fala e pelo ritmo. Não copiam automaticamente qualquer edição, corte, personagem, 3D, layout ou identidade do vídeo de referência. Qualidade criativa exige revisão do resultado, além de testes técnicos.
- **Mídias de apoio:** não há inserção automática de B-roll de terceiros. Biblioteca e critérios de licença precisam ser definidos antes de ampliar essa função.
- **Oferta e prova:** preço, canal de contratação, CTA real e casos autorizados dependem do responsável. Não foi criada cobrança, checkout, depoimento ou promessa de prazo.
- **Modelo de venda:** opção A, software com processamento no Windows; opção B, serviço assistido com entrega de MP4; opção C, serviço remoto com fila, contas, armazenamento e orçamento de infraestrutura. A hospedagem estática atual não executa esse motor.
- **Licenciamento comercial do conjunto:** confirmar os termos aplicáveis ao modelo de distribuição/venda escolhido; as licenças das fontes estão registradas.
- **Publicação:** aguarda aprovação explícita do responsável, conforme instrução inicial. Atualizar site sem a ponte compatível deixaria os novos presets indisponíveis.

## Limites da validação

A base dos testes é a última publicação, com os motores anteriores preservados nessa branch. O checkout original contém experiências não publicadas e não foi sobrescrito. Os renders demonstram funcionamento e mudanças visíveis; não demonstram equivalência integral com uma referência ou resultado de vendas. O botão de download padrão depende das configurações de destino do navegador.
