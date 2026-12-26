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
4. "Ordem" vira botão baixo, sem borda, na linha "Você › alvo · Rodada N"; a área de toque segue 44 px pelo `::after`.
5. O dano flutuante do alvo sobe da faixa quando o cartão está escondido.
6. Estilo morto removido: `.cena-inimigo-estado` (gravura.css). Classes compartilhadas não foram tocadas.

## Checkpoint

- [x] Código: `static/app.js`, `static/hud-missao.js`, `static/hud-missao.css`, `static/gravura.css`, `static/ux.css`.
- [x] Teste de guarda: `tests/test_combate_alvo_unico.py`.
- [ ] Gates: suíte JS, testes de tela, ruff, catraca, peso do front.
- [ ] Provas nas 3 réguas em `combate-alvo-provas/`.
- [ ] Push SSH, fila de publicação e relatório.
