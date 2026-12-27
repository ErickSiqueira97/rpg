# Cartão 150, caso 4 — ação nova com oferta aberta não concede ações extras

Branch `conta3/cartao150-caso4-oferta` (Conta 3), base `b1a51055` (main de 27/12). Checkpoint vivo: o passo marcado
`[x]` está feito e commitado.

## O defeito (trio QA, 26/12)

Com uma **oferta de ação aberta** (a pergunta "✨ Usar Inspiração?" do motor, `app/engine/oferta_inspiracao.py`),
lançar uma **ação nova** por cima concede ações extras: a economia de ações do turno vaza.

## Hipótese da leitura do código (a confirmar na reprodução)

- A oferta é a única "oferta de ação" do motor. Na **missão solo** e na **mesa em grupo**, cada mensagem é uma rodada
  inteira e a oferta aparece depois da vez do inimigo: a ação nova é a rodada seguinte de verdade (Ação, Bônus e
  Reação voltam por direito, o inimigo age de novo). Ali a ação nova é legítima.
- No **duelo**, a oferta segura a vez com quem rolou (`pvp._proxima_vez`: "a resolução ainda não fechou"). Um texto
  que não é resposta cai no turno normal: `resolve_action` deixa a oferta caducar e resolve a ação nova como rodada
  completa (`resolve._abrir_rodada` → `turno.zerar`: Ação, Bônus e Reação voltam), e só então a vez passa. Na mesma
  vez o duelista age duas vezes. Se a ação nova também falhar, a Inspiração (não gasta) reabre a oferta, a vez fica de
  novo e o ciclo se repete: ações sem limite enquanto errar. O `pvp._semente_do_turno` ganhou um sufixo "caduca" na
  Fase 2 justamente para essa ação nova rolar um d20 diferente — o atalho que deixou o vazamento passar.

## Plano

1. Reproduzir pela API (duelo, e conferir solo e grupo): medir Ação/Bônus/Reação/movimento e de quem é a vez antes e
   depois da ação nova com a oferta aberta.
2. Corrigir na causa, pela régua que já está escrita na Fase 2 ("qualquer outra ação faz a oferta caducar: a rolagem
   fica marcada como recusada"): no duelo, caducar é recusar, e a recusa **fecha a ação original** — a vez passa ao
   oponente. A ação nova não sai (não é mais a vez de quem a escreveu), sem árbitro, sem narrador, sem turno do dia e
   sem recurso novo. A linha do motor diz que a oferta caducou e que a ação fica para a próxima vez.
3. Testes: caso 4 (ataque por cima da oferta) e vizinhos — técnica, teste de perícia, ação bônus (poção), movimento,
   fuga; oferta recusada; oferta aceita; solo e grupo seguem com a ação nova valendo como rodada nova.

## Checkpoint

- [ ] 0. Documento da fase e PR em draft.
- [ ] 1. Reprodução registrada (o que vaza, medido).
- [ ] 2. Correção na causa.
- [ ] 3. Testes do caso 4 e vizinhos.
- [ ] 4. Gates: focados + vizinhança do combate, `ruff check`, `python scripts/catraca.py`.
- [ ] 5. Entrega: corpo do PR e op na fila.
