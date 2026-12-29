# Cartão 166 (auditoria 141, defeito A6): combate que não fecha

Checkpoint vivo da frente. Volta 2 (29/12): branch `conta3/166-volta2-retomada`, base `e07c3077` (main, #718).
A volta 1 (25/12, `caju/cartao166-combate`, head 961e3343) nunca foi mergeada; os commits e2c37c75, cac19f51 e
7008dedd foram reaplicados aqui (o único conflito, em `acao_ataque.py`, era a mesma linha `"notas"` que o #658 já
tinha trocado; ficou o lado da main).

## O defeito (jogada da Sol, Feira/Livro-caixa, build ede6d432)

- (a) O bônus de ataque muda de +2 para +5 no meio do combate sem explicação.
- (b) Inimigo com 4 PV leva 6 de dano e fica com 1 PV.

## Causa raiz

- (b) `app/engine/acao_vida.py`, `_combat_target`: com inimigo ativo, devolvia sempre `active[0]`, sem olhar o alvo
  que o jogador nomeou. No Livro-caixa o Comparsa do armazém entra na luta depois do Contrabandista: "ataco o
  comparsa" (4 PV) acertava o Contrabandista (7 → 1). A linha do ataque não dizia quem levou o golpe, e o
  cabeçalho da cena (`contextoDaCena`, `static/app.js`) mostra o primeiro inimigo da lista.
- (a) A arma (e o atributo) do ataque segue a zona (`combat.weapon_profile`): no corpo a corpo a arma de mão (Maça,
  Força), de longe a de distância (Arco curto, Agilidade). Com Força 10 e Agilidade 16 o bônus vai de +2 para +5
  quando a distância muda, e a linha só mostrava "17 + 5 = 22", sem dizer de onde vem o +5. O número estava certo;
  faltava a origem.

## Correção (passos)

- [x] 1. Testes de reprodução (falham sem a correção).
- [x] 2. Alvo nomeado em combate: o golpe vai no inimigo que o jogador citou; o alvo vai para a frente da lista
  (o cabeçalho mostra quem levou o golpe).
- [x] 3. Linha do ataque: "Alvo: PV antes → depois" e "bônus +N: Atributo +a (arma), proficiência +p, ...".
- [x] 4. Gates de 25/12 refeitos na main nova: 8/8 do `test_combate_que_fecha.py`.
- [x] 5. Volta 2: variação +4/+5/+6 do Bambu na Escolta (29/12). Hipótese (a) provada: Forjado na Luta (+1 por
  erro seguido, até +3, zera no acerto) e Corrente de Golpes (+1 por acerto seguido, até +3, zera no erro) mudam
  o bônus turno a turno. Na main a linha mostrava, no máximo, o selo solto "forjado +1". Sonda na main: +5, +6, +5,
  +6, +7, +5, nenhum com origem. Agora: "bônus +7: Agilidade +3, proficiência +2, Forjado na Luta +2 (+1 por erro
  seguido, até +3; zera no acerto)". Sem defeito de cálculo (c): o PV fecha (antes → depois na linha).
- [x] 6. Testes novos: 2 em `test_combate_que_fecha.py` (reprovam na main); `test_habilidades_poderes.py` passa a
  esperar o nome "Corrente de Golpes +2" no texto (a nota da mesa segue "corrente +2").
- [x] 7. Ao vivo, a linha do ataque sai do registro (`LINHA_ATAQUE`, `static/app.js`): o jogador lê o cartão da mesa
  (`dados._resumo_com_modificadores`). O cartão também passa a dizer o porquê (`dados.rotulo_com_porque`, a mesma
  fonte da linha). `test_tela_jogo.py::test_outros_bonus_por_origem` passa a esperar o rótulo inteiro.
- [x] 8. Gates: vizinhança 7476 passed / 126 skipped (sem `test_guilda_jornada.py`, que roda à parte). 2 falhas de
  ambiente: `test_carga` (p95 35,9 s com load ~7; falha igual na main pura) e `test_carrossel_missoes` (`disk I/O error`
  no sqlite; passa sozinho). ruff ✅, catraca ✅ (3 itens melhoraram, linha de base não gravada).
- CI do #720 em 4fc67e11: tudo verde, exceto o flake conhecido `testes de tela (paineis)` → `painel Aventuras (4.1)`
  (o mesmo do #706/#710). `checar-aventuras.mjs` local no head: "Tudo certo". Novo disparo com este checkpoint.
- [x] 9. Telas 360×640, 412×892 e 1366×768 (servidor local, narrador falso, Prova da Guilda, traço Forjado na Luta):
  cartão ao vivo "Força +0 · Proficiência +2 · Forjado na Luta (+1 por erro seguido, até +3; zera no acerto) +2";
  histórico "Boneco de Aferição: 200 → 193 PV · bônus +3: …, Forjado na Luta (…) +1". Capturas em
  `~/workspace/orquestracao-claude/166-telas/shots/` (receita `capturar.mjs` ao lado).
- [x] 10. PR draft pedido pelo conector + op `pr-cartao166-volta2-conta3` na fila.

## Fora do escopo (anti-colisão)

`app/engine/npcs.py`, `app/story.py` (A3, #565), `app/grupo_narracao.py`, `app/narrator.py`, `static/acao.js`,
`static/app.js` (158), `app/grupo_mesa.py`, `static/aventuras.js` (153/156).
