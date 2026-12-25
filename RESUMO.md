# RESUMO — Bambu A3: PE dos botões genéricos de técnica (cartão 114)

Branch local `caju/bambu-pe-botoes-genericos` (worktree `rpg-f3-conta2-ux`, conta 2), base `8ec38442` (main).
**Sem push, sem PR, sem merge**: a mesa revisa, publica e faz o playtest. Checkpoint: `docs/fases/fase-bambu-a3-pe-botoes.md`.

Commits:
- `3a2e8e97` testes que reproduzem o defeito (falham sem a correção);
- `5110cb89` a correção (`app/engine/acao_fontes.py`);
- o commit seguinte: este RESUMO e o checkpoint da fase.

## O fio, do botão ao PE

1. **Tela** (`static/app.js:6304-6331`): na luta, o botão de técnica é "Usar técnica" ou "Técnica de <Via>". Ele
   **não cita técnica nenhuma pelo nome**: envia `{ texto: "Uso uma técnica contra o Rato." }` (o texto vem do
   servidor, `app/engine/combate_vivo.py:259`, `opcoes_de_combate`) ou `"Uso uma técnica de Aura contra o Rato."`
   (ramo sem `opcoesCombate`, `static/app.js:6330`). A técnica nomeada do painel Técnicas escreve
   `"Uso Impacto Concentrado contra o Rato."` (`static/tela-jogo.js:29`).
2. **Servidor**: o árbitro (IA, `app/narrator.py` `ARBITER_PROMPT`) classifica o texto em `tipo` (ataque, técnica,
   perícia, salvaguarda, nenhum). Para "uso uma técnica contra o Rato", em plena luta, ele não tem regra que mande
   dizer `tecnica`: ataque, perícia ou técnica saem conforme o dia.
3. **Sanidade da intenção** (`app/engine/resolve.py:571-573` → `_force_risky` → `_sanity_intent`).
4. **Ação principal** (`app/engine/resolve.py` `_acao_principal`): só `tipo == "tecnica"` chega a
   `acao_tecnicas._technique`, que escolhe a técnica do deck (`techniques.escolher`), confere bloqueios, **cobra o PE**
   (`_pagar_tecnica`) e **rola o efeito**. Qualquer outro tipo nunca passa por ali.

## Causa raiz

`app/engine/acao_fontes.py`, `_sanity_intent` (antes da correção, linhas 32-49):

- linha 32: árbitro disse **ataque** e o texto não tem verbo de ataque (`ATTACK_WORDS`: ataco, golpeio...) →
  a intenção vira `nenhum` (`corrigido: ataque_sem_pedido`). "Uso uma técnica contra o Rato" não tem verbo de ataque.
- linha 48: a intenção só é **promovida a técnica** quando o texto **cita uma técnica do deck pelo nome** (`cita_deck`).
  O botão genérico não cita: nunca é promovido.

Resultado: com o árbitro dizendo ataque, a ação cai em `_sem_teste` — "⏳ Sua vez passou sem ataque nem teste", o
inimigo age, **PE intacto e nenhum dano**. Com o árbitro dizendo perícia ou salvaguarda, vira um teste comum
(Investigação, Resistência), também sem PE e sem efeito de técnica. A técnica nomeada escapava porque `cita_deck`
a promovia de qualquer um desses tipos — é exatamente onde os dois caminhos se separam.

Reproduzido antes da correção (herói Kong de `tests/test_bug05_tecnicas.py`, 6 PE, Rato 60 PV, mesmo seed):

| texto | árbitro | PE depois | Rato | o que saiu |
|---|---|---|---|---|
| Uso uma técnica contra o Rato. | ataque | 6 | 60 | "Sua vez passou sem ataque nem teste" |
| Uso uma técnica contra o Rato. | perícia | 6 | 60 | teste de Investigação |
| Uso uma técnica contra o Rato. | salvaguarda | 6 | 60 | Resistência de Essência |
| Uso uma técnica contra o Rato. | nenhum / técnica | 4 | 48 | ✨ Impacto Concentrado, -2 PE |
| Uso Impacto Concentrado contra o Rato. | qualquer um | 4 | 48 | ✨ Impacto Concentrado, -2 PE |

**"Não cobra" e "não aplica" são um defeito só, não dois**: o PE é cobrado dentro de `_technique`, logo antes do
efeito. A ação genérica nunca entra em `_technique`, então as duas metades somem juntas. Quando entra (árbitro dizendo
`tecnica` ou `nenhum` → `_force_risky` força técnica), cobra e fere normalmente — daí o defeito parecer intermitente.

Evidência de que é o mesmo defeito, já visto antes: `static/duelo-tela.js:378` (Fase 1d) — "antes era 'uso uma
técnica', sem nome, e o árbitro lia um teste qualquer". O duelo foi contornado **só na tela** (um atalho por técnica
nomeada); a missão manteve o texto genérico e o motor seguiu sem entender o pedido.

## A correção (e por que é a causa, não sintoma)

`app/engine/acao_fontes.py`: nova regra `PEDIDO_DE_TECNICA` — verbo de uso (uso, lanço, conjuro, solto, aplico,
canalizo) com "técnica", "magia" ou "feitiço" de objeto. Em `_sanity_intent`, o pedido de técnica sem nome passa a
valer como a técnica citada pelo nome: `pede_tecnica = cita_deck or PEDIDO_DE_TECNICA`, e é ele que promove a
intenção a técnica (dos mesmos tipos de antes: nenhum, ataque, perícia, atributo, salvaguarda).

É a causa porque o texto do jogador já pedia a técnica e a sanidade — cuja regra declarada é "o texto do jogador
manda, não o palpite do árbitro" — não lia esse pedido. A correção não mexe na cobrança, no efeito nem no botão: com a
intenção certa, a ação entra no mesmo `_technique` da técnica nomeada e herda a cobrança, os bloqueios (PE
insuficiente, teto de PE por turno, uma técnica de círculo por turno) e o efeito. Vale para todo texto equivalente
digitado à mão, para a missão solo, a saga, a mesa em grupo e o duelo (todos passam por `resolve_action`).

Fica de fora de propósito: a técnica nomeada (sem mudança — `cita_deck` segue igual, `TECNICA_JA_ATIVA` segue só para
a nomeada), "observo a técnica do Rato" (segue Investigação), "falo da técnica dela" (segue social), poção de cura.

## Provas

- `tests/test_bambu_a3_tecnica_generica.py`, 26 casos:
  - botão genérico (texto tirado de `opcoes_de_combate`) cobra 2 PE e fere, com o árbitro em ataque, perícia,
    salvaguarda, nenhum e técnica;
  - o mesmo para "Técnica de <Via>" ("Uso uma técnica de Aura contra o Rato.");
  - técnica nomeada segue cobrando e ferindo nos 5 tipos (sem regressão);
  - PE insuficiente (1 PE, o botão ainda é oferecido porque `pe > 0`): genérica e nomeada recusam igual,
    "PE insuficiente (1/2).", nada gasto, Rato intacto, sem rolagem;
  - unidade de `_sanity_intent` e 4 casos negativos (ataque com punhos, observar/falar da técnica, poção).
- **Antes da correção** (`app/engine/acao_fontes.py` de `HEAD~1` copiado por cima, sem `git stash`):
  **9 failed, 17 passed** — exatamente os casos genéricos com árbitro em ataque/perícia/salvaguarda, os 2 de PE
  insuficiente genéricos (ataque/perícia) e a unidade. **Depois: 26 passed.**
- Vizinhança: 98 arquivos de teste (todo teste que usa `resolve_action`, `_sanity_intent`, `acao_fontes`,
  `intencao`, `opcoes_de_combate`, `_technique` ou `escolher`, mais técnicas, magias, Fase 1d e duelos; fora os de
  navegador e PostgreSQL) — **2046 passed** em 2 min 24 s (`pytest -n 6`).
- `ruff check .` — All checks passed. `python scripts/catraca.py` — saída 0 (complexidade 54 funções acima de 12,
  mypy no motor 0 erros; sem função nova acima do teto).
- Suíte completa: só no CI.

Padrão Anti-IA: correção **só de motor**. Nenhum texto de jogador, CSS ou tela mudou. `docs/mapa-do-que-falta.md` não
tem item deste defeito (o A3 vive no plano do Bambu), então não foi marcado.

## Desvios e defeitos vizinhos (só registrados, não corrigidos)

1. **Genérico só escolhe técnica de modo "ataque"** (`app/techniques.py` `escolher`, `quer = {"ataque"}`): um deck
   só com área ou condição recebe "Nenhuma técnica preparada serve para isso" no botão, que o servidor oferece mesmo
   assim (`opcoes_de_combate` só olha `pe > 0`). Os decks iniciais de todas as Vias têm técnica de ataque (conferido),
   então não é a causa do reteste; aparece em deck montado à mão.
2. **Com a Árvore ligada, o genérico escolhe só do deck** (`escolher` usa `deck(sheet)`, não `citaveis`): o nó aceso
   fora do deck não entra na escolha sem nome. É a fatia restante do A18 ("motor sem deck").
3. **O botão é oferecido com PE abaixo do custo** (`pe > 0`): com 1 PE, o toque gasta a mensagem e recebe "PE
   insuficiente (1/2)." O painel Técnicas já desliga o "Usar" nesse caso (`static/tela-jogo.js:85`); o atalho da luta
   não. Não gasta PE nem a ação da rodada (`_gastar_acao` só gasta com rolagem), mas é um toque morto; se ele conta
   no limite de turnos da missão é assunto do A2 (turno cobrado em falha/bloqueio).
4. **O árbitro não tem regra para técnica sem nome** (`ARBITER_PROMPT`): com a correção o motor não depende mais disso;
   registrar só se a mesa quiser o prompt alinhado.
5. `acao_testes._check` quebra com `KeyError` se o árbitro mandar uma perícia fora de `SKILLS` (ex.:
   "arcanismo") — `_parse_intent` já filtra isso no caminho real; só aparece chamando o motor com intenção crua.
