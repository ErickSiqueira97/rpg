# Cartão 338 — Verbos sem custo de PE (checkpoint vivo)

Branch `caju/cartao338-verbos-pe` (Conta 3), base `5f217f8c`. Sem PR aberto por mim: a mesa abre.

## Mapa (sondas em `../338-tmp/`, fora do repositório)

| Caminho | Resultado |
|---|---|
| Técnica do catálogo citada (texto da barra 348/360 "Uso X contra Y.") — 65 técnicas pagas × 4 intenções do árbitro (ataque, técnica, nenhum, perícia), em combate e fora | cobra o custo uma vez, sempre |
| 12 frases livres ("Lanço X no Rato", "X no Rato.", "Ataco o Rato com X", duas vezes na mesma frase, ...) × Árvore e deck legado × 4 turnos seguidos | cobra uma vez por turno; sem PE recusa com "PE insuficiente" |
| Solo pela API (`/api/sagas/{id}/turnos`), Lança de Luz 3 turnos | PE 6→5→4→3 |
| Mesa (`_visao` + `resolve_action` + `_devolver`, 2 heróis, 4 rodadas) | PE de cada um 6→4→2→0, 4ª rodada recusada sem cobrar |
| Eco (4 PE), sombras (3/2 PE), reações com custo | já cobertos por testes (`test_fontes_de_poder`, `test_sombras_pastor`) |
| **A. Técnica genérica** (sem técnica do catálogo: deck vazio) | **o custo sai do `circulo` que a IA (árbitro) escreveu: `circulo: 0` ⇒ "Técnica (Fé, grátis)" — ataque 2d6 ou cura de graça, todo turno** |
| **B. Herói sem Via e sem reserva** (Espadachim/Furioso sem Via, PE 0/0) | **o `via` da intenção da IA passa a trava "a ficha não tem Via": técnica genérica sai de graça (tier 0 ⇒ custo 0)** |

Os dois são a IA decidindo o preço; o servidor é o juiz.

## Passos

- [x] Mapa e provas (sondas)
- [x] Testes de regressão (`tests/test_cartao338_verbos_pe.py`, 24 casos): na base 15 falham e 9 passam (os verbos livres e o truque, que já estavam certos) ("grátis" / Via trocada), com a correção 24 passam
- [x] Correção em `app/engine/acao_tecnicas.py` (commit `0cb74ad2`): `_escolher_tecnica` usa só a Via da ficha;
  `_pagar_tecnica` põe a genérica no mínimo do 1º círculo. Sondas depois: 0 técnicas grátis fora do truque (antes 256)
- [x] Gates: ruff ok; catraca ok (exit 0); JS 624/624
- [x] pytest da vizinhança (356 arquivos, -n 3, fora do tmpfs): 6807 passed, 103 skipped, 0 falhas (29 min 29 s); a jornada E→S da Guilda ficou de fora (lenta, não toca técnica)
- [ ] Push + relatório `conta3-338-resultado.md`

## Correção do CI (01/01/2027, vigia 16:56)

O CI do head `893bfd50` ficou vermelho só no `python 3.13`, que falhou no passo pytest, e no portão que depende
dele. Lint, 3.12 grupos 1 e 2, telas e cobertura passaram. O log pede login, então o teste exato não aparece.

- [x] Rebase na main `2052113e` (25 commits; conflito só no `mapa-do-que-falta.md`, as duas linhas ficaram; `#PENDENTE` → `#785`)
- [x] venv 3.13 (`../venv-313`, mesmo install do job); `test_cartao338_verbos_pe` + `test_bambu_a3_tecnica_generica` 50/50 em 3.13
- [ ] Suíte cheia em 3.13 (`-n 4 --dist loadfile`, como o job): em andamento, log em `../338-tmp/suite313.log`
- [x] A suíte cheia de 16:56 morreu em 37% (a sessão caiu). Retomada 01/01 17:11: rebase de novo na main `bae6b669`
  (sem conflito). Em 3.13, as 50 técnicas/Krampus (`grep circulo|_pagar_tecnica|Krampus` em tests/) 1562 passed
- [ ] Suíte cheia em 3.13 com `--cov=app` (como o job), log em `../338-tmp/suite313b.log`
- Retomada 2 (01/01 18:26): as suítes cheias anteriores morreram porque a VM reinicia (uptime 3 min às 21:30Z).
  Nada tinha sido pushado (remoto ainda `893bfd50`). Gates rápidos no head rebaseado: `ruff check .` (0.16.9) ok,
  catraca exit 0, focados em 3.13 50/50. O 3.13 intermitente também aparece em outros PRs (#739) e na main (31/12)
- [x] Suíte cheia 3.13 (`-n 4 --dist loadfile -rf`, como o job, head `914e5002`): `1 failed, 8731 passed, 129 skipped`
  (32 min 49 s). O único FAILED é `test_carga::test_cem_jogadores_simultaneos` (p95 51,5 s de teto 30 s), o flake de
  CPU desta VM; isolado em 3.13 passa (30 s). Nenhuma falha que o código do 338 cause: sem mudança de código
- [x] Push do rebase (force-with-lease sobre `893bfd50`) para rerodar o CI do #785
- [x] CI do `8d62206a`: `python 3.13`, 3.12 grupos 1 e 2, lint, telas ci/duelo **verdes**. Vermelho só em
  `testes de tela (paineis)`, passo "Loja na tela cheia" — o mesmo do #846, que falha local também na main `bae6b669`
  (corrida R21 da Loja no 360, nota do cartão 200). Fora desta frente; a branch não toca `static/`
- [x] Retomada 3 (23:00Z): remoto = local `346b464e`, main `bae6b669`. CI do `346b464e`: tudo verde menos
  `testes de tela (paineis)` "Loja na tela cheia" (R21 da main). ruff 0.16.9 ok, catraca exit 0. Push para rerodar
