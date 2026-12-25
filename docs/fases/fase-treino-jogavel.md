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
- [x] Tela: "Treinar" abre a mesa do treino na tela do duelo; sai a rota `/api/professor` (`cc61339`).
- [x] Catraca: rotas divididas (`a3bd6bd`).
- [x] Verificação: testes focados + vizinhos, `ruff`, `scripts/catraca.py`, checador de tela nos 3 tamanhos.
- [x] RESUMO (fim deste documento). **Checkpoint: frente pronta para a mesa publicar (sem push, sem PR).**

## Como ficou

### Servidor (`app/treino_patio.py`, `app/rotas_treino.py`)

- **Motor da ranqueada, sem cópia.** O serviço importa de `app/pvp.py` as peças do duelo: `fighter_snapshot`
  (foto da ficha), `seat_world` + `_proxy` (um mundo por assento, o outro lutador como inimigo),
  `_defesa_do_oponente`, `resolve_action` (motor das missões), `_absorver_no_oponente`, `_sincronizar_vidas`,
  `_proxima_vez` (de quem é a vez, com Inspiração e `semRodada` como na ranqueada) e `_ficha_com_inspiracao`.
  Assento 0 = herói; assento 1 = instrutor, jogado pelo servidor. Os mundos levam `pvp: True` e `treino: True`
  (o motor já desliga o Chamado do Poço e o resto que olha essas marcas).
- **Cartas em vez de texto.** `jogada_da_carta`: atacar, atacar com Inspiração, técnica do deck (pelo id, o motor
  acha pelo nome), esconder-se, rerrolar/manter (oferta de Inspiração). A intenção é a que o árbitro daria ao atalho
  do duelo, montada pelo servidor (`parse_intent`), sempre `vantagem: nenhuma`. **Zero LLM, zero `consume_turn`.**
- **Instrutor (P0):** réplica da ficha do herói (mesmo nível, classe, equipamento, PV/CA), sem Inspiração e sem
  consumíveis; na vez dele, ataca com a arma (`vez_do_adversario`, no máximo 3 lances seguidos por segurança).
- **Nome provisório:** `INSTRUTOR_NOME = "Garran"` em `app/treino_patio.py`, com o comentário "NOME PROVISÓRIO —
  aguardando aprovação do Erick". É a única ocorrência; tela, registro e Caderno leem dali.
- **Persistência** no padrão do duelo (`DUEL_SCHEMA`): script `CREATE TABLE IF NOT EXISTS` na abertura do serviço.
  - `treino_sessoes`: `estado` (`ativa`/`pausada`/`encerrada`), `resultado` (`vitoria`/`derrota`/`abandono`/
    `expirada`), vez, rodada, `revisao` (gravação otimista: duas abas não atropelam), `expires_at` e o
    `state_json` (fotos dos dois, mundos, iniciativa, mensagens, última rolagem, reinícios). Índice único parcial:
    uma sessão aberta por jogador.
  - `treino_caderno`: uma linha por sessão encerrada (herói, adversário, resultado, rodadas, reinícios). É a única
    saída do treino.
- **Retomada:** a sessão aberta volta igual por `GET /api/treino` (e `POST /api/treino` com o mesmo herói devolve a
  mesma sessão). Cada lance renova a janela de 24 h; passou, a sessão expira na leitura e vai ao Caderno como
  `expirada`.
- **Pausar/continuar** (`pausada` trava carta e vez do instrutor), **reiniciar** (mesma sessão, mesma foto da ficha
  de quando abriu, iniciativa nova, contador de reinícios; não vai ao Caderno) e **sair** (`abandono`, vai ao
  Caderno). Abrir com outro herói tendo um treino aberto: 409 "saia dele antes".
- Rotas: `GET/POST /api/treino`, `GET /api/treino/caderno`, `GET /api/treino/{id}`, `POST /api/treino/{id}/jogar`
  (`carta`, `tecnica`), `POST /api/treino/{id}/{adversario|pausar|continuar|reiniciar|sair}`.

### Tela (`static/duelo-tela.js`, `static/duelos.js`, `static/app.js`, `static/index.html`, `static/ux.css`)

- "Treinar" (Duelos → Treino) abre a **mesma tela do duelo** em modo treino: placar, aviso de vez, crônica, mesa de
  dados, cartas e resumo da jogada ("Taro: 11 → 6/11 PV"). Nenhum componente visual novo com moldura (regra 10):
  os botões novos usam `botao-contorno`, o Caderno é um `details.regra-curta` com lista simples.
- No treino: sem campo de texto, dica, "Enviar jogada" e Ficha do duelo (`#duelo[data-modo="treino"]`); a carta
  joga direto; depois do seu lance a vez do instrutor roda sozinha (dados com o título "Rolagem de Garran").
  Pausar/Continuar e Reiniciar numa linha própria; "Render-se" vira "Sair do treino" (com confirmação). Enquanto
  um lance roda, cartas e controles ficam desabilitados (nada de toque perdido). A voz do narrador não lê o
  registro do treino (não há narrador).
- O botão diz "Retomar treino" quando há um aberto; o Caderno de Treino (últimas 10) aparece no cartão do Treino.
- Texto da regra ("Nenhum dá XP" + "?"): o Treino é luta de verdade, turno a turno; a Arena segue simulando.

## Provas

`tests/test_treino_patio.py` (13 casos):

1. A entrada não resolve: só a linha da iniciativa, PV cheios dos dois, Caderno vazio.
2. Luta turno a turno até vitória/derrota, com mais de um lance de cada lado e rodada > 1; registro do motor
   ("vs CA"); linha no Caderno com o mesmo resultado e rodadas; carta depois do fim é recusada.
3. Fora da vez e carta desconhecida: recusadas.
4. **Sessão completa:** todas as tabelas fora de `treino_*` idênticas, linha a linha (ficha, mochila com a poção,
   atributos, carteira, liga, XP, cota); herói com arma equipada, poção e Inspiração.
5. **Abandono no meio:** idem, e o Caderno ganha `abandono`.
6. Técnica (grimorista, deck da Via `grimorio`): o PE cai só na cópia; banco igual.
7. Pausar trava carta e vez do instrutor; continuar destrava; nada fora do treino muda.
8. Reiniciar: mesma sessão, rodada 1, PV/PE cheios, crônica do zero, `reinicios = 1`, nada no Caderno.
9. Outro herói com treino aberto: 409; o mesmo herói retoma; depois de sair, abre.
10. **Retomada:** outro `Store` no mesmo banco (servidor reiniciado) devolve a sessão igual (vez, rodada, mensagens,
    lutadores, última rolagem) e ela continua.
11. Expira em 24 h sem lance (no segundo exato), vai ao Caderno como `expirada`.
12. Dado sem ajuste: a intenção das cartas é sempre `vantagem: nenhuma`.
13. **Pelas rotas (HTTP):** `consume_turn` e `narrator._gather` trocados por funções que falham — a luta inteira
    passa sem tocar neles; `/api/eu` e `/api/personagens/{id}` iguais antes e depois; banco fora do treino igual;
    sessão alheia 404; reiniciar sessão encerrada 409.

`tests/test_api.py`: o teste do antigo `/api/professor` virou o da Arena (mesmas conferências do registro simulado,
`xp == 0`) mais a prova de que `/api/professor` não existe mais (404/405).

`scripts/ux/checar-treino.mjs` (servidor fake local), **360×640, 412×892 e 1366×768: tudo OK** — abre sem golpe,
só cartas, Pausar/Reiniciar/Sair à vista, pausa some com as cartas, carta → lance do instrutor, reiniciar zera a
crônica, luta até o fim só com cartas, fim fala do Caderno, Caderno lista a sessão primeiro, sem rolagem
horizontal. Capturas em `/tmp/rpg-treino-ux/capturas/treino-<tamanho>-{abertura,lance,pausado,fim,caderno}.png`.

## Resultados

- `pytest tests/test_treino_patio.py`: 13 verdes.
- Vizinhança (SQLite, `-n 8`): todos os testes que leem `index.html`/`ux.css`/`app.js`/`duelo-tela.js`/
  `duelos.js` ou falam de `/api/professor`/`/api/arena` (~100 arquivos: CSP, pins, peso do front, voz, UX), mais
  duelo, duelos, liga do duelo, fase 1d do duelo, salvaguarda do treino e motor da Torre: **1260 verdes, 3 pulados**.
- `ruff check app tests`: limpo. `python scripts/catraca.py`: exit 0 (54 funções acima de 12, nenhuma nova; mypy do
  motor 0).
- Suíte completa não rodada local (o veredito é do CI). PostgreSQL não rodado local: as tabelas seguem o caminho do
  `DUEL_SCHEMA` (mesmo `executescript`, `INSERT OR IGNORE` e `ORDER BY ... rowid` que o duelo já usa no PG); o job
  PG do CI cobre.

## Decisões e divergências (para o corpo do PR)

1. **Instrutor = réplica da ficha do herói** (o antigo "Espelho", com o nome provisório). O desenho pede um
   instrutor com identidade própria; montar uma ficha nova pediria balanceamento novo e decisão do Erick. A réplica
   é justa por construção e usa só o motor. Trocar por uma ficha própria é um ponto (`foto_do_instrutor`).
2. **O instrutor só ataca com a arma.** Decisões melhores são as "3 dificuldades" do lote futuro.
3. **Sem consumíveis no treino** (a mochila do treino entra vazia). O duelo leva cópias dos consumíveis; o brief diz
   "sem consumo de itens", e a leitura conservadora é nem oferecer.
4. **Sem campo de texto no treino.** A ranqueada aceita texto livre porque o árbitro (IA) interpreta; o treino não
   pode gastar IA, então joga só por cartas (as mesmas ideias dos atalhos do duelo).
5. **Saiu a rota `/api/professor`** (luta inteira resolvida na entrada, o item 11). O teste dela em `test_api.py`
   foi convertido para a Arena + "a rota não existe mais", sem perder as conferências do registro. A Arena
   (simulação de balanceamento, níveis 5/11/17) ficou como estava; os chips Nível/Dificuldade/Oponente do cartão
   agora só valem para ela (ver "pontos para a mesa").
6. **Derrota se o herói cai, mesmo que o instrutor caia junto** (mesma regra da Torre, PR 03).
7. **A 1ª leitura do Store completa a ficha nova** (`chamadoSemente`) e grava — é do Store com qualquer leitor
   (mesmo ponto 8 da Torre). Nos testes a foto do banco é tirada depois dessa leitura.
8. **Pins respeitados, não enfraquecidos:** a linha do "Render-se" (`test_ux5_visual`) e a condição da voz
   (`test_voz_narrador`) ficaram como eram; Pausar/Reiniciar entraram numa linha própria e o filtro do treino dentro
   do `if`.
9. `scripts/ux/checar-sobras.mjs`: a regex do texto do Treino mudou de "escolher" para "turno a turno" (o texto
   novo descreve o Treino jogável).
10. `docs/mapa-do-que-falta.md` não tem item do Treino jogável: não há `[x]` para marcar.
11. O `RESUMO.md` da raiz é de outra frente (rastreado): não foi tocado; o resumo desta está abaixo.

## Pontos para a mesa / lotes futuros

- Os chips Nível/Dificuldade/Oponente do cartão do Treino só alimentam a Arena agora. Reorganizar o cartão (chips
  junto da Arena, ou escolha de adversário/dificuldade do Pátio) é do lote das dificuldades/adversários.
- O motor escreve "escreva “uso minha inspiração”" na linha da Inspiração; no treino isso é a carta "Rerrolar com
  Inspiração". Resolvido na exibição do treino (`textoDoTreino`, `static/duelo-tela.js`); o texto do
  motor compartilhado não mudou.
- Lotes futuros (não entram no P0): os outros adversários (muralha, impetuoso, controle, adaptativo) e os nomes
  definitivos; as 3 dificuldades; o cronômetro opcional; as ajudas contextuais; o relatório de desempenho.

## RESUMO

- **Feito:** o Treino virou o Pátio de Treinamento jogável, turno a turno, no motor da ranqueada (peças do
  `app/pvp.py` reusadas), contra o instrutor (nome provisório numa constante). Cartas no lugar de texto (zero IA,
  zero cota), ficha em cópia (nada permanente muda), pausa/reinício/saída sem custo, sessão retomável por 24 h e o
  Caderno de Treino como única saída. A rota que resolvia a luta na entrada saiu.
- **Arquivos:** novos `app/treino_patio.py`, `app/rotas_treino.py`, `tests/test_treino_patio.py`,
  `scripts/ux/checar-treino.mjs`, este documento; alterados `app/factory.py`, `app/rotas_mesa.py`,
  `app/rotas_comum.py`, `static/duelo-tela.js`, `static/duelos.js`, `static/app.js`, `static/index.html`,
  `static/ux.css`, `tests/test_api.py`, `scripts/ux/checar-sobras.mjs`.
- **Testes:** 13 novos verdes; vizinhança 1260 verdes/3 pulados; ruff limpo; catraca exit 0; checador de tela OK em
  360×640, 412×892 e 1366×768.
- **Fora do P0:** adversários restantes, dificuldades, cronômetro, ajudas, relatório.
- **Bloqueios:** nenhum. PG não rodado local (CI cobre). Sem push e sem PR, como pedido.
