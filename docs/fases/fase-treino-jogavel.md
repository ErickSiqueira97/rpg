# Treino jogável — Pátio de Treinamento, lote P0 (`app/treino_patio.py`)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/treino-jogavel`, base main `8985fb5`.
Conta 2. Sem push e sem PR: a mesa (Caju) revisa e publica.

## Fontes

- Item 11 do testador Samuel: o Treino entregava a batalha inteira já resolvida, sem o jogador jogar.
- Desenho aprovado: Missão 16 do Astra (`missao16-astra-treino.md`, na raiz da orquestração). Ordem do desenho:
  P0 = motor jogável + mesa + pausa/reinício; o instrutor basta no 1º lote.

## Escopo do P0 (só isto)

1. Entrar no Treino abre uma batalha **turno a turno** no motor da ranqueada. Nada de resultado na entrada.
2. Mesa de treino no mesmo padrão do duelo: placar, cartas de ação, vez do jogador × vez do adversário, resumo.
3. Pausar, reiniciar e sair a qualquer momento, sem custo e sem efeito permanente.
4. Um adversário: o instrutor do pátio, com nome **provisório** numa constante única.

## Plano

1. Mapa do motor da ranqueada (`app/pvp.py`): assentos 0/1, `seat_world`, `_proxy`, `resolve_action`,
   `_sincronizar_vidas`, `_proxima_vez`, `state_json` com os mundos, mensagens do duelo. O Treino reusa essas
   peças (importadas, sem cópia) com a ficha do herói numa foto (`fighter_snapshot`).
2. Sem IA: a ranqueada pede a intenção ao árbitro (LLM) e a cena ao narrador. O Treino joga por **cartas** (atacar,
   técnica do deck, esconder-se, Inspiração), cada uma com a intenção montada pelo servidor, e o registro é o do
   motor (as linhas da rolagem). Zero chamada de LLM, zero `consume_turn`.
3. `app/treino_patio.py`: `TreinoService` com tabelas próprias (`treino_sessoes`, `treino_caderno`), criadas no
   mesmo padrão do `DUEL_SCHEMA` (script `CREATE TABLE IF NOT EXISTS` na abertura do serviço).
4. Rotas `/api/treino/...`: abrir/retomar, ver, jogar carta, vez do instrutor, pausar, continuar, reiniciar, sair,
   caderno.
5. Tela: o botão "Treinar" abre a mesa do treino (reusa o layout e o placar da tela do duelo).
6. Testes: luta turno a turno até o fim; ficha persistida byte a byte; pausa/reinício/saída; retomada; nenhuma
   rota dá XP/Fragmento/Respeito/moeda nem gasta item ou turno de IA.

## Andamento

- [x] Leitura: brief, ponteiro da Missão 16, CLAUDE.local, `pvp.py` (DuelService), `torre_motor.py`, tela do
  duelo (`static/duelo-tela.js`), rota antiga do treino (`rotas_comum._treino`).
- [x] Serviço `app/treino_patio.py` + tabelas (`9addd1c`).
- [x] Rotas `app/rotas_treino.py`, ligadas na factory (`41cb4e4`).
- [x] Testes `tests/test_treino_patio.py`: 13 verdes (`41cb4e4`).
- [ ] Tela: "Treinar" abre a mesa do treino; tira a rota antiga `/api/professor` (luta resolvida na entrada).
- [ ] Verificação: testes focados + vizinhos, `ruff`, `scripts/catraca.py`.
- [ ] RESUMO.

## Fica para os lotes futuros (não entra no P0)

- Os outros adversários do desenho (muralha, impetuoso, controle, adaptativo) e os nomes definitivos.
- As 3 dificuldades (qualidade das decisões do adversário).
- Cronômetro opcional (ritmo da ranqueada).
- Ajudas contextuais que somem para o veterano.
- Relatório de desempenho com dados da luta.
