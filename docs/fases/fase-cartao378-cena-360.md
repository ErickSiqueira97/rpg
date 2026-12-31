# Cartão 378: a Cena da missão no 360, contra o Componente Master (Auditoria 108, frente F3)

Base: `main` `f37f6c4a` (#794). Branch `claude/378-cena-360`. Sem merge: a mesa revisa, roda o CI e faz o playtest.

Itens do cartão (texto colado pelo Erick, 31/12): R24 (escolha com botão na cena), R26, R28 (vazio da abertura), R30
(combate), R36, R34 (fileira sem caixa; duelo sem Mapa/Diário), R35 (narração plana, separador do registro), R33 (mapa
em tela cheia). Ressalva do cartão: a auditoria mediu a main de ANTES do Componente Master (#775/#786); aqui cada item
é conferido contra o componente atual e só o que restou é corrigido. O 212 (combate enxuto) e o 161 (botões da vez)
têm frente própria: nada deles entra aqui.

## Checkpoint

- [x] Componente Master lido (`static/missao-tela.js`, inventário `docs/componente-missao-inventario.md`, fase 375) e
  critérios do cartão 105 (a tela da missão no 360, C-01..C-24).
- [x] Varredura do CSS da missão contra a árvore real do componente (solo e mesa): nenhuma regra de Cena presa a id que
  o componente não monta. Sobram só metades mortas de listas de seletores (`.atalhos-viagens`, `.jogo-folha-contador`),
  sem efeito na tela.
- [x] C-12 (toque no objetivo abre a aba Missão) quebrado no solo desde o 375: corrigido (abaixo).
- [x] R34, parte do duelo: a faixa do duelo tinha "Mapa" (levava a um quadro vazio "o espaço fica reservado"): saiu.
- [x] Checador `scripts/ux/checar-378-cena.mjs` no job de telas (grupo ci): mede e fotografa abertura, objetivo,
  escolha, combate e mapa, solo e mesa, nas 3 telas.
- [ ] Prova visual do CI lida (capturas do job) e os itens R24, R28, R30, R33, R35 fechados contra ela.
- [ ] R26 e R36: o texto colado não diz o que são; esperando o trecho da auditoria.

## Achados e correções

1. **C-12, toque no objetivo (solo).** O componente liga o toque ao evento `abrirMissao`; a mesa passa esse evento
   (`grupo.js`), o solo não passava. O solo dependia do `hud-missao.js`, que ligava `#cena-objetivo` uma vez, ao montar
   o HUD: se o HUD chegasse antes do componente (as duas cargas correm juntas em `abrirSaga`), ou se a primeira missão
   da sessão fosse uma mesa, o toque no objetivo do solo não fazia nada. Agora `eventosDoSolo` passa
   `abrirMissao: () => abrirFolha("tab-missao")`, o mesmo da mesa, e o HUD não liga mais nada por fora.
2. **R34, duelo.** `montarPainel` (`tela-jogo.js`, hoje usado só pelo duelo) punha "Mapa" na frente da faixa; o duelo
   não tem mapa e o botão abria a aba Duelo com o quadro tracejado do "mapa futuro". Saem o botão e o quadro. O
   Diário do duelo FICA: é decisão do bug 18 (15/12, crônica e regras do duelo); tirá-lo é decisão do Erick.

## Gates locais

JS 637/637 · `tests/test_cartao378_cena.py` 3/3 · ruff ok · catraca exit 0. Sem navegador nesta máquina (o
Playwright não baixa o Chromium aqui): a prova de tela é a do CI.
