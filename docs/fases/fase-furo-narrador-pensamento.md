# Furo do narrador: o raciocínio interno nunca chega ao jogador

Origem: feedback de jogador real (Tizatto, herói "Invocador de Sombras", 21/12 17:29, print do WhatsApp mandado ao Erick).
Prioridade máxima, fura a fila. Branch `caju/furo-narrador-pensamento`, a partir da main `2a14344`.

## O incidente

Cena Portão de Fora, NPC "escrivã que apaga os nomes de quem desfiou" (Livro dos Anos), jogada = ameaça à escrivã. A
tela mostrou, em ordem: "Sua jogada" + a fala do jogador; um bloco `<pensamento>` inteiro com jargão do motor
(RESULTADO_TRAVADO, "desconfiado", "fazer_perguntas", "Nome do protagonista: ..."); e "Narrativa: A ameaça cai na
penumbra. A esc..." cortado.

## Diagnóstico (confirmado por leitura do código)

- **O raciocínio veio dentro do `content`**: `chunk_text` (`app/llm_respostas.py:30`) lê só `delta.content`;
  `message_text` (`:103`) lê só `message.content` (string ou lista de `text`). Nenhum campo `reasoning`/
  `reasoning_content`/`thinking` é concatenado. Logo o `<pensamento>` estava no próprio texto do modelo — provedor/modelo
  do pool que escreve o raciocínio como tag quando o thinking não vem separado (configs em `app/llm_gateway.py:750-760`).
- **`parse_narration` (`app/story.py`)**: sem `<narrativa>` bem formada, a narrativa era `_sem_metadados(raw)` — o texto
  cru quase inteiro. `_sem_metadados` só corta no `<estado` e tira `<narrativa>` soltas: o bloco de raciocínio passava.
- **`NarrativeExtractor`**: no modo "seek", com mais de 240 caracteres sem "<narr" virava "narr" e transmitia o buffer
  como prosa — o raciocínio ia ao vivo para a tela.
- **`_usable_prose` (`app/llm_respostas.py:286`)**: só confere narrativa não vazia; o texto contaminado "passava", e a
  maquinaria de nova tentativa/reserva nunca era acionada.
- Funil já existente para narrativa vazia (não precisa de fio novo): `_usable` falso → `RespostaRuim("sem prosa")` →
  próximo provedor (com `Piece(reset=True)`, que apaga o rascunho da tela) → sem nenhum bom, `NarratorUnavailable`
  (`EMPTY_SCENE`) → `Narrator` fecha com a narração de reserva se os dados rolaram, ou erro amigável sem gravar
  (`app/narrator.py:740-761`, que também reprova `parsed.narrative` vazia). Grupo (`grupo_narracao.py`) e PvP (`pvp.py`)
  passam pelo mesmo `parse_narration`.

### Divergência do diagnóstico da mesa

- **"Sua jogada" não veio do modelo**: é o rótulo da bolha do próprio jogador na tela (`static/app.js:5245`,
  `rotulo.textContent = "Sua jogada"`), que no print aparece colado ao texto da jogada. A parte que vazou é o
  `<pensamento>` e o "Narrativa:". Mesmo assim o parse tira, por defesa, uma primeira linha que comece com "Sua jogada"
  (eco da jogada), como pedido.

## Critério da limpeza (o desenho)

Tags de raciocínio: `pensamento`, `think`, `thinking`, `raciocinio`/`raciocínio`, `reflexao`/`reflexão`
(maiúsculas/minúsculas, atravessando linhas).

1. Bloco fechado `<tag>...</tag>`: sai inteiro.
2. Fechamento órfão `</tag>` (a abertura ficou no prompt, padrão de modelos "R1"): tudo do início até ele sai.
3. Abertura NÃO fechada: tudo dela em diante é raciocínio, **até** o primeiro terminador de prosa depois dela — o rótulo
   "Narrativa:" no começo de uma linha ou a tag `<narrativa>`. Sem terminador, corta até o fim (narrativa vazia → nova
   tentativa/reserva). Foi exatamente o caso do incidente: `<pensamento>` sem fechar e a prosa depois de "Narrativa:".
4. Na prosa limpa: some o rótulo "Narrativa:" do começo e uma primeira linha que comece com "Sua jogada".
5. **Guarda de contaminação**: se a narrativa final ainda tiver `<pensamento`, `<think`, `<thinking`, `<raciocinio`,
   `<reflexao` (abertura ou fechamento), `<estado`, `<narrativa` ou `RESULTADO_TRAVADO`, ela é inutilizável:
   `narrative = ""` → `_usable_prose` reprova → o funil acima assume. Nunca entra texto contaminado "só um pouco".
6. Streaming: enquanto procura `<narrativa>`, bloco fechado é descartado (com o preâmbulo antes dele); bloco aberto
   segura o buffer (sem o atalho dos 240 caracteres) até um terminador — `</tag>` (volta a procurar), "Narrativa:" ou
   `<narrativa>` (começa a prosa depois dele). Stream que termina dentro do raciocínio não emite nada dele. Na prosa,
   uma abertura de raciocínio encerra a transmissão (como o `<estado>` do bug 9); o texto gravado sai do parse.

## Checkpoint vivo

- [x] Diagnóstico confirmado e documentado (este arquivo); PR aberto.
- [x] `app/story.py`: limpeza do raciocínio (`sem_raciocinio`) + guarda (`contaminada`) no `parse_narration`.
- [x] `app/story.py`: `NarrativeExtractor` sem raciocínio ao vivo.
- [x] Testes de regressão com o raw do incidente (`tests/test_furo_narrador_pensamento.py`): 25 casos verdes + bug 9, bug 22 e `test_story` verdes.
- [x] Verificação local (pytest focado + vizinhança, ruff, catraca).
- [x] Fila de publicação registrada (op merge-350-furo-narrador, aguardando CI; PR #350).

## Placar da verificação local

- Regressão do incidente (`tests/test_furo_narrador_pensamento.py`) + `tests/test_story.py`: 32 verdes
  (re-rodados depois do ajuste da catraca, sem mudança de comportamento).
- Focado + vizinhança, lote 1 (furo, story, narrador_v99, grupo_narrador_reserva, llm,
  ajustes_narrador): **89 passed**.
- Focado + vizinhança, lote 2 (grupo, metricas_narracao, fase1d_narracao_duelo, narrador_testes,
  grupo_limite_ia): **49 passed**.
- `ruff check app` (0.16.9): All checks passed.
- `python scripts/catraca.py`: exit 0. No primeiro passe, `NarrativeExtractor.push` bateu 16 de
  complexidade (novo; teto 12) por causa dos ramos do raciocínio; a mesa extraiu dois métodos
  (`_seek_raciocinio` e `_empurrar_prosa`), sem mudar o comportamento, e o `--gravar` travou o ganho
  em `docs/catraca.json` (push saiu da lista de funções acima de 12). mypy no motor: 0 erros.
