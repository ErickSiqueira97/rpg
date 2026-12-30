# Cartão 330 — D12: textos cortados e duplicados nas telas

Playtest do Quati (fatia A–S, 29/12 11:12–11:31). Observado jogando:

1. Nomes cortados no meio: "Bosque Raposas s", "Farol Apag".
2. "Teste Atletismo" aparece duas vezes.
3. Eco genérico: retorno repetido/sem relação com a ação.

## Checkpoint

- [x] Branch `caju/cartao330-d12-textos` a partir da main `52c2222a`. O conector recusou abrir o PR: a branch está publicada e a mesa abre o PR.
- [x] Causa do truncamento
- [x] Causa da duplicidade
- [x] Causa do eco genérico
- [x] Correções + testes
- [x] Prova nas 3 réguas (as capturas ficam fora do repositório, em `~/workspace/orquestracao-claude/tmp-330/capturas/`)
- [x] ruff + catraca + suíte tocada (fora do tmpfs)
- [x] Resultado em `sasa-330-resultado.md`

## Causas

**1. Nome cortado (motor, não CSS).** `_challenge_target` (`app/engine/acao_testes.py`) monta a chave do obstáculo: minúscula,
sem palavras miúdas ("das", "do"…) e com no máximo 3 palavras. Essa chave era também o nome mostrado ao jogador
("✔ bosque raposas: já resolvido", "↺ … mesma abordagem") e passado ao narrador em `story._challenge_lines`
("bosque raposas (Atletismo, CD 13): resolvido"), que repetia o nome torto na prosa. Agora o desafio guarda `nome`
(o alvo do árbitro, inteiro) e as três linhas e o narrador usam esse nome. Sem alvo do árbitro, a linha diz só o
teste ("✔ Atletismo: já resolvido"), nunca a chave cortada. Desafio salvo antes (sem `nome`) segue com a chave.

**2. "Teste de Atletismo" duas vezes.** No cartão final da mesa (`static/mesa/mesa-jogo.js`, `mostrarResumo`), o título do
cartão e o rótulo do seu resultado logo abaixo eram o mesmo texto. O rótulo só aparece quando é outro nome (o ataque
do inimigo segue rotulado).

**3. Eco genérico.** Duas origens no mesmo lugar (`_challenge_lookup` / `_challenge_target`):
- Sem alvo do árbitro, a chave era a 2ª palavra da ação. "Subo pela escada" e "passo pela ponte" viravam o mesmo
  desafio `pela|atletismo`, e a segunda ação recebia "✔ pela: já resolvido". Agora: até 3 palavras depois do verbo, e
  pela/pelo/sobre/sob/até/entre/atrás contam como palavras miúdas.
- Depois de uma falha, uma palavra de 4+ letras em comum fazia ser o "mesmo obstáculo" ("escada do farol" ×
  "parede do farol"), e a ação nova recebia "mesma abordagem, mesma situação". Agora um nome tem de conter o
  outro ("muro" / "muro alto" continua valendo).

## Prova na tela (servidor falso, porta 8833, banco próprio)

- `tmp-330/sonda.mjs`: missão Farol, ação com teste, cartão final nas 3 réguas. Antes, "Teste de Furtividade" 2× nas
  3 réguas; depois, 1×.
- Varredura de texto cortado (overflow) na missão, no saguão, em Aventuras (ranks E–S, Em andamento): nenhum nome cortado.
  Sobram só o `#cena-objetivo` (1 linha com reticências de propósito, cartão 105: o toque abre o texto inteiro) e
  elementos `visually-hidden`.
- A linha "✔/↺" não aparece na tela pelo narrador falso: ele não manda alvo, e com a Maíra em cena a furtividade
  vai pelo contexto do NPC, que não registra desafio. Esse texto está coberto pelos testes do motor. O registro quebra
  linha (nada é cortado).

## Testes

- `tests/test_cartao330_textos.py` (4): nome inteiro em ✔ e ↺ e no narrador; ações sem alvo não colidem; uma palavra em
  comum não é o mesmo obstáculo. Os 4 falham na main e passam aqui.
- `tests/js/fase0-dado-peca-unica.test.mjs`: o cartão final diz o nome do teste uma vez só (o do inimigo continua).

## Irmãos registrados (fora deste cartão)

- "Você deixa caixa de Maíra em Cais de Véspera": falta o artigo ("a caixa"), visto na prova.
- `#cena-objetivo` corta no meio da palavra com reticências (desenho do cartão 105; o toque mostra tudo). Se a regra
  "nunca corta no meio da palavra" valer também para o objetivo, é decisão de design.
- "Farol Apag" não foi reproduzido literalmente: nenhuma fonte corta "Farol Apagado" por caracteres no código. A causa
  mais provável é a mesma do item 1 (chave mostrada como nome) ou a prosa do narrador ecoando a chave.
