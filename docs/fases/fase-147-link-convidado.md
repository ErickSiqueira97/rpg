# Fase 147 (parte 2) — o link copiável por qualquer jogador pronto

Cartão 147, parte 2 de 2. As 9 decisões do link do convidado vieram do Duet da Saya com recomendação e,
pela régua do Erick, entram as recomendadas. A lista abaixo é a especificação fechada.
Branch `caju/147-link-convidado`, empilhada sobre a parte 1 (`68b30c99`). Brief:
`brief-147-link-convidado-conta3.md` (conta 3). Sem push e sem PR: a mesa publica depois que a parte 1 mergear.

## As 9 decisões

1. Só quem está sentado e pronto (`aceito`) compartilha o link.
2. O bloqueio é conferido contra todos os sentados, com mensagem neutra.
3. Um token por pessoa.
4. O link vencido renasce quando qualquer pronto abre a sala. O anfitrião ganha "Gerar novo link", que invalida os antigos.
5. Quem saiu não volta pelo link.
6. Com a sala cheia, o botão fica desabilitado com "Sala cheia" para todos.
7. Textos: "Peça um link novo a alguém da mesa". A mesa encerrada tem texto próprio.
8. Qualquer pronto pode apontar o `!narrar` do Discord.
9. DECISOES.md, itens 5 e 7, atualizados no mesmo PR.

## Desenho

- **Tokens por pessoa** em `dados_json.links = {user_id: {"t": token, "e": expira}}` (sem migração). O token do
  anfitrião continua espelhado em `grupos.codigo`/`codigo_expira`, que é onde ele nasce no `criar()` e onde o
  `resolver_mesa` já procura.
- **Saguão:** em `lobby`, quem é `aceito` recebe o próprio token (`_garantir_link(grupo, user_id)`). Se o token
  venceu, cunha outro na hora (D4). O convidado pendente recebe `link: ""`.
- **Entrada:** `entrar_link` acha a sala por `grupos.codigo` ou pelos tokens pessoais (varredura limitada, por
  `updated_at DESC`). As barras novas usam `LINK_NEUTRO`: o dono do token já não está sentado; quem entra já foi
  da mesa (`saiu`/`recusado`); bloqueio contra qualquer sentado; `removidos`, como antes.
- **"Gerar novo link":** `POST /api/grupos/{id}/novo-link`, só o anfitrião e só em `lobby`. Apaga `links`,
  cunha um token novo para o anfitrião (também em `grupos.codigo`) e deixa um recado no chat.
- **Bot:** `resolver_mesa` aceita os tokens pessoais (mesa em `lobby`/`ativo`, token válido).
- **Textos:** os novos `LINK_NEUTRO`/`LINK_VENCIDO` terminam em "a alguém da mesa". A mesa `encerrado` cai em
  `LINK_ENCERROU`, a sala fechada antes de começar em `LINK_FECHOU` (texto do integral, CB10), e `LINK_COMECOU` fica
  só para a mesa `ativo` (correção do veredito do Bambu, 28/12).
- **Tela:** `linkDaSala` usa `d.link`. Com a sala cheia, o botão fica desabilitado com "Sala cheia" e o WhatsApp
  some. O anfitrião vê `#saguao-novo-link` ("Gerar novo link"), com confirmação.

## Checkpoint (fonte da verdade)

- [x] 1. Leitura do brief, do Padrão Anti-IA, do relatório da parte 1 e das âncoras; documento da fase.
- [x] 2. Servidor: token por pessoa + quem vê o link no saguão (`b726203e`, junto da entrada do passo 3).
- [x] 3. Servidor: `entrar_link` (dono do token, quem saiu, bloqueio contra todos) em `b726203e` + textos em `8019c85d`.
- [x] 4. Servidor: rota `novo-link` + `resolver_mesa` com token pessoal (`f38203ca`).
- [x] 5. Tela: link de qualquer pronto + "Sala cheia" + "Gerar novo link" (`83c201e6`; peso 244.546 → 244.781 B, stylelint de `ux.css` 135 → 135).
- [x] 6. `DECISOES.md`, itens 5 e 7.
- [x] 7. Testes novos (`tests/test_link_convidado.py`, 9, todos falham na base `68b30c99`) + 12 testes existentes ajustados
      pela regra nova, em 8 arquivos (`31318946`, `74419e02`). Correções de servidor que os testes revelaram:
      `d014c7e1` (quem saiu fica lembrado quando o assento é reusado) e `854ee273` (os links seguem com a mesa em jogo).
- [x] 8. Verificação da casa: vizinhança (47 arquivos) 591 passed, 2 skipped; JS 360/360; ruff limpo; catraca exit 0;
      peso 244.797 B (teto 245.760); `checar-saguao-link` "Tudo certo" (114 OK); `checar-aventuras` "Tudo certo" (345 OK).
      Prova nas 3 telas em `tmp-testes/147-prova2/` ("Tudo certo", 30 OK).
- [x] 9. Relatório `147-link-convidado-resultado.md`.

## Notas de execução

- `app/grupo_mesa.py` tem teto de 800 linhas (`test_modulos_divididos`) e já está com 709. A mecânica dos tokens vai
  para um módulo à parte, `app/grupo_links.py` (mixin `LinksDaMesa`, no mesmo molde das outras partes do `GrupoService`).
  `entrar_link`, `resolver_mesa` e `_saguao` continuam em `grupo_mesa.py` e chamam esse módulo.
- `instalar_rotas` está na catraca com complexidade 32. A rota nova entra numa função própria (`_rota_novo_link`).
- **Leituras nomeadas** (detalhe no relatório): o anfitrião com o próprio convite aberto não tem link (pronto = aceito);
  a sala fechada antes de começar cai em `LINK_FECHOU` (o texto do integral); o link que renasce substitui o vencido, então o token
  velho passa a responder `LINK_NEUTRO`; o `resolver_mesa` agora confere se o dono do token segue pronto (correção de 28/12).
- Fora das âncoras e necessário: `criar()` grava o token do anfitrião em `links`; `_sentar()` guarda em `saidos` quem
  saiu antes de reusar o assento; `iniciar()` leva `links` para a mesa em jogo; `rotas_bot.py` (só a docstring).

## Porte para a main de 27/12 (Conta 2, fila do reset: "aceite do link de convite pelo convidado")

O item 3 da fila (`prompt-conta2-reset-rush.md`) é esta parte 2: ela já estava pronta desde 25/12, mas nunca foi
publicada, e a parte 1 (`push-pr-147-convite-sala`, head `68b30c99`) segue parada como `liberada_para_o_vigia`.
Reescrever duplicaria código testado. Por isso, a pilha inteira (parte 1 + parte 2, 24 commits) foi rebaseada sobre
a main `d3ff9418`, na branch `caju/mesa-convite-aceite` (worktree `convite-aceite-wt`). Vai num PR só, em draft.

- [x] Rebase: 2 conflitos. `static/index.html`: a main trocou os ícones do WhatsApp/Discord por `<use>`; ficou o da
      main, mais o botão "Gerar novo link". `static/aventuras.js`: os cartões 153/156 (#569) fizeram a mesa contar só
      para o herói que sentou. Fundido: `doHeroi = naMesa(m) && personagemId === herói do topo`, e
      `listaDePartidas` usa `conviteDeOutro`.
- [x] Encaixe com os cartões 153/156 (testes vindos da main depois da parte 1):
  - `_resumo()` passa a mandar o `personagemId` também para a sala própria ainda pendente. É o herói escolhido ao
    abrir. Sem isso, o `naMesa` do 147 nunca contava a sala própria.
  - `naMesa` devolve booleano.
  - `tests/js/mesa-do-heroi.test.mjs`: o recorte leva o `naMesa` e ganhou o caso da sala própria.
  - `test_cartoes_153_156_farol_em_mesa.py`: o anfitrião aceita o próprio convite antes do Começar (decisão 2). É o
    mesmo ajuste que a parte 1 fez nos outros testes.
- [x] Mais 4 testes da main (#578, #579, #612), posteriores à parte 1, começavam a sala sem o anfitrião aceitar.
      Ganharam o aceite dele: `test_orcamento_valvula1`, `test_orcamento_valvula2` (2) e `test_voz_presintese`.
      Um deles também passa a chamar `_garantir_link(grupo, user_id)`, a assinatura da parte 2.
- [x] Bateria de mesa/grupo/link (76 arquivos): 1.193 ok, e as 4 falhas acima foram corrigidas (44/44 nos afetados).
      JS 492/492. ruff limpo; catraca exit 0. 1ª tela 240.244 B (main 239.919, +325 B; teto 245.760).
- [x] Telas (`provas-cartao147-convite/`): `checar-saguao-link` deu "Tudo certo" (114 OK) nas 3 telas. O
      `checar-sala-espera` (fora do CI) falha em "o toque no assento abre a ficha" e nas ações da ficha. É
      **preexistente**: a main pura `d3ff9418` falha nos mesmos 24 pontos e em mais 1 ("convidado: só o Discord", que
      este PR resolve). Fica nomeado; não é deste PR.
- [x] Suíte inteira, 1ª rodada: 44 falhas. Todas vinham do `sentar()` de `test_torre_grupo` (Torre em grupo, PRs
      01–10, posteriores à parte 1), que começava a mesa sem o anfitrião aceitar. Agora todos aceitam: Torre 162 ok.
      2ª rodada: **7.279 ok, 1 falha**, `test_carga::test_cem_jogadores_simultaneos` (p95 36 s sob `-n 4` + servidores
      locais; é a falha de carga conhecida desta VM, que também falha na main).
- [x] PR #657 (draft) + `cartao147-resultado.md` + op `push-pr-147-convite-aceite` na fila (e nota para o vigia na op
      da parte 1: `68b30c99` fica superada por este PR).

## Correção do veredito do Bambu (Conta 3, 28/12) — `brief-conta3-657-correcao.md`

O veredito (NÃO-MERGEAR, roteiro de 35 casos) não está nos comentários do PR; os bloqueios vêm do brief.

- [x] Rebase sobre a main `origin/main` de 28/12 (3 commits atrás, sem conflito).
- [x] 1. Bot (CB19 / caso 8.2): o `resolver_mesa` só aceita o token cujo dono segue pronto (`aceito`) na mesa.
- [x] 2. Recado pelo link de membro ausente (caso 3.2): quem saiu e foi chamado de novo volta como `convidado`
      e o token velho dele seguia valendo (o dono só precisava estar "sentado"). Agora o dono do token precisa estar
      `aceito` (decisão 1: só o pronto compartilha), no `entrar_link` e no bot, pela mesma função.
- [x] 3. Texto de sala fechada: a sala fechada antes de começar volta ao texto do integral ("Essa sala fechou. Peça
      um link novo para quem abriu a sala."); a mesa encerrada mantém o texto próprio (decisão 7), `LINK_ENCERROU`.
- [x] 4. Testes em `tests/test_link_convidado.py`: 3 novos (`test_bot_do_discord_recusa_o_link_de_quem_saiu`,
      `test_link_de_quem_saiu_e_foi_chamado_de_novo_so_vale_depois_que_ele_aceita`,
      `test_sala_fechada_antes_de_comecar_tem_o_texto_do_roteiro`) + o do texto da mesa encerrada ajustado. Sem a
      correção, 3 falham (bot, recado, texto encerrado); com ela, 12/12. `test_saguao` e `checar-saguao-link.mjs` voltam
      a esperar "fechou" (o texto da main). ruff limpo, catraca exit 0.
- [x] 5. Verificação: vizinhança (55 arquivos: mesa/grupo/convite/link/saguão/sala/bot + os que a branch toca),
      `-n 4`, 533 ok, 44 skip e 2 falhas, ambas do `test_bot_discord` (o fixture punha a mesa sem ninguém sentado, e o
      código do anfitrião agora morre com ele). O fixture ganhou o anfitrião `aceito`, sem tocar em assert: 11/11.
      ruff limpo; catraca exit 0; `checar-saguao-link` "Tudo certo" (120 OK) nas 3 telas, com "Essa sala fechou...".
- [x] 6. Push na mesma branch (`caju/mesa-convite-aceite`); PR #657 segue draft.
