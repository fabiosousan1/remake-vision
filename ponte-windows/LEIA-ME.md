# Ponte ESTILO CLOUD N1 para Windows 10

## Instalar
1. No GitHub, clique em **Code > Download ZIP** e extraia.
2. Abra a pasta `ponte-windows`.
3. Execute `INSTALAR.bat` uma vez.
4. Execute `INICIAR_PONTE_N1.bat` e mantenha a janela aberta.
5. Copie o **código de pareamento** exibido na janela da ponte.
6. No site, abra **Conexões**, informe o código e clique em **Salvar e verificar**.
7. Só depois de aparecer **Conectado e pareado**, selecione os Pins e clique em **Baixar referências**.
8. Confirme a quantidade antes de baixar.

Os vídeos ficam em `%USERPROFILE%\\Downloads\\ESTILO_N1_Referencias`.

## Segurança e limites
A ponte escuta somente em 127.0.0.1:8765, aceita chamadas do site oficial e exige o código de pareamento local para biblioteca, edição, downloads e demais ações sensíveis. Sem pareamento, `/status` devolve apenas saúde mínima. Não compartilhe o código. A ponte restringe downloads a links individuais de Pins do Pinterest. Lotes limitados a 30. Não exponha a porta à internet. Não execute com privilégios de administrador. Downloads dependem da disponibilidade pública do vídeo, direitos autorais e termos do Pinterest. Não há garantia de que todo Pin seja um vídeo disponível.

O navegador pode solicitar permissão para acessar a rede local. Autorize apenas se estiver no endereço oficial do ESTILO CLOUD N1. Se o navegador bloquear a conexão, use a exportação TXT já existente como alternativa.
