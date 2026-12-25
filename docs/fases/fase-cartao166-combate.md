# Cartão 166 (auditoria 141, defeito A6): combate que não fecha

Checkpoint vivo da frente. Branch `caju/cartao166-combate`, base `6745ed43` (main, #579).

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

- [ ] 1. Testes de reprodução (falham sem a correção).
- [ ] 2. Alvo nomeado em combate: o golpe vai no inimigo que o jogador citou; o alvo vai para a frente da lista
  (o cabeçalho mostra quem levou o golpe).
- [ ] 3. Linha do ataque: "Alvo: PV antes → depois" e "bônus +N: Atributo +a (arma), proficiência +p, ...".
- [ ] 4. Gates: testes novos, vizinhança, ruff, catraca.

## Fora do escopo (anti-colisão)

`app/engine/npcs.py`, `app/story.py` (A3, #565), `app/grupo_narracao.py`, `app/narrator.py`, `static/acao.js`,
`static/app.js` (158), `app/grupo_mesa.py`, `static/aventuras.js` (153/156).
