# Fase — Cartão 173 (141-C3): Novidades atualizada e "Voltar ao jogo" que retorna à tela anterior

Branch `caju/cartao173-novidades`. Sem merge nesta frente (decisão do Caju).

## Escopo

1. `static/changelog.html`: entrada `2026.12.25` (4 itens: Árvore pra todos, voz do narrador no Discord,
   Grimdale/Krampus até 06/01, polimento no celular) + linha no sumário.
2. `static/changelog.js` (novo): "Voltar ao jogo" volta à página de antes das Novidades com
   `history.go(-(n+1))`, pulando os saltos do sumário; aberta direto, segue o `href="/"`.
3. `tests/test_ux4_secundarias.py`: exige a data 2026-12-25 e ≥ 45 `<p>`.

## Divergências nomeadas

- Brief pedia mexer só no HTML. A CSP (`script-src 'self'`) e o teste de CSP proíbem script embutido, então o
  voltar mora em `static/changelog.js`.
- `history.back()` simples voltaria só um salto do sumário; o script conta os saltos.
- Limite: se o navegador recarregar a página em vez de restaurar do bfcache, o jogo abre em Heróis (como antes).

## Checkpoint

- [x] 7bbf315e — entrega (prova no Chromium 19/19 em 360×640, 412×892, 1366×768).
- [x] 29/12 — merge da main 365bfda3: conflito com a entrada `2026.12.26` resolvido mantendo as duas
      (26 no topo, 25 logo abaixo); teste fica o da main (ordem decrescente, sumário = versões) + 2026-12-25.
- [x] PR #729 em draft publicado (head 4fd90ba0).
- [x] CI do head 4fd90ba0 verde: 15 success + `balanceamento (só na main)` skipped. O `testes de tela (paineis)`
      (com "painel Aventuras (4.1)") passou de primeira, sem flake neste ciclo.
- [x] Gates locais: `ruff check .` ok; `scripts/catraca.py` ok (3 melhoraram, sem `--gravar`); pytest focado 65 passed.
- Nota: 3 rodadas locais do `checar-aventuras.mjs` (29/12) não serviram de prova: a máquina estava com load 41 em
  4 núcleos e sem RAM livre; as 3 caíram por ambiente (navegador fechado, Chromium sem abrir, servidor sem subir),
  com 0 linhas FALHA. Como o CI passou, não havia vermelho a separar.
- [x] Head 17d6a2dd (só doc): vermelho só no passo "painel Aventuras (4.1)", diff p/ o head verde = só `docs/fases/` → flake conhecido. Re-disparo pelo merge da main f6b62e4a (#727, sem conflito).
- [ ] Merge: fora desta frente (fila/Caju).
