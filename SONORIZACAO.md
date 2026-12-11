# Música e efeitos no VISION

Na seção **Som da edição**, o usuário pode ativar **Música de fundo**, selecionar **Eletrônica suave**, **Mais energética** ou **Cinematográfica**, e ativar **Efeitos sonoros**. As opções começam desligadas e não acrescentam botões aos três comandos principais.

A interface envia as escolhas como `audio: {music: boolean, sfx: boolean, style: "suave" | "energetica" | "cinematografica"}` no plano e no lote. A Ponte valida os valores e converte as escolhas em instruções canônicas. Esses controles prevalecem sobre pedidos de música/efeitos escritos no campo de texto.

Também são aceitos comandos como `música de fundo`, `música suave`, `música energética`, `música cinematográfica` e `efeitos sonoros` nos modos que aceitam instruções. Os comandos de áudio são processados na etapa final do `motor_hibrido_n1.py`; chamar diretamente um módulo visual não executa essa etapa.

`sonorizacao_n1.py` gera trilhas instrumentais originais e sons de entrada usando NumPy já instalado. A música é reduzida automaticamente durante a fala por compressão lateral. O mix inclui um limitador de picos e exporta AAC estéreo a 48 kHz. O fluxo de vídeo é copiado sem recodificação.

Nos modelos que fornecem um plano de cenas, os efeitos seguem as entradas dos cartões, listas e diagramas. Sem plano de cenas, é aplicado somente um som de abertura, sem alegar análise sonora completa da referência.

O relatório `.audio.json` registra as escolhas e os tempos dos efeitos. Os relatórios visuais recebem `audioMix` quando a etapa final é executada. Com as opções desligadas, essa etapa não modifica o arquivo.

Não há download de músicas, instalação de pacotes ou dependência de serviços externos. A música fornecida é uma composição instrumental do VISION; a interface atual não importa faixas próprias do usuário.
