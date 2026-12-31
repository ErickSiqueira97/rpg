# Fase: cartão 270 — rolagem sempre em tela cheia com o botão de lançar

Dona: Sasa. Branch `caju/cartao270-rolagem-tela-cheia`, base `main` (começou em `af7f9c70`/#611; rebaseada sem conflito
sobre `b81485a4`/#615, gates rápidos refeitos: JS 471/471, ruff, catraca, 120 pytest focados, peso 245.343 B).
Brief: `~/workspace/orquestracao-claude/brief-rolagem-tela-cheia.md`.

## Defeito (Erick jogando, 26/12 ~11:55)

A mesa de rolagem aparece DENTRO da caixa de texto/narração. O certo: a rolagem já em tela cheia, com o botão de
lançar.

## Passo 1 — mapa dos caminhos de rolagem (feito)

Toda rolagem da tela da missão (solo), da mesa em grupo e do duelo passa por UMA cena:
`static/mesa/mesa-jogo.js` → `jogarPedido`. O palco de tela cheia da Onda 2 (#601) é `static/rolagem-tela-cheia.js` →
`criarTelaCheia`, criado dentro dela. O que decide caixa × tela cheia é o ritmo e o clique, não o fluxo.

| caminho | entra por | ritmo Normal (o "Longa", com clique) | ritmo Rápido (sem clique) |
|---|---|---|---|
| Ação livre com teste (perícia/atributo) | `app.js` evento `dados` → `mostrarMesaDoTurno` → `jogarPedido` | **CAIXA**: a mesa e o "Lançar o d20" no cartão dentro do `#log`; palco só abre depois do clique | tela cheia desde o 1º lance |
| Prova da Guilda (provas e combate com o Boneco) | é missão (`app/engine/prova.py`), mesmo evento `dados` do `app.js` | **CAIXA** (igual) | tela cheia |
| Combate: ataque, dano, ataque do inimigo, iniciativa | mesmo `data.mesa` do turno; passos automáticos dentro de `jogarPedido` | **CAIXA** na espera de cada clique (o palco FECHA antes de cada clique: `if (telaCheia) telaCheia.fechar(); // o Lançar vive no cartão`) e reabre no lance | tela cheia |
| Técnicas e itens que rolam | mesmo `data.mesa` (resumo `tecnica`) | **CAIXA** | tela cheia |
| Mesa em grupo: a sua rolagem | `grupo.js` `encenar` → `jogarPedido` (com clique) | **CAIXA** | tela cheia |
| Mesa em grupo: rolagem dos outros | `grupo.js` → `jogarPedido(semClique)` | tela cheia (não há espera) | tela cheia |
| Duelo: a sua / a do outro | `duelo-tela.js` `encenarRolagem` → `jogarPedido(semClique: !comClique)` | a sua: **CAIXA**; a do outro: tela cheia | tela cheia |
| Prévia da Loja (coleção de mesas) | `mesa/colecao.js` `jogarPedido(telaCheia: false)` | inline de propósito (é vitrine, não rolagem do jogo) | idem |
| Dado de vida da subida de nível | `vida-nivel.js` → `abrirLanceAvulso` | diálogo próprio de subida de nível, fora da caixa da narração; Onda 2 deixou fora "como planejado" | idem |
| Movimento reduzido (sistema) | `criarTelaCheia` devolve `null` | inline (lei 4 do Plano de Animação) | inline |

Causa: na Onda 2 o palco abre só no lance e **fecha antes de qualquer espera de clique** (decisão de implementação
registrada em `docs/fases/fase-animejs-onda2.md`: "o botão de lançar vive no cartão, nunca no palco"). O brief da Onda 2
pedia "sem botões **durante a rolagem**", não proibia o botão antes dela. Resultado: no Normal (o ritmo padrão de quem
não mexeu), toda rolagem com clique mostra a mesa e o "Lançar o d20" dentro da caixa da narração. Foi o que o Erick viu.

Segundo furo, achado na prova jogada: **no Rápido a cena inteira também caía na caixa**. A folha do palco
(`rolagem-tela-cheia.css`) só começa a baixar quando o `mesa-jogo.js` chega (na primeira rolagem); no Rápido não há
clique antes do lance, então o `lance()` encontrava a folha "baixando", recusava abrir (`if (!folhaPronta()) return
false`) e um teste de um dado só rolava todo inline. Evidência: amostras com a folha em `["baixando","carregada"]` e 0
amostras no palco.

Reprodução jogada (app real em modo falso, turno de verdade "Me escondo nas sombras do cais, furtiva...", teste de
Furtividade d20+4 contra CD 7), roteiro `~/workspace/orquestracao-claude/cartao270-provas/jogar-rolagem.mjs`, amostra a
cada 40 ms. Antes (`cartao270-provas/antes/`, `antes.log`):

| tela | Normal: mesa/Lançar na caixa | Rápido: mesa no palco |
|---|---|---|
| 360×640 | 160 de 196 amostras; Lançar na caixa | 0 de 18 (tudo na caixa) |
| 412×892 | 300 de 336; Lançar na caixa | 0 de 13 |
| 1366×768 | 1026 de 1063; Lançar na caixa | 0 de 15 |

## Passo 2 — correção (feita)

- O palco abre já na espera do clique, com a faixa, a mesa do jogo e o "Lançar o d20" (os controles do próprio cartão,
  movidos, sem segundo componente). No clique o botão some e o dado rola no mesmo palco, sem botões. Entre um clique e
  outro o palco não fecha mais. No fim, tudo volta ao cartão (como hoje).
- Na espera, o toque no palco NÃO pula (só o botão lança); Enter/Espaço lançam, Esc não cancela (como no cartão).
- A linha do Lançar guarda a altura da espera (`min-height` medido): no clique o botão some (o `[hidden]` global da
  casa tira o espaço) sem a mesa mudar de tamanho no meio do lance.
- A cena espera a folha do palco (`esperarFolha`, teto 1,2 s) em paralelo com a abertura da mesa; enquanto isso a faixa,
  a mesa e o Lançar ficam invisíveis no cartão (`visibility`), e reaparecem no mesmo passo em que o palco abre. Sem
  folha no teto (rede ruim), seguem inline como antes.
- Fora do escopo: regras de rolagem, motor, narração.

Arquivos: `static/rolagem-tela-cheia.js` (`espera()`, `esperarFolha`, toque/teclas da espera, volta dos controles),
`static/rolagem-tela-cheia.css` (linha do Lançar no palco), `static/mesa/mesa-jogo.js` (ganchos), `static/mesa/mesa.css`
(o mesmo desenho do Lançar para `.rtc-palco > .mesa-jogo-controles > .mesa-jogo-lancar`, só seletor). Pins:
`mesa-jogo.js` 22→23, `rolagem-tela-cheia` js/css 1→2, `mesa.css` 25→26, `app.js` 127→128, `grupo.js` 36→37,
`duelos.js` 39→40, `duelo-tela.js` 8→9, `vida-nivel.js` 2→3, `colecao.js` 17→18.

Teste mudado de propósito (não enfraquecido): `tests/js/rolagem-tela-cheia.test.mjs` fixava "esperando clique, nada
de tela cheia" (o desenho da Onda 2). Agora fixa o pedido do Erick: esperando clique, palco aberto com o Lançar e a mesa
dentro, nenhum Lançar no cartão, toque na espera não lança. Testes novos: espera/volta dos controles/teclas e
`esperarFolha` (espera a folha a caminho, respeita o teto).

Depois (`cartao270-provas/depois/`, `depois.log`): **TUDO OK, 30/30** — nas 3 telas × Normal/Rápido: Lançar na tela
cheia fora da caixa, inteiro e clicável; mesa no palco já na espera; **0 amostras** com mesa/Lançar na caixa; mesa com a
mesma altura da espera ao lance (446/698/564 px); palco sai no fim e o cartão fica com o resultado.

## Pendências para a mesa decidir (caminhos inline intencionais)

1. Movimento reduzido: a lei 4 da Onda 2 deixa tudo inline. Se o aparelho do Erick tiver "Remover animações", ele vê a
   mesa na caixa em TODO caminho. Proposta: palco aberto parado (sem animação) também no reduzido. Não mudei.
2. Dado de vida da subida de nível (`abrirLanceAvulso`): diálogo próprio, não é a caixa da narração. Não mudei.
3. Prévia da Loja (`telaCheia: false`): vitrine, não rolagem. Não mudei.

## Checkpoint

- [x] Worktree e branch criados a partir de `ssh/main` `af7f9c70`.
- [x] Mapa dos caminhos (acima) com evidência no código.
- [x] Reprodução jogada do defeito (Normal, 412×892).
- [x] Prova "antes" nas 3 telas × Normal/Rápido (achou o 2º furo: Rápido).
- [x] Correção no palco + gancho em `jogarPedido`.
- [x] Testes JS (novo comportamento) + suíte JS 471/471.
- [x] Prova "depois" jogada nas 3 telas: TUDO OK 30/30.
- [x] Gates: `ruff check` limpo; `scripts/catraca.py` verde (sem piora); suíte JS 471/471; pytest de 117 arquivos
  que leem os estáticos tocados: 1363 passed, 3 skipped; trava anti-IA (stylelint de tokens): `mesa.css` 16 → 16,
  `rolagem-tela-cheia.css` 0 → 0; peso da primeira tela 245.344 → 245.341 B (teto 245.760), CSS tardio 10.124 → 10.154 B
  (+30 B, teto 10.240).
- [x] Commit, op `push-pr-cartao270-rolagem-tela-cheia` na fila, resultado em `cartao270-resultado.md`. Sem push, sem
  merge (quem publica é a fila).
