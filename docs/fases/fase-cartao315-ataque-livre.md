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

- Um vocabulário de golpe declarado (`GOLPE_DECLARADO`, verbos e locuções, sem substantivo solto) entra em
  `ATTACK_WORDS` e em `VIOLENCIA`; `_force_risky` passa a usar `ATTACK_WORDS`.
- Promoção a ataque (`intencao.ataque_declarado`): verbo de golpe + inimigo ativo nomeado no texto, sem negação.
  Sem inimigo ativo nomeado vale a regra de antes (NPC fora da luta segue com "Isso é um ataque?").

## Passos

- [x] PR aberto com este documento
- [ ] Testes de reprodução (reprovam na main)
- [ ] Correção
- [ ] Contra-provas de não-ataque
- [ ] Prova jogada (integração pela API)
- [ ] Gates: ruff, catraca, testes focados
- [ ] Resultado em `conta3-315-resultado.md`
