# Diagnóstico técnico — Venda em Dia (assistente de vendas no WhatsApp)

Data: 2026-12-01
Autor: Claude (análise solicitada pelo responsável do projeto)
Repositório analisado: fabiosousan1/assistente-de-venda-no-whatsapp-n1 (commit fdf0550)
Método: leitura do código e da documentação. Nenhum arquivo foi alterado e a extensão não foi executada (sem Chrome e sem chave de API disponíveis).

## Implementado

A solução tem dois componentes: uma extensão Chrome (MV3, painel lateral) e um servidor Node local em `127.0.0.1:8787`, sem dependências npm. O servidor chama a API Responses e a de voz da OpenAI. Os dados ficam no `localStorage` da extensão. O `index.html` da raiz é uma versão manual anterior, sem IA.

Pontos sólidos:

- O servidor aceita somente a origem `chrome-extension://<ID>` configurada e compara o token com `timingSafeEqual`.
- Há limite de corpo de 150 KB, timeout de 60 s, trava de uma análise por vez e `store: false` na chamada à OpenAI.
- O servidor não grava logs de conversas.
- O prompt trata a conversa como dado não confiável e exige saída em JSON validada.
- O painel renderiza dados com `textContent`, sem `innerHTML`, o que reduz o risco de XSS.
- O acompanhamento pausa ao trocar de aba, de atendimento ou de cabeçalho do WhatsApp.
- A chave da OpenAI fica somente no `.env`, que está no `.gitignore`.

## Correções

Em ordem de prioridade:

1. Decodificação do corpo no servidor. `body += chunk` converte cada pedaço separadamente, então acentos e emojis partidos entre dois pedaços são corrompidos. O correto é juntar os Buffers e decodificar uma vez só.
2. JSON inválido retorna 502. Um `JSON.parse` que falha cai no `catch` genérico; o correto seria 400.
3. Custo do acompanhamento. A cada mudança detectada, a conversa inteira (até 100 mil caracteres) vai para a OpenAI, sem resumo incremental nem limite diário. Com a voz automática ligada, o custo aumenta.
4. Documentação desatualizada. O README da raiz diz que IA e WhatsApp ainda não estão conectados, mas a extensão v0.5 já faz isso. Há também duas cópias da interface (`index.html` e `extension/panel.html`) que tendem a divergir.
5. Nenhum teste automatizado. A validação registrada é só de sintaxe. Não há teste do servidor nem do parsing do DOM.
6. Dependência do layout do WhatsApp Web. Os seletores `#main`, `[data-pre-plain-text]` e `header [title]` podem quebrar a qualquer atualização. O README reconhece o risco, mas não há aviso claro quando a leitura falha.

## Falta para integração oficial

A integração oficial é a WhatsApp Business Platform (Cloud API da Meta). Itens que ainda não existem no código:

- Conta comercial verificada, número, app e templates aprovados para mensagens fora da janela de 24 horas.
- Hospedagem pública com HTTPS. O servidor atual escuta somente em 127.0.0.1 e não recebe webhooks.
- Recebimento de webhook com verificação do token e da assinatura `X-Hub-Signature-256`, idempotência (a Meta reenvia eventos) e tratamento de status de entrega.
- Envio: mensagens de sessão dentro da janela e templates fora dela. Hoje não há envio, o que é coerente com a regra de não enviar sem autorização.
- Registro de consentimento (opt-in) por contato.
- Banco de dados, login e backup. Hoje os dados ficam somente no `localStorage` do navegador.
- O CRM de oportunidades previsto no `CLAUDE.md`, com transferência para humano, agendamento e follow-up. Nenhum existe no código.
- Tratamento de áudio recebido, imagens e transcrição, que o README declara como não feitos.
- Trilha de auditoria. O servidor não grava logs, o que protege os dados, mas dificulta comprovar o que foi enviado e quando.

## Riscos de conformidade

- LGPD: as conversas dos clientes finais são enviadas à OpenAI, um provedor no exterior. É preciso base legal, aviso aos titulares, contrato de tratamento de dados e política de retenção. O `CLAUDE.md` exige LGPD para produção.
- Termos da Meta: a extensão lê o WhatsApp Web, que não é integração oficial. Isso pode violar os termos e levar ao bloqueio da conta. O próprio README da extensão reconhece que não é integração oficial da Meta.
- Licença: o repositório é público e não tem arquivo `LICENSE`. Sem licença, o código não pode ser reutilizado por terceiros.

## Testes executados

- Leitura de todos os arquivos do repositório (`server/server.mjs`, `extension/*`, `index.html`, READMEs e `.env.example`).
- Busca por segredos nos arquivos lidos: nenhuma chave ou token encontrado.
- Execução: não realizada. Falta Chrome com a extensão e uma chave de API.

## Próximo passo sugerido

1. Corrigir os itens 1 e 2 do bloco de correções, com testes do servidor.
2. Decidir a base legal e o aviso LGPD antes de enviar conversas reais à OpenAI.
3. Avaliar a Cloud API da Meta como caminho de produção, com hospedagem pública e consentimento registrado.
