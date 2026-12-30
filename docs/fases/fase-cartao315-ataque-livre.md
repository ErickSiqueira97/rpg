# Cartão 315 — D3: ataque em ação livre não convertido pelo motor

Bloqueador de lançamento (playtest geral do Quati, 29/12). Dono: Conta 3. Branch `caju/cartao315-ataque-livre`, base `8dc95f70`.

## Problema

Ataque declarado em texto livre virava só narração: o motor não rolava, o inimigo não perdia PV.
O relatório do Quati (D3) com a frase exata não estava à mão; o trabalho cobre a classe do defeito.

## Causa (sondagem no Boneco de Aferição, 36 frases × 3 rótulos do árbitro)

1. `_sanity_intent` (`app/engine/acao_fontes.py`) rebaixa o ataque do árbitro quando o texto não casa `ATTACK_WORDS`
   (`app/engine/acao_comum.py`). O vocabulário só tinha a 1ª pessoa de poucos verbos: "golpeia", "Brisa ataca",
   "ataquei", "dou uma espadada", "invisto contra", "cravo a espada", "bato com a espada", "estoco", "perfuro",
   "esmago", "parto pra cima" eram rebaixados a teste/nenhum.
2. Árbitro "nenhum": `_force_risky` (`app/engine/resolve.py`) usa um regex próprio ainda mais curto ("chuto",
   "tento acertar", "arremesso a adaga" ficavam sem rolagem).
3. Árbitro perícia/atributo (ex.: Atletismo) com verbo de ataque e inimigo ativo nomeado: nada promovia a ataque.

## Correção

- `GOLPE_DECLARADO` (`app/engine/acao_comum.py`): verbos em qualquer pessoa e locuções com arma, sem substantivo
  solto ("o golpe do boneco" não conta). Entra em `ATTACK_WORDS` e em `VIOLENCIA` — o árbitro que diz ataque não é
  mais rebaixado.
- `intencao.ataque_declarado`, chamada em `resolve._ler_intencao` logo depois de `_sanity_intent`: golpe declarado +
  inimigo ativo nomeado → ataque, seja o rótulo do árbitro perícia, atributo ou nada. Vale o rótulo do árbitro
  (regra de antes) se: sem nome, negação ("não ataco"), outra família no texto (observar, conversar, investigar),
  fuga, técnica. NPC fora da luta segue com "Isso é um ataque?".
- `_force_risky`: "não ataco" e "me esquivo do ataque" deixam de ser forçados a golpe (já reprovavam na main).

## Passos

- [x] PR aberto com este documento
- [x] Testes de reprodução: `tests/test_cartao315_ataque_livre.py` — 79 reprovam na main (6c536f6c)
- [x] Correção — 108/108 no arquivo novo
- [x] Contra-provas de não-ataque (11 frases × 2 rótulos)
- [x] Prova jogada pela API (Prova da Guilda, árbitro rotula Atletismo, golpe tira PV do Boneco)
- [x] CI do head fc56f832 vermelho (3.12 grupo 1, 3.13): `test_auditoria_regressao::test_ataque_sem_inimigo_ativo_nao_rola...`
  — "ataco" sem inimigo rolava. Causa: `ATTACK_WORDS` com `|` solto; `acao_vida.py:95` concatena um sufixo de alvo que
  passou a valer só para a última alternativa. Correção: alternação agrupada `(?:...)` em `ATTACK_WORDS` e `VIOLENCIA`.
  Não era o flake do Aventuras (paineis verde). Rebase na main 5e6a0d71.
- [x] Gates: ruff ✅, catraca ✅, focados 152/152 (auditoria_regressao, cartao315, ajustes_narrador). Rebase na main
  f6b62e4a; CI do head a4cec2f7: 15/16 verdes + balanceamento pulado (só na main). Suíte local parada em 58%: a
  máquina estava saturada (load 40, OOM derrubando workers do xdist); o CI cobriu a suíte inteira.
- [x] Resultado em `conta3-315-resultado.md`. PR segue DRAFT, sem merge.
