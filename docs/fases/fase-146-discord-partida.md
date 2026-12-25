# Fase 146 — o cartão da call do Discord sai do meio da partida

**Decisão:** Erick, 24/12 20:33. Na partida em andamento (anfitrião e convidado) não há botão
"Entrar na call no Discord"; o convite fica no saguão (linha de convites) e no login. O item
"Info da mesa" do menu do HUD sai. O bloco das Aventuras não muda.

**Branch:** `caju/146-discord-partida` · base main `2e2c05d6` · conta 2 · sem push (a mesa publica).

## Divergência do brief (nomeada)

O brief manda manter `botaoDiscord()` em `static/grupo.js` porque "o saguão usa". Não usa: o
saguão tem o `<a id="saguao-discord">` fixo no HTML e só troca o `href`. Os únicos chamadores eram
as duas montagens removidas. Pelo Padrão Anti-IA (sem função órfã, sem CSS morto), a função sai
junto, e saem também as regras `.botao-discord*`, que nada mais usa. Com elas some o marcador de
conflito `>>>>>>> caju/migracao-roxos-mesa` e a linha duplicada que a main trazia no
`gravura.css`. A regra `.grupo-discord`, órfã desde o #525, sai também.

## Checkpoint

- [x] 1. Montagem da partida fora (`grupo.js`, `index.html`, `gravura.css`) (ce5efcf1)
- [x] 2. "Info da mesa" fora (`grupo.js` `infoMesa` + `info:`, `hud-missao.js`) (1e804a72)
- [x] 3. `botaoDiscord` e o CSS `.botao-discord*` / `.grupo-discord` órfãos fora (390b6d21)
- [x] 4. Testes e checador da régua velha atualizados para a régua nova (ce5efcf1, 1e804a72, 390b6d21, 8e3841a7)
- [x] 5. Verificação: 152 testes focados verdes, ruff limpo, catraca exit 0, primeira tela 238,09 KB (base 238,72),
  stylelint gravura.css 222→219 e ux.css 290→290
- [x] 6. Prova nas 3 telas com `scripts/ux/checar-discord-partida.mjs` (20b35577): 48 OK no ramo, 12 falhas na base
  (exatamente o defeito). Relatório em `146-discord-resultado.md` na raiz do worktree, prints em `146-discord-telas/`.

## PR (para a mesa publicar)

**Título:** Discord fora da partida: o botão da call fica só no saguão e no login (cartão 146)

**Corpo:**

Decisão do Erick (24/12 20:33): na partida em andamento ninguém vê o botão "Entrar na call no Discord", nem o
anfitrião nem o convidado. O convite fica na linha de convites do saguão e no login. O item "Info da mesa" sai do
menu ⋯ da mesa. O bloco das Aventuras e o backend não mudam.

- Saem a montagem `#grupo-discord-mesa` (`grupo.js`, `index.html`, `gravura.css`) e o `infoMesa()` com a fiação
  (`grupo.js`, `hud-missao.js`).
- **Divergência do brief:** o brief mandava manter o `botaoDiscord()` porque o saguão usaria, mas o saguão usa o
  `<a id="saguao-discord">` fixo do HTML. Sem chamador, a função sai junto com o CSS `.botao-discord*` e o
  `.grupo-discord`, órfão desde o #525. Com eles sai um marcador de conflito solto
  (`>>>>>>> caju/migracao-roxos-mesa`) e uma linha duplicada que a main trazia no `gravura.css`.
- Testes da régua velha (`test_grupo`, `test_sala_espera`, `test_mesa_espelho_topo`, `test_ux5_visual`, HUD-18 do
  `checar-hud-missao.mjs`) agora afirmam a régua nova. Novos: `tests/test_discord_fora_da_partida.py` e
  `scripts/ux/checar-discord-partida.mjs` (fora do `ci.yml`; ligar é decisão da mesa).
- Pins `?v=` mantidos: o `app/estaticos.py` troca pelo hash do conteúdo.
- Verificação local: 152 testes focados, 356 testes JS, ruff, catraca exit 0, primeira tela 238,09 KB (639 B a
  menos que a base), stylelint `gravura.css` 222→219. Checador: 48 OK no ramo, 12 falhas na base, todas do defeito.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
