# Cartão 280 — "investigar" não pode virar teste de Vigor

Frente da Conta 3, branch `conta3/cartao-280-investigar`, base `main` b1a51055 (27/12). Achado do trio QA jogando
(família do 213/#615): a ação livre de investigar rolava Vigor. Ação declarada é ação executada.

## Diagnóstico (passo 1, feito)

Reprodução em `resolve_action` fora da luta, com 6 frases reais de investigar ("investigo a estante procurando um
compartimento falso", "examino as pegadas no chão", "procuro por armadilhas na porta", "vasculho a mesa…",
"inspeciono o cadeado", "leio as inscrições…") e 9 saídas plausíveis do árbitro: **42 de 54 rolaram Vigor**.

1. **A perícia do árbitro some na leitura.** O prompt da chamada única (`app/narrador_unico.py::ARBITRO_UNICO`) não
   lista os ids das perícias; a IA escreve `"Investigação"`, `"investigar"` ou `"Intelecto"`. O `parse_intent`
   (`app/engine/resolve.py`) só aceita a grafia exata (`investigacao`, `intelecto`) e zera o resto.
2. **Teste sem perícia nem atributo vira Vigor.** `acao_testes._check` usa `intent.get("atributo") or "vigor"`: o
   teste que perdeu a perícia no passo 1 rola Vigor, com o rótulo "Vigor" na tela.
3. **A ação declarada só vale contra ataque.** `intencao.corrigir` só lê a ação do texto (investigar, observar,
   conversar) quando o árbitro disse ataque ou técnica (cartão 213). Um teste errado e não ofensivo (atributo ou
   salvaguarda de Vigor) passava direto.

## Plano

- [x] P1 — PR em draft com este documento (3cfa05e5, op `push-pr-cartao280-investigar` na fila).
- [x] P2 — leitura tolerante: `parse_intent` usa `intencao.ler_pericia`/`ler_atributo`: acento, maiúscula, forma de
  verbo ("investigar") e os nomes de D&D ("Constituição", "Sabedoria") viram o id do motor.
- [x] P3 — régua da ação declarada (`intencao.teste_da_acao`, chamada por `corrigir`): o teste do árbitro que não
  serve à ação do texto — sem perícia válida (atributo, salvaguarda, perícia vazia) ou com perícia de outra família
  (busca = Investigação/Percepção × conversa = Persuasão/Intimidação/Enganação/Atuação) que a do texto — vira o teste
  da ação declarada; deslocar sem perigo fica sem teste (regra do 213, agora `_deslocar_sem_teste`). Texto com as
  duas famílias ("convenço o guarda a me deixar examinar a carroça") mantém o árbitro. `acao_declarada` passou a ler
  convencer/negociar (Persuasão) e mentir (Enganação).
  Bateria exploratória (`280-tmp/bateria.py`, 6 cenas × 15 frases × 8 saídas do árbitro): todas na família declarada.
- [x] P4 — testes: `tests/test_cartao280_acao_declarada.py` (130): leitura das grafias, o relato (6 frases × 8
  árbitros tortos), a bateria de cenas (6 missões de `random.Random(280)` × observar, falar, investigar, afastar,
  negociar, fugir, item criativo × 10 saídas do árbitro), o árbitro que acerta continua valendo, e a API pela chamada
  única; mais 7 de guarda (palavra ambígua — "pressiono o tijolo", "confronto as cartas" — não vira conversa; conversa
  clara vence o Vigor). Com o `app/` da `main`: 97 dos 123 primeiros falham (API 2/2, relato 42, bateria 24).
- [x] P5 — vizinhança do motor de ações no head final (148 arquivos que tocam `intencao`, `acao_fontes`,
  `parse_intent`, `resolve_action`, `narrador_unico`, `combate_vivo` ou `/turnos`, com o `test_guilda_jornada`):
  3988 passaram, 0 falhas, em 14 min 28 s. `ruff check .` e `python scripts/catraca.py` verdes (mypy do motor 0).
- [x] P6 — mapa do que falta, corpo do PR (`~/workspace/orquestracao-claude/pr-cartao280-investigar-corpo.md`) e
  op `push-pr-cartao280-investigar` na fila com o head final. **ENTREGUE — draft, sem merge (merge é do vigia).**

## Limites nomeados

- A família de conversa só conta com palavra clara (perguntar, interrogar, falar com, convencer, negociar, ameaçar,
  mentir; "pressionar … por respostas"). "Pressiono", "confronto" e "aponto" sozinhos mantêm o teste do árbitro.
- Dentro da família de busca, Investigação × Percepção segue o árbitro (as duas leem a cena).
- Negociar na luta rola a melhor perícia social do herói (Persuasão ou Intimidação), como já era
  (`combate_vivo._negociar`); a ação executada é a Negociação.
- O padrão `"vigor"` de `acao_testes._check` ficou: só um teste sem perícia **e** sem ação declarada chega nele.
- Não havia "bateria de cenas aleatórias" pronta no repositório: a do teste novo sorteia cenas do catálogo com
  semente fixa.

## Log

- 27/12: repro em `~/workspace/orquestracao-claude/280-tmp/repro.py`; achados também em
  `~/workspace/orquestracao-claude/conta3-cartao280.log`.
