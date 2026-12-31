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
| 3. Mapa: a dica da tela explica a névoa quando há névoa | feito | `140feb5c` |
| 4. Árvore: nomes dos Dons sem se sobrepor nem cobrir a foto | feito | `c0f15eff` |
| 5. Árvore: nomes das Vias legíveis (≥ 12 px) e crescendo com o zoom | feito | `c0f15eff` |
| 6. Provas: testes focados, checadores, prints de depois, relatório | feito | este |

Retomada (26/12, cadeira da Sasa): o trabalho não commitado da Árvore foi avaliado contra a medição. Medido depois,
ele resolvia o zoom, mas deixava 3 sobras, corrigidas antes do commit: (a) o nome do Dom numa linha só, ao lado,
alcançava o nome "Fé" → agora em até 2 linhas; com 3 ou mais Dons não há lado livre e o nome só aparece no Dom
tocado; (b) o nome da Via crescendo no ritmo do desenho chegava a 29 px e encostava no nome do Dom → cresce na metade
do ritmo (12 → 13,5 → 15,4 → 17,7 → 20,6 px); (c) no celular deitado (640×360) os nomes de baixo se encostavam com
12 px (o checador responsivo acusou) → com a tela deitada e baixa (`orientation: landscape` e altura ≤ 30rem) o piso
é 1 px menor (11 px; antes 10,5) e a 1ª linha do nome subiu 0,05em. Um piso que acompanhasse o zoom foi testado e
descartado: no 360×640 com a Árvore dentro do hub (sem tela cheia) o zoom de abertura é 0,533, quase o do celular
deitado (0,498), e o nome caía para 11,7 px na régua.
Checador novo: `scripts/ux/checar-arvore-zoom.mjs` (base: 11 falhas; correção: 15/15).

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

- Com 3 ou mais Dons, o nome do Dom não aparece mais de perto, só no Dom tocado (o lado de fora de cada selo fica
  ocupado pelo vizinho). Até 2 Dons, nada muda para o jogador além da posição do nome.
- Com o celular deitado (altura ≤ 30rem) o nome das Vias abre com 11 px, não 12: com 12 px os nomes de baixo se
  encostam no 640×360. Continua acima dos 10,5 px de antes. Nas réguas em pé e no desktop, 12 px.

## Provas (resumo; detalhe no relatório)

- `scripts/ux/checar-arvore-zoom.mjs`: base 4 OK / 11 falhas; correção 15/15 (360, 412, 1366).
- Checadores da Árvore, base × correção, contas novas para cada lado: `checar-arvore-centro` 19/19 nos dois;
  `checar-arvore-responsiva` 46 OK / 0 falha nos dois (paisagem incluída), os dois param no mesmo timeout do botão
  Técnicas da missão; `checar-arvore` e `checar-arvore-sem-via` com as MESMAS falhas nos dois lados ("Usar · grátis"
  na missão; o aviso do herói sem Via fora da vista em 640×360 e 1366×768): defeitos anteriores, fora deste cartão.
- `node --test tests/js/*.test.mjs` 383/383; pytest focado (10 arquivos que leem `arvore.*`/`mapa.js` + árvore/mapas)
  136 passed; trava do Padrão: stylelint de `static/arvore.css` 29 → 29. Sem Python tocado (ruff/catraca sem objeto).

## Publicação (29/12, Sasa)

- `main` `5e6a0d71` entrou por merge (sem conflito, sem force push); push da branch e PR #727 em draft.
- Entrada do `docs/mapa-do-que-falta.md` aponta para o PR #727.
- CI do head `4dd1a71b`: 15 verdes + 1 pulado por regra ("balanceamento (só na main)"); nenhum flake.
- Gates locais sobre a main nova: `ruff check` limpo; `scripts/catraca.py` sem piora; `node --test tests/js/*.test.mjs`
  544/544; pytest focado (os 11 arquivos de antes) 139 passed, basetemp fora do tmpfs.
- `checar-arvore-zoom.mjs` de novo depois do merge da main: 15/15 (360, 412, 1366), mesmos números de antes.
- Falta: revisão e merge (mesa/Erick). Sem merge nesta sessão.
