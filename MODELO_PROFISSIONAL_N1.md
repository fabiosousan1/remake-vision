# Modelo profissional N1

Implementação local de 07/12/2026 no projeto existente, inspirada na estrutura visual de `TESTE_V14_1796241980.mp4`. A referência mostra uma comparação entre bruto e edição. O modelo utiliza o vídeo escolhido pelo usuário nas duas janelas; não incorpora as pessoas, falas nem a marca da referência.

## Usar no editor

1. Abra a ponte atualizada e a interface `http://127.0.0.1:8765/`.
2. Selecione os vídeos de referência e os brutos.
3. Escolha **Profissional em camadas** e clique em **Renderizar modelo profissional**.
4. Aguarde o processamento. Cada vídeo tem sua própria prévia e download. O arquivo original permanece intacto.

O lote suporta os mesmos 30 brutos/10 referências. O modelo é fixo; selecionar outra referência adapta a paleta e o ciclo, sem reconstruir automaticamente sua geometria. Sem instruções, aplica zoom e grafismos. `legendas por frases` sozinho mantém as janelas e as legendas, sem os grafismos e o zoom opcionais. O áudio original é preservado, sem voz sintética, música ou efeitos sonoros adicionais. A renderização tem custo de processamento maior que os motores FFmpeg.

## Camadas e fontes

Composição Remotion `N1Professional`, 1080 × 1920, 30 fps. A janela principal possui borda arredondada, ajuste leve de contraste/saturação e zoom suave. A janela do bruto é sincronizada e silenciada para evitar duplicar a voz. O fundo usa brilho de destaque e grade vetorial. As legendas são obtidas pelo Whisper instalado, agrupadas em frases curtas e desenhadas com contorno. Setas, tesoura, cartão de mensagem e moldura de celular são vetores originais.

O ciclo segue a duração da primeira referência: cartão entre 12%–22%, destaque de palavras entre 27%–59%, partículas entre 34%–53% e moldura de celular entre 65%–94%. São escolhas adaptadas visualmente, não detecção semântica automática dos efeitos. O tópico do cartão é escolhido entre palavras transcritas; revise a transcrição para uso final.

- Fonte/componente: `ponte-windows/remotion/src/ProfessionalReference.jsx`.
- Parâmetros de janelas, rótulos e fonte: `ponte-windows/remotion/templates/comparacao-profissional.json`.
- Plano e validação de render: `ponte-windows/modelo_profissional_n1.py`.
- Arquivos resultantes: MP4, relatório `.json` e plano editável `.modelo.json`.

A fonte Montserrat é distribuída localmente com sua licença SIL OFL 1.1 em `public/fonts/OFL-Montserrat.txt`, obtida do [repositório Google Fonts](https://github.com/google/fonts/tree/main/ofl/montserrat). As fontes não dependem de carregamento de uma CDN durante a renderização. O vídeo privado usado no Studio (`public/input.mp4`) é ignorado pelo Git.

## Studio e render pelo terminal

```powershell
cd ponte-windows/remotion
npm run studio -- --props caminho/arquivo.modelo.json
```

O arquivo de mídia indicado por `source` precisa estar em `public/` para a prévia local. Use `public/local/` para arquivos privados, diretório ignorado pelo Git, e ajuste `source` no plano de prévia. O renderizador de produção cria uma pasta temporária isolada com a mídia e a fonte.

```powershell
python ponte-windows/motor_hibrido_n1.py edicao --engine professional --reference exemplo.mp4 --video bruto.mp4 --saida profissional_novo.mp4
python ponte-windows/modelo_profissional_n1.py bruto.mp4 previa_nova.mp4 --reference exemplo.mp4 --preview-seconds 12 --scale 0.5
```

O segundo comando produz uma prévia reduzida, com o ciclo condensado no trecho. A exportação pelo editor mantém o vídeo completo e a resolução 1080 × 1920.

## Verificação e publicação

Backups anteriores às alterações: `.backups/modelo_20261206_171146/fontes.zip`. Evidências locais privadas em `.artifacts/modelo-profissional/`, excluídas do Git. A prévia de 12 segundos é `preview.mp4`, 540 × 960. Não confundir essa prévia com a exportação integral.

O modelo adapta a linguagem visual do exemplo. Recortes automáticos de pessoas, objetos 3D e reprodução idêntica de efeitos de outros editores não estão implementados. As versões já instaladas e a segunda pasta do projeto foram preservadas. Publicação das mudanças depende de aprovação explícita do responsável.
