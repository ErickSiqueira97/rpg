# Árvore ARV3 + ARV4: ids crus e frase quebrada no texto do servidor

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-arv3-arv4`, base `main` `2fbb217c`.
Frente F6 da refatoração "sem cara de IA" (auditoria `relatorio-arvore.md` de 23/12, plano seção F6). ARV1+ARV2 estão
no PR #484. Esta frente mexe só no texto que o servidor monta: `app/arvore.py` e `app/techniques.py`. Nada em
`static/` (o `arvore.js` só exibe o que vem da API).

## Defeitos (medidos no JSON da auditoria, 209 nós)

1. **ARV3, atributo pelo id:** 40 faltas do tipo `atributo` saem "pede forca 12", "essencia 15", "percepcao 14"
   (`falta_atributo`, o `nome` que chega é o id).
2. **ARV3, tipo de dano pelo id:** os efeitos gerados para técnica de ataque sem descrição saem
   "mod de dano trovao/necrotico/eletrico/psiquico/acido" e "dano fogo" sem o "de" (`publica`).
3. **ARV4, camada com travessão na frase:** "A camada IV — Assinatura pede…" e "…é da camada III — Maestria inicial."
   O rótulo `CAMADAS` foi feito para título.
4. **ARV4, motivo longo repetido:** "Fora da sua Via não se vai mais fundo do que dentro: a sua técnica mais funda é da
   camada …" aparece em 52 nós (tipo `dip`).

## Decisões

- Atributo pelo rótulo do jogo (`app.engine.math.ATTR_NAMES`): "pede Força 12".
- Tipo de dano pelo rótulo do combate (`app.engine.combat.DANO_NOMES`), com "de": "dano de trovão: 3d6 + mod (ataque
  contra a CA)". O "mod" e o "CA" ficam: a tradução deles é a ARV5 (decisão do Erick aprovada, frente própria).
- Camada dentro da frase por um helper só (`camada_na_frase`): "a camada III (Maestria inicial)", usado pelos dois motivos.
  A composição do nome da camada no meio da frase deixa de existir em dois lugares.
- Motivo de outra Via curto e uma vez por carta: "Fora da sua Via, o limite é a camada III (Maestria inicial), a mais
  funda que você acendeu na sua." Sem técnica própria acesa: "Fora da sua Via, só depois de acender uma técnica dela."

## Divergência do plano (para o corpo do PR)

- "Deduplicar o motivo": o campo `motivo` do nó travado é igual a `faltas[0].texto` em 134 nós, mas é contrato testado
  (`tests/test_arvore_tela.py:133`, motivo = o que `aprender_no` diria) e a carta não o exibe para nó travado (o
  `arvore.js` só mostra `motivo` em suspenso/concedida). Na tela o motivo já aparece uma vez, na lista "O que falta".
  Por isso a dedupe aqui é de composição (um helper da camada na frase) e de tamanho (frase curta), sem mexer no contrato.

## Passos

- [ ] 1. Documento da fase (este arquivo).
- [ ] 2. ARV3 atributo pelo rótulo + ARV4 camada na frase (`app/arvore.py`).
- [ ] 3. ARV3 tipo de dano pelo rótulo (`app/techniques.py`).
- [ ] 4. Teste de API: nenhum `faltas[].texto`/`motivo`/`efeito` da Árvore e das técnicas com id cru ou travessão de camada.
- [ ] 5. Ajustar testes antigos que citavam o texto velho (sem enfraquecer).
- [ ] 6. Verificação local: testes focados, ruff, catraca. Mapa do que falta marcado. RESUMO.md.

## Checkpoint

Passo 1 feito. Próximo: passo 2.
