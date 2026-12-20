# Fase Wendel: Histórico de Aventuras e Livro dos Achados

Correção cirúrgica de dois bugs de exibição relatados por um jogador (Wendel). Branch `caju/wendel-historico-livro`,
base `25bb357`. Só front: nenhuma regra, rota ou texto do jogo muda.

## Defeitos

- **A. Histórico:** o cartão da aventura concluída aparece espremido numa coluna estreita à esquerda, com um vão ao lado.
- **B. Livro dos Achados:** a grade dos 105 achados aparece cortada e a janela não rola.

## Hipóteses (da leitura do código, antes de reproduzir)

- **A.** `#aventuras` e `#aventuras-historico` têm a classe `.cards`, que é uma grade de colunas de 14rem. O `ux.css`
  anula essa grade só em `#aventuras`; no Histórico, o carrossel inteiro cai na primeira coluna.
- **B.** Até 40rem, `dialog.loja[open]` vira coluna flex com `overflow: hidden`, e só `.loja-painel` recebe a rolagem.
  O corpo do Livro é `.achados-corpo`: fica com `flex: none` e transborda. Acima de 40rem, a medir.

## Plano

1. Reproduzir em 360×640, 412×892 e 1366×768, com capturas de antes.
2. A: estender ao Histórico as regras de layout que já valem para Em andamento.
3. B: cabeçalho fixo e corpo com rolagem própria, nos três tamanhos, sem mexer na Loja.
4. Teste de regressão, capturas de depois, suíte focada, testes JS, peso, paleta, ruff e catraca.

Fora de escopo: batalha não letal e contagem de completadas × em aberto (itens 4 e 5 do feedback).

## Causa confirmada (medida na tela)

- **A.** A hipótese se confirmou. Em 1366×768, o carrossel tinha 254 px de uma coluna de 1320 e o cartão, 178 px. No
  celular a grade `.cards` tem uma coluna só, por isso o defeito não aparecia em 360 nem em 412.
- **B.** O defeito está nos três tamanhos, não só no celular: `mesa.css` põe `overflow: hidden` em `dialog.loja` em
  qualquer largura, e só `.loja-painel` rola. O último achado ficava em 2419 px numa janela que termina em 736.

## O que mudou

- `static/ux.css`: as regras de largura de `#aventuras` valem também para `#aventuras-historico`. Com uma concluída, o
  cartão tem até 34rem e fica centrado.
- `static/achados.js`: o corpo do Livro rola e o cabeçalho fica preso. O detalhe continua preso embaixo e o "×" fecha.
  O conteúdo ganhou margem lateral no computador (encostava na borda da janela). `static/app.js` pede `achados.js?v=3`.
- `scripts/ux/checar-aventuras.mjs` (já roda no CI): mede o Histórico com 1 e 3 concluídas e rola o Livro até o fim.
- `tests/test_fase41_aventuras.py` e `tests/test_livro_dos_achados.py`: um teste de regressão em cada. O teste do Livro
  que já existia só trocou a versão pedida (`?v=2` por `?v=3`).

## Divergências e observações

- O pedido fala em "cartão grande único por vez". Isso vale no celular e com uma concluída. A partir de 1024 px, duas
  ou mais viram a grade de cartões de 318 px, que é o desenho de Em andamento (UX5-05): com duas, sobra espaço à
  direita nas duas vistas. Não mudei, porque mexeria no carrossel comum.
- O relato cita o botão "Rejogar". Neste código, o cartão concluído traz "Rever"; "Rejogar" não existe no repositório.
- As concluídas das capturas são simuladas no navegador a partir de uma aventura real em modo falso.

## Verificações

| Verificação | Resultado |
| --- | --- |
| Suíte completa (`pytest -q`) | 3418 passaram, 22 pulados |
| Suíte focada (inclui peso e paleta) | 198 passaram |
| Testes JS | 258 passaram |
| `checar-aventuras.mjs` em 360×640, 412×892 e 1366×768 | tudo certo, com a Regra 10 no painel Aventuras |
| `checar-ci.mjs` (com axe) | tudo certo |
| Primeira tela | 236,8 KB gzip (teto 240) |
| `ruff check app` e `scripts/catraca.py` | verdes, `docs/catraca.json` intocado |

Capturas, fora do repositório, em `~/workspace/orquestracao-claude/tmp-testes/wendel/`: `antes/` e `depois/`, com
`historico-{1,2,7}-<tamanho>.png`, `livro-topo-`, `livro-fim-` e `livro-detalhe-<tamanho>.png`.

## Checkpoint

- [x] Documento da fase: `2f3c926`
- [x] Reprodução e capturas de antes
- [x] Correção A: `aeed079` e `5ea9ace` (faixa de 640 a 768 px, telas e teste)
- [x] Correção B: `5584cf1`
- [x] Testes e capturas de depois

**Onde parei:** fase concluída, só com commits locais. Próximo passo, do Caju: revisar, subir e abrir o PR.
