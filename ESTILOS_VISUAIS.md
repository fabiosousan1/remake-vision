# Estilos de legenda e movimento

## Como usar no VISION

1. Adicione seu vídeo bruto e a referência clara/escura compatível.
2. Ative **Camadas avançadas**.
3. Escolha o estilo das legendas e o movimento do apresentador.
4. Marque a prévia de 12 segundos para conferir o resultado antes do vídeo completo.
5. Execute a edição; a referência e o resultado aparecem lado a lado.

Os três comandos principais continuam sendo Executar instruções, Baixar MP4 editado e Remover vídeo sem salvar.

## Estilos disponíveis

| Estilo | Resultado |
| --- | --- |
| Destaque | Frases curtas; a palavra que está sendo falada recebe a cor de destaque. |
| Pop | Uma palavra por vez, com entrada em escala quando o movimento está habilitado. |
| Caixa | Frases sobre fundo escuro, com a palavra falada em destaque. |
| Discretas | Texto menor, em frases, sem alternância de destaque por palavra. |

As legendas usam a transcrição do bruto. Os grupos respeitam pausas, pontuação, quantidade de palavras e mudanças de cena. As escolhas feitas nos controles prevalecem sobre um estilo indicado no campo de instruções. Pedidos com comandos conflitantes são rejeitados com uma explicação.

## Movimento

- **Padrão do modelo:** conserva os parâmetros da composição existente.
- **Suave:** entrada do apresentador com deslocamento menor e duração de 0,55 segundo.
- **Dinâmico:** deslocamento maior e entrada de 0,25 segundo.
- **Sem movimento:** desativa as animações adicionadas pelo modelo; os movimentos naturais da gravação são preservados.

A entrada usa desaceleração cúbica. Os parâmetros de posição e duração aparecem no plano salvo com a renderização. O mesmo plano alimenta a prévia e o vídeo completo.

## Interface e estilos salvos

O seletor mostra um exemplo visual da legenda. A prévia MP4 permite conferir o comportamento com a fala e o enquadramento reais. Os controles ficam bloqueados durante o envio e a renderização. O exemplo da interface respeita a preferência do navegador por movimento reduzido.

Salvar um estilo com Camadas avançadas habilitadas também guarda as escolhas de legenda e movimento. Os estilos antigos continuam válidos. A escolha entre prévia e vídeo completo permanece separada do estilo salvo.

## Compatibilidade desta entrega

Os novos estilos estão ligados ao modelo avançado de cartões claros/escuros, `cards-recorte-v2`. Outras referências e modos continuam com seus recursos anteriores. O VISION ainda não reconstrói automaticamente todos os efeitos de qualquer referência.

Não houve instalação de dependências, integração do código do Concat nem alteração dos vídeos originais. O catálogo e as legendas desta entrega são implementações próprias do VISION.

## Arquivos principais

- `estilos_visuais_n1.py`: catálogo e validação dos controles.
- `legendas_visuais_n1.py`: legendas reutilizáveis para o renderizador ASS.
- `modelo_camadas_n1.py`: aplicação dos estilos e parâmetros de movimento ao plano.
- `instrucoes_n1.py`: serialização comum e opções explícitas, compatíveis com os comandos existentes.
- `modelos_referencia_n1.py`: identificação dos estilos no plano e no resultado.

Backups e evidências dos testes ficam em `.backups/` e `.artifacts/estilos-visuais/`. A publicação no GitHub continua sujeita à aprovação do responsável.
