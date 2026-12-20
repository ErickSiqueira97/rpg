# Fase Resolve 275: cobertura de regressão do painel da missão no computador

PR de salvamento. Origem: PR #275 ("Painel da missão volta para a coluna ao lado no computador"), parado e em
conflito com a main. Branch `caju/resolve-275-painel-desktop`, base `d0783e4`.

## Contexto

No computador, a regra de uma coluna do celular (`#jogo .mesa`, no topo do `static/ux.css`) pesava mais que
`.tela-jogo .mesa` e vencia. O painel (Missão com o mapa, Mochila, Técnicas, Diário) caía embaixo da cena e cobria a
narração e a ação. A correção já está na main: no bloco `@media (min-width: 60rem)`, comentário "Bug 3 (15/12)", a
regra é `.tela-jogo .mesa, #jogo.tela-jogo .mesa`.

## O que é salvo e o que é descartado

| Do #275 | Destino | Motivo |
|---|---|---|
| CSS com seletores gêmeos `#jogo .x, .tela-jogo .x` | Descartado | A main já corrige com a forma composta `#jogo.tela-jogo .mesa` |
| `tests/test_tela_jogo_desktop.py` | Salvo, adaptado | A main não tem teste da cascata sem navegador |
| Passo de sobreposição no `scripts/ux/checar-ci.mjs` | Salvo, conferido | A main só mede 1920, tema claro, na aba aberta; faltam 1280 e 1440, os dois temas e as 4 abas |

Este PR não muda CSS de produção. Se o teste falhar contra a main, a fase para e o caso reabre como defeito.

## Plano

1. [x] Este documento.
2. [x] Teste de cascata adaptado, com a prova de que falha sem a correção.
3. [x] Passo de sobreposição no verificador de telas.
4. [x] Verificações: pytest, testes JS, ruff, catraca, `node --check`, verificador de telas com prints.
5. [x] Checkpoint final.

## Diferenças para o #275

- O teste original procurava o texto da regra dentro do `@media`. O novo resolve a cascata: lê as folhas na ordem do
  `index.html` e calcula qual regra vence em cada largura (360, 412, 959, 960, 1280, 1366, 1440 e 1920). Assim ele
  também falha se a regra continuar no arquivo, mas perder para outra. Só avalia consultas de largura; o resto fica
  com o navegador.
- No verificador de telas, os seletores do #275 continuam válidos na marcação atual. Mudou o rigor: no original, uma
  caixa ausente passava na conferência de sobreposição; agora falha. Também confere que cada aba abriu.

## Checkpoint final

Arquivos e commits (locais, sem push e sem PR; o Caju revisa e sobe):

- `docs/fases/fase-resolve-275-painel-desktop.md`: `638a0cc` e o commit deste checkpoint.
- `tests/test_tela_jogo_desktop.py`: `b16be7f`.
- `scripts/ux/checar-ci.mjs`: `7ccd5cc`.

| Verificação | Resultado |
|---|---|
| `pytest tests/test_tela_jogo_desktop.py` | 17 passaram |
| Vizinhos (tela de jogo, paleta, peso do front, `test_ux*`, design) com o teste novo | 135 passaram |
| `node --test tests/js/*.test.mjs` | 258 passaram |
| `ruff check app` | Sem erro |
| `python scripts/catraca.py` | Saída 0 |
| `node --check scripts/ux/checar-ci.mjs` | Sem erro |
| Verificador de telas na branch | 187 OK, 0 falha |

Prova de que guardam a correção, sempre em cópia temporária:

- Teste de cascata: 5 falhas em cada um dos três casos (regra de duas colunas apagada; regra sem
  `#jogo.tela-jogo .mesa`; regra de uma coluna com peso maior).
- Verificador de telas sem `#jogo.tela-jogo .mesa`: 34 falhas, 32 do passo novo e 2 do passo de 1920 que já existia.

Prints em `~/workspace/orquestracao-claude/tmp-testes/telas-275/` (fora do repositório):
`mesa-paineis-1280-light.png`, `mesa-paineis-1280-dark.png`, `mesa-paineis-1440-light.png`, `mesa-paineis-1440-dark.png`.

Não rodado aqui: a suíte pytest inteira e os jobs de PostgreSQL e Docker (ficam com o CI), e o axe-core, que não está
instalado nesta máquina. O verificador usou o Chromium 1243 local com o Playwright 1.67 alfa; o CI usa o 1.63.0.

Observações, sem mudança neste PR:

- `static/mapa.css` tem, em `@media (min-width: 70rem)`, um `#jogo .mesa` de `1.45fr`/`1fr` que hoje perde para a regra
  do `ux.css` e não tem efeito.
- A catraca avisa que 1 item melhorou e pode ser travado com `--gravar`. Já vem da main; `docs/catraca.json` não mudou.
