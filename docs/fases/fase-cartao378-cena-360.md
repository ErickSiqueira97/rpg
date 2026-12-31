# Cartão 378: a Cena da missão no 360, contra o Componente Master (Auditoria 108, frente F3)

Base: `main` `f37f6c4a` (#794). Branch `claude/378-cena-360`. Sem merge: a mesa revisa, roda o CI e faz o playtest.

Itens do cartão (texto colado pelo Erick, 31/12): R24 (escolha com botão na cena), R26, R28 (vazio da abertura), R30
(combate), R36, R34 (fileira sem caixa; duelo sem Mapa/Diário), R35 (narração plana, separador do registro), R33 (mapa
em tela cheia). Ressalva do cartão: a auditoria mediu a main de ANTES do Componente Master (#775/#786); aqui cada item
é conferido contra o componente atual e só o que restou é corrigido. O 212 (combate enxuto) e o 161 (botões da vez)
têm frente própria: nada deles entra aqui.

## Itens, um a um, contra o componente atual

| Item | Situação na main `f37f6c4a` (com o Componente Master) | Aqui |
|---|---|---|
| R24 escolha sem botão na cena | Restou: fora de combate, as saídas da escolha iam para o painel Missão (folha no celular) | As saídas viram botões na Cena (`#golpes`, acima do campo, logo abaixo da narração) e saem da folha |
| R26 pergunta duas vezes | Restou: a linha "⚖️ Escolha:" entra mesmo quando a prosa do turno já escreveu a pergunta | `turno_etapas.sem_pergunta_repetida`: a linha sai quando a prosa já tem a pergunta |
| R28 vazio da abertura | Restou: a narração ancorada no pé (item 6 do Erick, 21/12) deixava o papel vazio em cima | A narração começa no topo da coluna; quem vai para o pé é a ação (`margin-top: auto`). Inverte a decisão de 21/12, pelo cartão |
| R30 combate | Faixa Ação/Bônus/Reação e ações em caixa | Fica com o 212 (PR #805); aqui só a medida |
| R33 menu ⋯ e mapa | Restou: "Fechar" em texto, rótulo em caixa alta espaçada, sem "Mapa" no ⋯ | × da casa, rótulo em versalete, "Mapa" no ⋯ (solo e mesa, só com mapa) |
| R34 fileira em caixas; duelo com Mapa/Diário | Restou: os botões da fileira têm contorno; o duelo tinha "Mapa" levando a um quadro vazio | Fileira sem contorno (missão, mesa e duelo); duelo sem Mapa. O Diário do duelo FICA (decisão do bug 18): pergunta ao Erick |
| R35 narração e registro do duelo | Missão plana desde o 105 (o filete de 3 px de "Sua jogada" é desenho do 105); o duelo seguia com a moldura dupla e as entradas do sistema entre travessões | Registro do duelo plano; a entrada do sistema ganha o frisão numa linha própria, sem travessão colado |
| R36 legenda e miniatura | Restou a legenda "escolha · tem consequência" (e "voto · …" na mesa) | Balança da casa (⚖︎ carmim) no lugar da legenda; a largura da miniatura é medida pelo checador no CI |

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
- [x] Texto dos itens R24 a R36 recebido (Erick, 31/12 15:42) e cada um conferido contra o componente (tabela acima).
- [x] Prova visual do CI (job "testes de tela (ci)", passo "Cena da missão (378)", head `bc6316e5`): tudo certo nas 3
  telas, solo e mesa. CI inteiro verde nesse head (15 jobs + balanceamento pulado).
- [x] Achado no caminho (C-12 no 360): o toque no objetivo do solo não abria a aba Missão quando a coluna rola (360).
  O toque focava a linha (tabindex), o `focusin` chamava `acompanharTeclado` → `colunaAteOFim`, a coluna descia
  entre o apertar e o soltar e o clique caía em outro lugar. Agora a coluna não desce com o dedo apertado nela
  (`dedoNaColuna`, `static/app.js`). Esse defeito já existia antes do 375, quando o HUD ligava o toque.

## Achados e correções

1. **C-12, toque no objetivo (solo).** O componente liga o toque ao evento `abrirMissao`; a mesa passa esse evento
   (`grupo.js`), o solo não passava. O solo dependia do `hud-missao.js`, que ligava `#cena-objetivo` uma vez, ao montar
   o HUD: se o HUD chegasse antes do componente (as duas cargas correm juntas em `abrirSaga`), ou se a primeira missão
   da sessão fosse uma mesa, o toque no objetivo do solo não fazia nada. Agora `eventosDoSolo` passa
   `abrirMissao: () => abrirFolha("tab-missao")`, o mesmo da mesa, e o HUD não liga mais nada por fora.
2. **R34, duelo.** `montarPainel` (`tela-jogo.js`, hoje usado só pelo duelo) punha "Mapa" na frente da faixa; o duelo
   não tem mapa e o botão abria a aba Duelo com o quadro tracejado do "mapa futuro". Saem o botão e o quadro. O
   Diário do duelo FICA: é decisão do bug 18 (15/12, crônica e regras do duelo); tirá-lo é decisão do Erick.

## Gates

Local: JS 637/637 · `tests/test_cartao378_cena.py` 7/7 · ruff ok · catraca exit 0. Sem navegador nem as dependências
do servidor nesta máquina: a prova de tela e o pytest completo são os do CI (verdes em `bc6316e5`).
