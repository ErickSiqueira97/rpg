# Arquitetura: o caminho de um turno

Um processo Python (FastAPI + uvicorn), um arquivo SQLite e um front sem build em `static/`. Este documento segue
um turno de saga, do clique em "Agir" até o texto aparecer, com o arquivo de cada passo.

## Visão geral

```
navegador (static/app.js, static/acao.js)
   │  POST /api/sagas/{id}/turno   (corpo: texto da ação; resposta em text/event-stream)
   ▼
rota  ──────────────── app/factory.py  → narrator.play(...)
   ▼
narrador ───────────── app/narrator.py  (Narrator.play → Narrator._turno)
   │   1. conferências     saga, ficha, herói caído, missão encerrada, texto vazio ou longo
   │   2. moderação        app/moderation.py (entrada)
   │   3. limite do dia    app/limite_ia.py (turnos com narrador por jogador)
   │   4. árbitro (IA)     transforma o texto numa intenção em JSON (ataque, teste, técnica...)
   │   5. motor            app/engine/resolve.py: resolve_action(...) com os dados de app/engine/rng.py
   │   6. narração (IA)    conta o que o motor decidiu; o texto vem aos pedaços (streaming)
   │   7. moderação        app/moderation.py (saída)
   │   8. banco            app/db.py: save_roll e save_turn, numa transação
   ▼
IA ─────────────────── app/llm.py + app/fila_provedores.py
                       fila de slots provedor:modelo, pausas por cota, orçamento de tempo do turno;
                       sem resposta a tempo: narração de reserva montada do resultado dos dados
```

## Os passos

1. **Rota** (`app/factory.py`, `POST /api/sagas/{saga_id}/turno`). Confere o login, chama `narrator.play` e devolve
   cada `GameEvent` como evento SSE. Com `Accept: application/json`, junta tudo numa resposta só.
2. **Conferências** (`Narrator.play`, `app/narrator.py`). Um turno em voo por jogador (`_busy`). Carrega a memória
   da saga e a ficha; recusa se o herói caiu, se a missão acabou ou se o texto está vazio ou passa de 1.500
   caracteres. "Encerrar a missão agora" fecha sem IA (`app/desfecho.py`).
3. **Moderação da entrada** (`app/moderation.py`). Bloqueia o que não pode entrar, antes de gastar IA.
4. **Limite do dia** (`app/limite_ia.py`). Turnos com narrador por jogador por dia (`NARRADOR_TURNOS_IA_DIA`).
   Admin e conta de teste ficam fora. O Pro ativo usa `NARRADOR_TURNOS_IA_DIA_PRO` (padrão 0 = sem teto).
5. **Árbitro** (`Narrator._turno`). A IA lê o texto e devolve a intenção em JSON. Com
   `NARRADOR_CHAMADA_UNICA=1`, árbitro e narração saem de uma chamada só. Sem IA, a intenção sai de regras simples
   sobre o texto (DECISOES.md, v99).
6. **Motor** (`app/engine/resolve.py`, `resolve_action`). Aplica as regras (SRD 5.2): testes, ataques, dano,
   técnicas, condições, inimigos. Os dados vêm de `app/engine/rng.py`: a semente é o ponto da saga
   (`state_seed`), misturada com `RPG_SEMENTE_SEGREDO`, então reescrever a ação não rerrola. Tudo que foi rolado é
   anotado para a mesa de dados (`registrar_dados`).
7. **Narração** (`app/llm.py`). O pacote de contexto tem o prompt fixo, o resumo vivo, a ficha, o mundo, as últimas
   mensagens e o resultado do motor. A fila (`app/fila_provedores.py`) escolhe o slot com folga e pula para o
   próximo em 429, 503, timeout ou JSON inválido. Esgotado o orçamento (`NARRADOR_ORCAMENTO_SEGUNDOS`), o turno
   fecha com a narração de reserva, que conta o resultado dos dados sem IA.
8. **Moderação da saída** e **banco** (`app/db.py`). `save_roll` guarda os dados do turno; `save_turn` grava a
   mensagem, o mundo, o resumo e as recompensas (`app/wallet.py`) numa transação.

## Onde mora o resto

| Assunto | Arquivos |
| --- | --- |
| Campanha em grupo (vários jogadores na mesma mesa) | `app/grupo.py`, `app/grupo_*.py`, `static/grupo.js` |
| Duelos | `app/pvp.py`, `app/engine/duel.py`, `static/duelos.js` |
| Diamantes, Pix, cartão e estornos | `app/pagamentos.py`, `app/pagamentos_store.py`, `app/gateway_mercadopago.py`, `docs/pagamentos.md` |
| Painel ADM | `app/admin.py`, `app/admin_pagamentos.py`, `static/admin.js`, `docs/admin.md` |
| Segurança da conta e cabeçalhos | `app/db.py` (senha), `app/seguranca.py`, `app/cabecalhos.py` |
| Mesa de dados 3D | `static/mesa/`, `docs/mesa-de-dados.md` |
