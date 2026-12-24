# Fase — F2c + F2d + F2e: estrutura, inglês e plural no texto do jogador

Branch `caju/f2-estrutura-ingles-plural` (worktree `rpg-f2rest-sasa`), base main `2fbb217c` (já com o #482).
Plano: `~/workspace/proactivity/refatoracao-sem-cara-de-ia-23-12/plano.md`, frentes F2c, F2d e F2e.
**Sem push e sem PR**: a mesa publica.

Regra: só muda o que o JOGADOR lê. Prompt do narrador, comentário, admin, rota e chave ficam como estão.
Fora: `static/privacidade.html` e `static/excluir-conta.html` (decisão do Erick), "VIP" (A73, Erick),
"Changelog" (A11, frente da Sasa), a BÍBLIA (lore) e o emoji da fonte (F2f).

## Checkpoint

- [x] F2c — "o protagonista", "motor", "provedor", "token(s)" no que o jogador lê
- [x] F2d — inglês no texto do jogador (dungeon, feedback, status, bug, login)
- [ ] F2e — plural fixo e plural de molde
- [ ] Provas: testes focados + vizinhos, ruff, catraca
- [ ] RESUMO.md

## Notas por passo

(atualizado a cada passo concluído)

- **Mapa do que o jogador lê nas sagas (antes de mexer).** Chega à tela: `objective`, `title`, rótulo dos `markers`,
  pistas dos atores (Diário), `pontos`, `marcos_extras` (`como`, `opcoes`), `Saga.premissa`, `Ato.titulo/resumo/
  revelacao/evento_global` (`sagas.publica` → `static/aventuras.js`), `descricao` das marcas (vira "Ato N: …" em
  `decisoes`, também mostrado) e as pistas de `entrada` (`world["pistas"]`). Só o narrador lê: `beats` (exceto a lista
  de saídas depois dos dois-pontos, que `desfecho.opcoes_do_roteiro` extrai, e que não tinha "protagonista"),
  `abertura`, `lore` (Bíblia), notas de entrada/elenco, identidade/segredo dos atores e `Ato.funcao` (não sai em
  nenhuma rota).
- **F2c (commit 2).** 152 textos de saga/missão trocados de "o protagonista" para "você" (marcas "Você guardou…",
  "Quitéria ficou ao seu lado", objetivos "manda você…", pistas "Você já viu…"), com os pronomes acertados à mão
  ("tirar a sua vaga", "no seu bolso", "mandou chamar você"). "Entrar sozinho" virou "sem companhia" (a frase não passa
  pelo ajuste de gênero). Prova de que o narrador não mudou: dump de beats/abertura/lore/notas/segredos/função de todos
  os roteiros antes e depois, idêntico. Ferramentas da troca (fora do repo): `tmp-testes/f2/varre.py` (lista o que o
  jogador lê), `auto.py`/`fix.py` (troca + correções), `aplica.py` (aplica trecho único no fonte), `narr.py` (prova).
  **Ficou de fora, de propósito:** "Eco do Protagonista" (nome próprio do chefe do Ato 5 das Seis Eras, em marca, marco
  e mapa): renomear é decisão criativa, vai para o Erick.
- **F2d (commit 2).** "dungeon(s)" → "masmorra(s)" em 19 textos de tela (premissa e Atos I/II/III/V/VI da Cicatriz,
  títulos "O mundo das masmorras", "A masmorra impossível", "O nó sem masmorra", evento do Ato 4 do Avesso) e na
  descrição do conjunto do Rasgo (`equipment.py`). `docs/sagas.md` acompanha os títulos. Bíblia, beats e a fala final do
  Ato VI da Cicatriz (narrador) ficam com "dungeon": **registro** — o narrador pode repetir a palavra na prosa.
- **F2c/F2d de tela (commit 3).** "turno com IA"/"turno de IA" → "turno com narrador" (confirmação de começar aventura,
  treino de duelo, pátio de treino), como já diziam `cota.js` e a loja. Menu da conta "Feedback" → "Fale com a gente"
  (título, aria, botão "Enviar"), "Bug" → "Erro" no tipo (o `value="bug"` da API fica), "Faça login." → "Entre na sua
  conta." (401 do servidor), "login, lobby" → "entrada, saguão" nas Novidades. Testes que prendiam o texto antigo
  atualizados com o texto novo (mesma asserção): `test_missao_polimentos.py`, `test_novato_fluxo.py`.
