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

- [ ] P1 — PR em draft com este documento.
- [ ] P2 — leitura tolerante: `parse_intent` aceita perícia e atributo com acento, maiúscula e as formas de verbo
  comuns ("investigar", "percepção", "furtivo"), mapeadas para os ids do motor.
- [ ] P3 — régua da ação declarada: teste sem perícia válida (atributo, salvaguarda ou perícia vazia) com o texto
  declarando investigar, observar ou conversar vira o teste dessa ação; o `"vigor"` padrão do `_check` deixa de ser
  alcançável por ação declarada.
- [ ] P4 — testes: `tests/test_cartao280_acao_declarada.py` com a bateria de cenas (observar, falar, investigar,
  afastar, negociar, fugir, item criativo) × saídas do árbitro, em cenas sorteadas do catálogo com semente fixa.
- [ ] P5 — vizinhança do motor de ações, `ruff check`, `python scripts/catraca.py`.
- [ ] P6 — mapa do que falta, corpo do PR e op `push+pr` na fila com o head final.

## Log

- 27/12: repro em `~/workspace/orquestracao-claude/280-tmp/repro.py`; achados também em
  `~/workspace/orquestracao-claude/conta3-cartao280.log`.
