# Cartão 415 — o dano não baixa o PV do inimigo (combate × narração)

Fila do QA de 01/01: "Dano não baixa o PV do inimigo / combate não acompanha a narração". O relato completo do QA
não está no repositório; a causa abaixo foi achada no motor a partir do título.

## Causa provada
- O árbitro devolve `ataque` com Força. `_sanity_intent` (`app/engine/acao_fontes.py`) só aceita o ataque se o texto
  casar com `ATTACK_WORDS`/`GOLPE_DECLARADO` (`app/engine/acao_comum.py`).
- Verbos comuns de golpe ficavam fora da lista: "fatio", "investo contra", "rasgo", "retalho", "degolo", "decapito",
  "dilacero", "empalo", "espeto", "descarrego o machado", "desfiro". O ataque virava **teste de Força**
  (`intencao.sem_ataque`): a mesa mostrava "sucesso", o narrador contava o golpe e o PV do inimigo não mudava.
- Com o árbitro sem intenção, "espada" no texto forçava ataque (`_force_risky`) e a mesma conferência o trocava por
  "Força · teste obrigatório".

## Correção
- `GOLPE_DECLARADO` ganha os verbos que só ferem (1ª e 3ª pessoa e infinitivo) e mais verbos com a arma na mão
  ("descarrego o machado", "vibro a espada", "afundo a lança").
- "Rasgo", "retalho" e "espeto" também são nomes ("o Rasgo", "Passo do Rasgo", "um retalho de pano"): só valem como
  o verbo que abre a frase e pega um alvo. "Fatia", "vibra", "mordo" e "arranho" ficaram de fora por ambiguidade.

## Fora do escopo (nomeado)
- Verbo de golpe que ainda não está na lista continua virando teste de Força. Confiar no árbitro quando o texto cita
  um inimigo ativo pelo nome é uma regra mais larga, contra o princípio do cartão 213: decisão do dono.
- `_force_risky` não mudou (o PR #841, cartão 406, mexe nessa linha).

## Provas
- `tests/test_cartao415_golpe_vira_teste.py`: 14 dos 25 reprovam na main e todos passam aqui.
