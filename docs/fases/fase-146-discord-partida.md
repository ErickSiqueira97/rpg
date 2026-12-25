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
- [ ] 6. Prova nas 3 telas (partida anfitrião/convidado, saguão, login) + relatório
