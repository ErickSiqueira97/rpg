# Fase: combate com o alvo uma vez só (cartão 212)

Branch `caju/combate-alvo-unico`, a partir da main `bc48cd80`. Brief corrigido pelo Erick em 26/12 11:08.

## Defeito

Na tela de combate o alvo aparecia duas vezes: a faixa "Alvo · Boneco de Aferição · 9/20 PV" com barra, logo abaixo do
PV/XP, e o cartão dentro da caixa "Em combate" com o mesmo nome, barra e PV, mais "Muito ferido" e "defesa 12". O botão
"Ordem" era uma caixa de 44 px de altura para uma função pequena.

## Correção (direção do Erick)

1. A faixa "Alvo" fica e vira o bloco único do alvo: nome, barra, PV e defesa compacta ("Def 12"). A defesa é o
   `inimigo.ca` do servidor, o mesmo número que o cartão mostrava. Ataques extras e condições do alvo, quando existem,
   vão numa linha pequena da faixa (nada some).
2. "Muito ferido" (estado em palavra) sai do cartão.
3. O cartão do alvo (o 1º inimigo vivo, o mesmo da faixa) ganha `data-alvo` e some da caixa "Em combate" enquanto a
   faixa está à vista; o título "Em combate" também. A caixa fica com Ação/Bônus/Reação. Outros inimigos (luta com
   mais de um) continuam na caixa. Sem a faixa (fim do combate, HUD não carregado) o cartão volta.
4. "Ordem" vira botão sem borda na linha "Você › alvo · Rodada N". A caixa de toque segue com 44 px (HUD-24 do
   `checar-hud-missao.mjs`), com margem negativa: a linha da rodada fica com 20 px, sem altura extra.
5. O dano flutuante do alvo sobe da faixa quando o cartão está escondido.
6. Estilo morto removido: `.cena-inimigo-estado` (gravura.css). Classes compartilhadas não foram tocadas.

## Checkpoint

- [x] Código: `static/app.js`, `static/hud-missao.js`, `static/hud-missao.css`, `static/gravura.css`, `static/ux.css`.
- [x] Teste de guarda: `tests/test_combate_alvo_unico.py`.
- [x] Gates: suíte JS 470/470; 163 testes de tela focados (inclui `test_peso_do_front.py`, 4/4); `ruff check .` limpo;
  `scripts/catraca.py` verde (2 itens melhoraram, sem `--gravar` para não mexer na linha de base de outras frentes).
- [x] Checadores no app real (servidor falso, porta 8812, banco próprio): `checar-combate-celular.mjs` 175 OK;
  `checar-hud-missao.mjs` 229 OK (a 1ª rodada pegou o HUD-24, toque de 17 px no "Ordem"; corrigido na causa).
- [x] Provas nas 3 réguas em `combate-alvo-provas/` (36 OK): `combate-360x640.png`, `combate-412x892.png`,
  `combate-1366x768.png`, e `*-caixa.png` no celular com a caixa à vista. A defesa da faixa ("Def 11") bate com o
  `ca` que o servidor devolve no GET da missão.
- [x] Push SSH (receita da casa) e remoto relido; op `push-pr-combate-alvo-unico` na `fila-publicacao.json`
  (estado `push_feito_pronta_pr_main`); seção do cartão 212 no `noite-25-12-relatorio.md`. A mesa abre o PR contra main.
- [ ] Suíte Python inteira: rodando em série na máquina carregada quando a sessão fechou (sem falha até ~22%);
  não é gate do brief. O CI 16/16 do PR é a conferência completa.
