# Cartão 167 (141-A8): Árvore e mapa ilegíveis — zoom e névoa

Branch `caju/cartao167-arvore-mapa` (worktree `rpg-cartao167-conta2`), base `6745ed43`. Ordem do Erick (25/12 18:36):
"pode mandar tudo para correção". Sem push e sem PR: a mesa publica. Relatório completo (medidas, prints, gates) em
`~/workspace/orquestracao-claude/cartao167-resultado.md`.

Regra do cartão: **medir antes de corrigir**, nas réguas do jogador (360×640 e 412×892, servidor falso + Chromium
headless), e corrigir só o que se confirmar.

## Checkpoint

| Passo | Estado | Commit |
|---|---|---|
| 1. Doc da fase | feito | este |
| 2. Medição de antes (Árvore em 360/412/1366/1920; mapa da missão com névoa em 3 momentos × 3 telas) | feito | (fora do repo) |
| 3. Mapa: a dica da tela explica a névoa quando há névoa | a fazer | |
| 4. Árvore: nomes dos Dons sem se sobrepor nem cobrir a foto | a fazer | |
| 5. Árvore: nomes das Vias legíveis (≥ 12 px) e crescendo com o zoom | a fazer | |
| 6. Provas: testes focados, checadores, prints de depois, relatório | a fazer | |

## Medição de antes (resumo)

- **Zoom da Árvore — confirmado em parte.** A geometria cresce 25% por toque no `+` em todas as telas (selo da Via
  35 → 44 → 55 → 69 → 86 px no 360). O que não muda: o nome das Vias fica preso em 10,5 px na tela enquanto o zoom
  está abaixo de 0,875 (no 360 o 1º toque não mexe no texto; no 412 também não). E 10,5 px fica abaixo do mínimo
  de leitura da casa (12 px).
- **Centro sobreposto — confirmado.** Com o zoom que mostra os nomes dos Dons (k ≥ 1,3), "Golpe Pleno" e
  "Olho de Mestre" se sobrepõem e caem por cima do aro da foto, em 360, 412, 1366 e 1920.
- **Névoa sem explicação — confirmado.** A tela cheia do mapa só diz "Sob a névoa" na legenda; a explicação
  ("A névoa abre conforme você explora.") só aparece tocando um losango de 9 unidades de raio.
- **Mapa ~90% vazio — não é defeito.** 95% da carta sob o véu no começo, 92% depois do 1º objetivo, 0% com tudo
  explorado: é a névoa de exploração (fase-mapa-nevoa-importador), que só abre o que o herói já explorou. O
  mapa-múndi da Guilda ainda não existe (`app/mapas.py::portal_do_evento`). Nada inventado para preencher.

## Anti-colisão

A branch `caju/icones-tecnicas-arvore` (não publicada) toca `static/arvore.js` (defs, desenho do nó com ícone,
carta, pin do CSS), `static/arvore.css` (regras `.arv-icone` e `.arv-carta-arte[data-icone]`), `app/arvore_tela.py`,
`static/app.js`, `static/tela-jogo.js`, `scripts/ux/checar-arvore.mjs` e `tests/test_arvore_cor_sangue.py`.
Esta frente fica fora dessas regiões: mexe em `dons()`, `aplicarCamera()`/`enquadrar()` do `arvore.js` e nas regras
`.arv-dom-nome` e `.arv-via-nome` do `arvore.css`. Pins `?v=` não sobem (o `app/estaticos.py` troca pelo hash).

## Divergências do plano (para o corpo do PR)

(nenhuma até aqui)
