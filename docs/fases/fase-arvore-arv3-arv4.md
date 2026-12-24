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

- [x] 1. Documento da fase (este arquivo). `8efd75f9`
- [x] 2. ARV3 atributo pelo rótulo + ARV4 camada na frase (`app/arvore.py`). `9df454c3`
- [x] 3. ARV3 tipo de dano pelo rótulo (`app/techniques.py`). Adjetivo sem "de" (dano cortante, dano elétrico),
      substantivo com "de" (dano de fogo, de trovão, de ácido). `9df454c3`
- [x] 4. Teste de API `tests/test_arvore_textos_sem_id.py` (6 testes): régua morde o texto velho; todo portão de todo nó
      em 4 Vias; os 26 efeitos gerados; motivo de outra Via curto; GET Árvore + GET técnicas + recusa do aprender. `e0b9512d`
- [x] 5. Testes velhos: `test_arvore_tela.py:392` passa a conferir a frase inteira (mais forte que o `startswith`);
      fixture do `tests/js/tecnicas-hub.test.mjs` no formato novo (13/13 verdes). `e0b9512d`
- [x] 6. Verificação local: ruff ok, catraca ok, testes novos 6/6, vizinhança (16 arquivos) verde depois de apertar
      3 testes do `test_arvore_pr3.py` para a frase nova inteira (`84085234`). Mapa marcado. RESUMO.md escrito.

## Checkpoint

Frente concluída localmente. Falta só a mesa publicar (push + PR) e o CI 16/16.
