# Fase — Diário dentro da missão: de lista para folha de livro (cartão 141, item c)

Fonte da verdade desta frente (§7 do Padrão Anti-IA). Branch `caju/diario-folha-missao`, nascida da main `f3ee9fca`.
Conta 3. Nada de push nem PR: a mesa publica.

## O defeito (confirmado pela mesa em produção, 25/12)

O Diário da missão (`#painel-diario`) é uma pilha de listas: objetivos com marcador `•`/`✓` numa coluna
(`.ponto-marca`), pistas, decisões e pessoas em `<ul><li>` (com filete pontilhado de `[role=tabpanel] li` e o `☞`
das pistas), perguntas em linhas com separador e a linha do tempo como trilho vertical com bolinhas
(`.diario-linha`). O painel compartilhado (mesa em grupo e duelo, `static/tela-jogo.js`) repete o `ul/li`.

## O desenho (fechado pelo Erick)

Diário fora de listagem: uma folha de livro.

- Cada seção é um trecho da página: `h3` como capítulo + parágrafos `<p>` em texto corrido, entrelinha 1,6 (F4g).
- Objetivos: um parágrafo por objetivo, com texto, lugar e "como" compostos como frase. Cumprido: `✓` no início
  da frase, tom suave. Pendente: texto puro.
- Título dos objetivos (M31): "Objetivos da história", sem total. Com feitos, contagem discreta "1 feito"/"2 feitos";
  sem feitos, sem contagem.
- Anti-spoiler (M31): o cliente não esconde nem revela nada além do que o servidor manda (ver conferência abaixo).
- Pistas: parágrafos; "as 3 últimas + Ver todas" fica igual.
- Decisões / Quem você conhece, Perguntas em aberto, Linha do tempo: parágrafos, sem separador, sem trilho.
- Estados vazios seguem como parágrafos discretos.
- Menu ⋯ e abertura da folha intocados; no computador vale a mesma página na coluna ao lado.

## Mapa de arquivos

| Arquivo | O que muda |
|---|---|
| `static/index.html` | `#painel-diario`: `ul/ol` viram `div` de parágrafos |
| `static/pontos.js` | `emAberto`: título sem total + `contagem` "N feitos"; frase do objetivo sem marcador |
| `static/app.js` | `preencherPainel`, `desenharDiarioDaGuilda`, `carregarPerguntasEmAberto`: `<p>` no lugar de `<li>` |
| `static/tela-jogo.js` | `atualizarPainel` (Diário do grupo/duelo): parágrafos no lugar de `ul/li` |
| `static/ux.css`, `static/gravura.css` | sai o trilho, as bolinhas, o `☞` e as marcas; entra a folha (só tokens) |
| testes | pinos de marcação atualizados (nomeados no relatório) |

Fora do escopo: backend (`app/diario_guilda.py`, `app/pontos.py` e o resto) — intocado.

## Tensões nomeadas

- "As 3 últimas pistas + Ver todas" contraria o §4 do Padrão ("informação completa de uma vez"). É regra de exibição
  de dado, fora desta frente: fica como está, só troca o elemento.

## Checkpoint

- [x] 0. Documento da fase (este arquivo).
- [ ] 1. Prints "antes" (360×640, 412×892, 1366×768) na base, antes de editar.
- [ ] 2. Bloco 1: painel solo (`index.html`, `pontos.js`, `app.js`, CSS, testes).
- [ ] 3. Bloco 2: painel compartilhado grupo/duelo (`tela-jogo.js`, CSS, testes).
- [ ] 4. Verificação: testes focados + vizinhança, ruff, catraca, stylelint, prints "depois".
- [ ] 5. Relatório em `~/workspace/orquestracao-claude/diario-folha-resultado.md`.
