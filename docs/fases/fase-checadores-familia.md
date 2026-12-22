# Família de checadores quebrados pelo portão do jogador novo

Fonte da verdade do andamento. Worktree `rpg-checadores-familia`, base `59c3473` (main). Irmã de
`caju/checador-combate` (não importada: esta frente é só os outros cinco).

## Como foi provado

Servidor local deste worktree, `DATABASE_PATH=/tmp/rpg-fam.sqlite RPG_LLM_FAKE=1 PORT=8791 CADASTRO_MAX_POR_IP=500`,
Playwright 1.63.0 fora do repositório (o mesmo do CI). Cada checador original rodou sem mudança (o `checar-celular`
fixa a porta 8765 no código: rodou uma cópia com a porta trocada, nada mais).

## Vereditos crus (antes do conserto)

| Checador | Veredito | Onde quebra |
|---|---|---|
| `checar-celular` | quebrado (e falso verde) | 15 FALHA; e as telas "OK" com conta logada mediam o **diálogo do termo** aberto por cima de tudo (cadastro sem `termo: true`). Abas Saga/Campanha/Missão do herói não existem mais; "jogo" sem aventura (turnos 403 termo), "grupo-mesa" sem sala (portão de rank), "jogo-combate" sem Prova (portão), "tecnicas" com `goto` estourando 6 s. |
| `checar-campanha-rank` | quebrado | morre na linha 45: `GET /api/grupos` não traz mais `historias`; a aba Campanha (`#tela-tab-grupo`) virou parte de Aventuras (#306/#322); Prova pedida sem o Farol; sem termo. |
| `checar-caixas-vazias` | quebrado em silêncio | passa quase tudo, mas a semente da sala cai no portão (`409 rank_insuficiente`, Prova sem o Farol) e o saguão é **pulado com um "aviso"**, sem FALHA. Telas finais "não abriram" na corrida concorrente (espera fixa de 1,5 s): reavaliar sozinho. |
| `checar-prova-aviso` | quebrado | 1 FALHA e morre: `#hub-tab-missao` (aba Missão do herói) não existe mais; a faixa da Guilda saiu (#368); Prova sem o Farol; sem termo. |
| `checar-sobras` | quebrado | morre no primeiro passo: `#hub-tab-missao` não existe mais; Saga e Campanha também saíram. |

## Regra do conserto

- Entrada pelo caminho do jogador novo: cadastro com `termo: true` → herói → Farol → conclusão do Farol (padrão de
  `checar-aventuras.mjs`: `conclusoesXp` direto no banco do servidor local) → Prova quando o roteiro precisa.
- Toda semente conferida contra o servidor; semente que falha para o roteiro (não vira "aviso").
- Playwright pelo padrão da casa (`createRequire` + `NODE_PATH=/tmp/pw/node_modules`).
- Asserção nenhuma sai. Tela que não existe mais: a asserção é **repinada** para o lugar onde a mesma coisa mora hoje
  (com o PR que mudou o mundo citado no RESUMO) ou para a decisão que a substituiu.

## Passos

- [x] 1. Vereditos crus dos 5 (acima).
- [ ] 2. `checar-caixas-vazias`
- [ ] 3. `checar-celular`
- [ ] 4. `checar-campanha-rank`
- [ ] 5. `checar-prova-aviso`
- [ ] 6. `checar-sobras`
- [ ] 7. `RESUMO.md` com a tabela e os placares.
