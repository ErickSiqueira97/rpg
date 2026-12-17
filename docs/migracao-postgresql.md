# Migração para PostgreSQL no Easypanel

O aplicativo seleciona o PostgreSQL com DATABASE_URL. Quando a variável está
ausente, DATABASE_PATH continua selecionando o SQLite. Uma falha de conexão
com o PostgreSQL interrompe a subida do aplicativo.

## Ensaio

1. No Easypanel, provisione PostgreSQL 16 com volume persistente e rede
   interna. Crie um banco vazio dedicado ao RPG. Configure DATABASE_URL no
   ambiente restrito do serviço ou tarefa com a forma
   postgresql://USUARIO:SENHA@HOST_INTERNO:5432/BANCO. Codifique caracteres
   especiais nas partes da URL e use TLS verificado se houver tráfego fora
   da rede privada. O papel do aplicativo precisa poder criar e alterar os
   objetos de public usados pelo RPG.
2. Use a mesma imagem candidata para importar e rodar a aplicação. Preserve
   o volume rpg-data com retratos, vozes e o SQLite. O Dockerfile atual mantém
   DATABASE_PATH apontando para esse volume.
3. Gere um snapshot consistente com a API de backup do SQLite, conforme o
   [guia de produção](producao.md). Guarde-o com acesso restrito e ensaie
   primeiro com dados sintéticos. Execute no container da imagem candidata.

       python -m app.migrar_postgresql /app/persist/snapshot.sqlite

4. O importador prepara uma cópia temporária do snapshot, aplica nela as
   migrações legadas, importa os registros em ordem de dependência e confere
   todas as linhas, as sequências e os saldos. Se a importação falhar, os
   dados importados são revertidos em conjunto. A inicialização do esquema
   ocorre antes do carregamento. Para tentar de novo, use outro banco vazio.
5. Confira /api/saude, login, personagens, sagas, rodada em grupo, carteira e
   histórico com gateway falso. Faça um pg_dump do banco de ensaio e restaure
   em um banco separado para comprovar o caminho de recuperação. Confirme
   latência e uso de memória no plano KVM 2.

## Virada de produção

1. Com a janela aprovada, pause o ingresso, webhooks e demais escritores.
   Registre o commit e a imagem em uso. Gere o snapshot final com os
   escritores parados, confira sua integridade e retenha o SQLite original.
2. Execute o importador contra um banco vazio, ainda isolado da aplicação.
   Guarde as contagens do relatório e um backup do PostgreSQL pós-importação.
3. Configure DATABASE_URL, suba uma réplica e valide a saúde, uma leitura
   autenticada e os totais financeiros. Libere o tráfego e os webhooks
   somente após a verificação. Reconcilie eventos pendentes no provedor
   antes de encerrar a janela.

As transações de escrita são serializadas por banco durante a transição.
Mantenha uma réplica enquanto turnos, filas e presença dependerem de estado
em memória. Meça tempo de espera no banco antes de ampliar a capacidade.

## Volta atrás

- Antes de aceitar gravações no PostgreSQL, pare a imagem candidata, remova
  DATABASE_URL, restaure a imagem anterior e confirme DATABASE_PATH no volume
  original. Valide a aplicação antes de reabrir o ingresso.
- Depois da primeira gravação no PostgreSQL, feche o ingresso e preserve um
  dump. Restaure o serviço a partir do PostgreSQL quando possível. Voltar
  ao SQLite exige uma reconciliação das gravações ocorridas após a virada,
  incluindo pagamentos, estornos e eventos do provedor. Use o snapshot
  original somente após essa reconciliação e validação.
