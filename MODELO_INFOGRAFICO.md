# VISION — composição explicativa azul/amarela

O modo **Editar com referência** reconhece a primeira referência pelo SHA-256 do MP4 recebido. Para a referência SnapInsta de 151,933 segundos, passa a usar `modelo_infografico_n1.py`, com FFmpeg e libass. Não requer instalar Remotion nem alterar dependências.

Referência reconhecida: `72f6cc1df3ae90505d6acd6658d4c447f8e0e1c3fe280c26fc99ba91bf9f647f`.

A composição reserva os 640 pixels superiores para cartões, títulos, comparações e diagramas. O apresentador ocupa a região inferior, com uma janela fixa posicionada a partir dos rostos amostrados. As legendas são sincronizadas com o áudio original. A quantidade de rostos deixa de determinar se essa referência tem uma área gráfica.

Para o bruto sobre IA de 66,459 segundos, a transcrição reconhece estas cenas:

| Intervalo | Composição |
| --- | --- |
| 0–2,94 s | Pergunta de abertura |
| 2,94–5,08 s | Título sobre crescimento do Instagram |
| 5,08–8,74 s | Cartão do pedido genérico |
| 8,74–13,42 s | Diagrama de interações |
| 13,42–18,04 s | Diagnóstico |
| 18,04–23,60 s | Contexto, público e objetivo |
| 23,60–28,04 s | Comparação de pedidos |
| 28,04–34,96 s | Lista de dúvidas do público |
| 34,96–39,44 s | Estrutura do roteiro |
| 39,44–42,96 s | Pergunta sobre curiosidade |
| 42,96–49,10 s | Lista de ações práticas |
| 49,10–58,48 s | Comparação entre produção e interesse |
| 58,48–64,26 s | Diagrama de aplicação |
| 64,26–fim | Chamada para seguir |

Esses tempos vêm das âncoras da própria fala. Não são impostos a outros assuntos. Se todas as âncoras não forem reconhecidas em ordem, o modelo utiliza extratos da fala em cartões e declara essa limitação no plano.

O modelo conserva a duração e a voz contínua. AAC é copiado sem recodificação; outros codecs de áudio são convertidos para AAC. O modelo não normaliza o volume, adiciona música, recorta o fundo da pessoa ou copia marcas e métricas de terceiros.

O catálogo `modelos_referencia_n1.py` informa à Ponte quais modelos estão instalados, o mecanismo necessário e as cenas efetivamente renderizadas. O modelo anterior de sete capítulos continua disponível na instalação que possui seus arquivos e dependências. Referências sem modelo continuam no motor de adaptação por medidas visuais.

Para uma única referência reconhecida, a Ponte reutiliza as medições reais de 600 quadros salvas no modelo, após conferir o SHA-256 completo do arquivo. Arquivos diferentes passam pela análise existente. A reutilização medida na instalação ativa levou 0,115 segundo; esse tempo não inclui transcrição nem renderização.

## Uso

1. Selecione o **bruto original** e coloque a referência azul/amarela como primeira referência.
2. Escolha **Editar com referência** e execute as instruções.
3. Revise o resultado e use os comandos de download ou remoção existentes.

Renomear o arquivo não afeta o reconhecimento. Reexportar ou recomprimir a referência altera seu conteúdo e exige cadastrar o novo arquivo no modelo. Esta implementação adapta a linguagem visual dessa referência; não representa uma reconstrução automática universal de qualquer vídeo.

Antes da instalação na cópia em uso, são feitos backups do código e do estado. A instalação não altera a interface pública nem publica alterações no GitHub.
