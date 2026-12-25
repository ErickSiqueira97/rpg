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

## Conferência do anti-spoiler (M31)

Conferido na base `f3ee9fca` e preservado: `app/pontos.py::objetivos_da_historia` já entrega o objetivo guardado com o
texto neutro de `app/mapas.objetivo_do_marco` ("Por descobrir." ou o texto sem mapa) e com `onde`/`como` vazios
quando `objetivo_guardado` diz que a descoberta ainda não saiu; cumprido traz só o rótulo do marco. O cliente
(`static/pontos.js::emAberto`) só compõe a frase com o que chegou: sem lugar e sem "como", o parágrafo é
"Por descobrir." e nada mais (teste `tests/js/pontos.test.mjs`, "o objetivo guardado pelo servidor sai só como
'Por descobrir.'"). Nenhuma regra nova de esconder no cliente. O título perdeu o total ("1 de 3"): o Diário diz no
máximo "N feitos" (1 feito / 2 feitos; sem feitos, nada).

## Decisões de forma

- Frase do objetivo: `texto (onde). Como.` — o "como" do servidor vem no imperativo minúsculo ("decida o que fazer
  com…"); a folha põe maiúscula e ponto. Toda entrada ganha ponto final se não tiver (`rpgPontos.frase`), sem mudar
  o texto do servidor.
- Cumprido: `✓ ` com `aria-hidden` + "Cumprido: " só para leitor de tela; tom `--tinta-suave`.
- Save antigo sem objetivos ("Em aberto: N pontos"): o `◇` do não encontrado vira "(ainda não encontrado)" na
  própria frase, visível (antes era só `aria-label`).
- "Linha do tempo" mantém o nome: a ordem continua cronológica, só some o trilho.
- O `☞` das pistas (`gravura.css`) era marcador de lista e saiu.
- O menu ⋯ da missão na base só tem "Silenciar os sons" e "Abandonar missão"; o Diário abre pela faixa
  Mapa·Missão·Mochila·Técnicas·Diário (celular) ou pela aba (computador). Os dois ficaram intocados.

## Checkpoint

- [x] 0. Documento da fase (este arquivo).
- [x] 1. Prints "antes" (360×640, 412×892, 1366×768 + painel do grupo) na base, antes de editar — `diario-folha-provas/antes-*.png`.
- [x] 2. Bloco 1: painel solo (`index.html`, `pontos.js`, `app.js`, `ux.css`, `gravura.css`, testes, `checar-pontos.mjs`).
  stylelint: ux.css 0→0, gravura.css 1→1. `node --test tests/js`: 363/363.
- [x] 3. Bloco 2: painel compartilhado grupo/duelo (`tela-jogo.js` + seletor da folha em `ux.css` para `#grupo-mesa`/`#duelo`,
  teste novo em `tests/js/tela-jogo.test.mjs`, que falha na base e passa aqui). stylelint ux.css 0.
  O texto das pessoas do grupo (`diarioDaMesa`, "Nome · papel · na cena") é montado em `grupo-ferramentas.js`, fora
  do mapa da frente e pinado em `tests/js/sugestao-um-clique.test.mjs`: ficou como está; só muda o elemento.
- [x] 4. Verificação (fechada pela mesa — a sessão da conta 3 encerrou no limite do bloco após os commits e os
  prints): `node --test tests/js/*.test.mjs` 364/364; pytest focado + vizinhança 626 passed; ruff limpo;
  catraca exit 0; trava do Padrão exit 0 (ux.css 0→0, gravura.css 1→1); prints "depois" nas 3 telas + grupo com
  medidas (li 10→0, ul/ol 5→0, parágrafos 1→11, sem rolagem horizontal, sem erros).
- [x] 5. Relatório em `~/workspace/orquestracao-claude/diario-folha-resultado.md` (escrito pela mesa com os
  números conferidos).
