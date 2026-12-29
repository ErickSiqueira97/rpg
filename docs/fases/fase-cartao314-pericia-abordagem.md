# Cartão 314 — a perícia nasce da abordagem declarada

Frente da Conta 2, branch `caju/cartao314-pericia-abordagem`, base `ssh/main` 8dc95f70 (29/12). Bloqueador de
lançamento do playtest geral do Quati (D4): a conversão de perícia ignora a abordagem do jogador.

## Diagnóstico (passo 1, feito)

A conversão fica em `app/engine/intencao.py::teste_da_acao` (chamada por `corrigir`, dentro de
`acao_fontes._sanity_intent`). Ela só conhece duas famílias de ação, **busca** (Investigação/Percepção) e
**conversa** (Persuasão/Intimidação/Enganação/Atuação). A perícia do árbitro só era questionada se fosse dessas
famílias e o texto não as declarasse. Resultado, com o mesmo obstáculo (o portão da muralha) e o árbitro dando
uma perícia qualquer:

| abordagem declarada | árbitro diz | rolava |
|---|---|---|
| "examino com cuidado as dobradiças do portão" | Atletismo / Furtividade / Acrobacia | a do árbitro |
| "escalo o muro ao lado do portão", "forço o portão com o ombro" | Investigação / Persuasão / Furtividade | a do árbitro |
| "convenço o guarda a abrir o portão" | Atletismo / Furtividade / Acrobacia | a do árbitro |
| "me esgueiro pelas sombras até o portão" | qualquer uma | a do árbitro |

Causa: esforço físico (escalar, forçar, arrombar, saltar) e passar sem ser visto (esgueirar-se) não eram
famílias, então nem a perícia do árbitro era conferida contra elas, nem a abordagem virava perícia. E
"me esgueiro" não estava nas palavras de furtividade.

## Plano

- [x] P1 — PR em draft com este documento.
- [ ] P2 — famílias novas **corpo** (Atletismo/Acrobacia) e **furtiva** (Furtividade) na régua do 280;
  "me esgueiro" vira furtividade. Ataque (cartão 315) fica de fora: `acao_declarada`/`sem_ataque` não mudam.
- [ ] P3 — testes: mesmo obstáculo × abordagens × árbitros tortos; contra-provas (árbitro da mesma família fica,
  texto sem abordagem segue o árbitro); vermelho na base.
- [ ] P4 — prova jogada por `resolve_action`/API: a perícia rolada é a da abordagem.
- [ ] P5 — gates (`ruff check`, `scripts/catraca.py`, vizinhança) e resultado.

## Limites nomeados

- Dentro de uma família vale o árbitro (Atletismo × Acrobacia, Investigação × Percepção), como no 280.
- Perícia do árbitro sem família (Medicina, Sobrevivência, Intuição, Prestidigitação...) fica: é refinamento.
- Texto com duas abordagens segue a regra da casa: se a do árbitro está entre elas, vale a dele.
