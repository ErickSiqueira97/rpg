# RESUMO — F4e: brilho, pulsação e mola (frente anti-"cara de IA")

Branch `caju/f4-brilho-mola`, criada da main `88792a4d` (#492). Conta 3, 24/12/2026. Sem push e sem merge:
quem publica é a mesa. Documento da fase (checkpoint vivo): `docs/fases/fase-f4e-brilho-mola.md`.

**Decisão do Erick (ligação de 23/12, plano `refatoracao-sem-cara-de-ia-23-12/plano.md`, "Decisão F4e"):** o halo
dourado de seleção sai e vira filete carmim; o ponto "ao vivo" fica aceso, sem pulsar; mola e elástico só na
cerimônia. Fica fora (F4f): o papel pautado e a faixa da cor do rank.

## O que mudou, passo a passo

| Passo | Commit | O que mudou |
|---|---|---|
| 1 | `47eee18a` | `#lobby .card-personagem.selecionado`: borda `--carmim` + filete interno de 1 px no mesmo token, sem halo. Saiu a regra duplicada e morta de `gravura.css:719` (uma regra só) e a animação `brilho-ouro` de `ux.css` (o mesmo halo, animado para quem aceita movimento). `test_ux5_redundancias` e `test_ux5_visual` passam a conferir a regra nova **e** a ausência do halo (nenhum teste afrouxado). |
| 1b | `22e63e6a` | Espaço escolhido da Mochila (`.inventario .inv-espaco[aria-pressed]`): sai o desfoque de 0,7rem, fica o filete de 2 px. A cor continua o latão da prancha, não o carmim (ver Divergências). |
| 2 | `727587f8` | Miniatura de tabuleiro da Loja: a moldura de cada tabuleiro virou `--mesa-moldura` em `mesa/mesa.css` (o mesmo valor computado na mesa do jogo); a miniatura usa só a moldura, sem a vinheta borrada (o glow #0a1e28 do convés, tela 22). |
| 3 | `727587f8` | `.ao-vivo::before` aceso e parado, sem `ao-vivo-pulsa`, nos dois temas e com qualquer preferência de movimento. |
| 4 | `185ea0cb` | Mola só na cerimônia; a UI comum passa a `ease-out` (o easing mais usado da casa). Vereditos abaixo. |
| 5 | `b26bd8d8` | `.mesa-faixa`: a barra de 4 px à esquerda numa caixa de raio 8 px (side-tab) vira filete de 1 px em volta, no mesmo tom de quem age; a altura fixa ganha os 2 px da borda para as três linhas seguirem inteiras. Pins: gravura v122, ux v24, mesa v24 (pos-partida v3 e recompensa v4 nos carregadores JS). |
| 6 | (sem código) | Páginas internas: `art/ancora.html` e `art/inventario-ancora.html` são pranchas de referência de arte, sem link no jogo nem em teste: protótipo morto, **não mexi**. `mesa-prototipo.html` é bancada da mesa de dados (`docs/mesa-de-dados.md`), sem link no jogo: só o pin subiu (régua de versão única). |
| 7 | (provas) | Abaixo. |

### Passo 4 — cerimônia × UI comum

Régua: cerimônia é o momento raro e conquistado; UI comum é o que sai em toda rolagem, compra ou resultado.

| Onde | O que é | Veredito |
|---|---|---|
| `gravura.css` `.mesa-placar-selo` | selo Acerto/Erro de toda rolagem | comum → `ease-out` |
| `gravura.css` `.celebracao-selo` | compra e Diamantes | comum → `ease-out` |
| `gravura.css` `.celebracao-selo[data-tipo=nivel/critico]` | subir de nível, 20 natural | cerimônia, a mola fica |
| `mesa.css` `.mesa-destaque` | destaque de toda rolagem | comum → `ease-out` |
| `mesa.css` momento do crítico | 20 natural | cerimônia, a mola fica |
| `pos-partida.css` `.pp-entra` | placar de pontos de todo duelo | comum → `ease-out` |
| `pos-partida.css` `.pp-subiu .pp-emblema` | subir de divisão | cerimônia, a mola fica |
| `recompensa.css` `.rec-item` comum/incomum/raro | item de toda missão | comum → `ease-out` |
| `recompensa.css` `.rec-item` épico/lendário/mítico | item raro de verdade | cerimônia, a mola fica |
| `recompensa.css` `.rec-nivel` | subida de nível | cerimônia, a mola fica |

## Provas (passo 7)

Tudo em `~/workspace/orquestracao-claude/f4e-provas/` (pasta persistente; o restart da VM tinha apagado o `/tmp`).
"Antes" = worktree temporário na base `88792a4d`; "depois" = HEAD da branch. Dois servidores em modo falso
(`RPG_LLM_FAKE=1`), cada um com banco próprio, portas 8792 (antes) e 8791 (depois); Playwright 1.63 com o
chromium headless da casa. Roteiro: `f4e-provas/capturar-f4e.mjs`.

### Prints antes/depois (360×640, 412×892, 1366×768)

`antes/` e `depois/`, 27 prints de cada lado (9 por tela): 1 herói escolhido (tela + recorte), 1b espaço escolhido
da Mochila (tela + recorte), 2 miniaturas de tabuleiro da Loja (tela + recorte), 3 topo com "ao vivo", 5 mesa de
dados com a faixa (tela + recorte, tirado durante o lance, porque a faixa sai da mesa quando ele acaba).
Diferença de pixels por arquivo em `diferenca-pixels.tsv` (ex.: herói escolhido 3,8–5,4%; miniaturas 8,6–17,2%;
"ao vivo" 56–60 px, o quadro da pulsação; o recorte da faixa cresce 2 px de altura nas três telas).

O "ao vivo" só existe no topo do duelo e da mesa em grupo: para o print, o `#duelo` foi destampado por DOM (o CSS é
o real; nenhum dado muda). Pulsação e mola não aparecem num still, então viraram números computados.

### Medidas computadas (`antes/medidas.json` × `depois/medidas.json`, iguais nas três telas)

| Ponto | Antes | Depois |
|---|---|---|
| Herói escolhido | borda `#a8822a` + `0 0 0 1px #a8822a, 0 0 17.6px` ouro 28%; animação `brilho-ouro` | borda `#8c1c22` (`--carmim`) + `inset 0 0 0 1px #8c1c22`; animação `none` |
| Espaço escolhido da Mochila | `0 0 0 2px #d1ae5e, 0 0 11.2px` ouro 45%, inset preto | `0 0 0 2px #d1ae5e`, inset preto (sem o desfoque) |
| Tabuleiro "convés" da Loja | molduras + `inset 0 0 70px rgba(10,30,40,.65)` | só as duas molduras |
| Ponto "ao vivo" (`::before`) | `ao-vivo-pulsa` 2 s | `none`, aceso (opacidade 1, mesmo anel) |
| Faixa da mesa | borda esquerda 4 px, topo 0; altura 82,1 px (92 no desktop) | 1 px em volta no mesmo tom; altura 84,1 px (94) |
| Curvas com mola nas folhas carregadas | 8 | 5, todas de cerimônia (`celebracao-selo` nível/crítico, momento crítico da mesa, `pp-subiu`, `rec-item` épico+, `rec-nivel`) |

### Impeccable estático (`detect --json static/`)

| | Antes | Depois |
|---|---|---|
| Total | 36 | 28 |
| pulsing-dot | 4 | 0 |
| side-tab | 1 | 0 |
| bounce-easing | 8 | 5 (as 5 de cerimônia, de propósito) |
| dark-glow | 8 | 8 (ver Resíduos: o detector mostra um glow por página e o seguinte da fila aparece) |

Saídas em `impeccable-estatico-antes.json` e `-depois.json`.

### Verificações

- **checar-ci.mjs com axe** (375×812 e 1280×800, claro e escuro): 239 OK, 0 FALHA no HEAD; na base, os mesmos
  239 OK. O AVISO "já não aparece, tire de docs/acessibilidade.json" (color-contrast em herois, mochila,
  aventuras, duelos e mesa) sai **igual na base**: não é desta frente.
- **Testes de tela do job do CI** (HEAD): duelo-ao-vivo 19 OK, termo-a1 33, aventuras 342, saguao-link 99,
  herois-tecnicas 108, carregando 53, duelo-cabecalho 216 (duas rodadas), todos com 0 FALHA. Logs em `f4e-provas/telas-ci/`.
- **stylelint** (16 + `declaration-strict-value`, config de tokens do plano) nos 5 CSS tocados, avisos "fora do
  token" base → HEAD: gravura 1012 → 1012, mesa 87 → 87, pos-partida 17 → 17, recompensa 24 → 24, ux 656 → 656;
  0 erro de sintaxe. Sem piora (`stylelint.txt`).
- **ruff** `check .`: limpo. **catraca** (venv-verif no PATH, TMPDIR próprio): verde, 54 funções acima de 12,
  mypy no motor 0 erros.
- **pytest da vizinhança** (140 arquivos que citam os CSS/HTML/seletores tocados ou pins): **1862 passed**, 0 falha (18 min 53 s, `-n 4`, `f4e-provas/pytest-vizinhanca.log`).
  Suíte completa só no CI.

## Resíduos documentados (ficam, de propósito)

1. **Glow do dado 2D em `mesa-prototipo.html`** (#e9c97b, `mesa/mesa.css` `.mesa-2d-dado.destaque`): é o destaque do
   resultado do dado no aparelho sem WebGL, não halo de seleção; fora da decisão.
2. **Glow da prancha `art/inventario-ancora.html`** (#3c230a, `<style>` da própria página): prancha de referência de
   arte sem link no jogo nem teste; protótipo morto, não mexi.
3. **O #a8822a que o detector ainda vê** em index, changelog, privacidade, excluir-conta, admin e `art/ancora.html`.
   O documento da fase dizia que esse glow "some junto" com o passo 1; a medição mostrou que não: o detector
   estático mostra **um** dark-glow por página, e com o halo do herói fora apareceu o próximo da fila. Bisseção numa
   cópia: é `gravura.css:3245`, `.tec-no[data-situacao="pronto"] .tec-medalha` (anel + desfoque de 14 px), o nó
   "pronto" da **trilha antiga de técnicas** (`tecnicas.js`), que só desenha com `FEATURE_ARVORE=0`; com a Árvore
   ligada (padrão desde o PR6) ninguém vê. Também não é seleção, é estado "pronto": ficou fora. Atrás dele a fila
   segue com #eee2c6, o halo de legibilidade do nome do nó (`.tec-no-nome`, text-shadow cor do papel), que não é
   enfeite. Ou seja: a contagem de dark-glow por página não serve como régua de "acabou"; a régua desta frente é a
   regra de seleção, conferida por teste e pelas medidas acima. Se a mesa quiser o detector zerado, o caminho é
   limpar o CSS da trilha antiga numa frente própria (ou quando ela for aposentada), não aqui.

## Divergências do brief / do plano

1. **Espaço escolhido da Mochila (passo 1b) fica latão, não carmim.** O brief pede filete carmim na seleção. Aqui o
   `--carmim` do tema claro dá ~2:1 sobre o fundo quase preto do inventário, abaixo dos 3:1 de um indicador
   (WCAG 1.4.11). Sai o halo (o que a decisão ataca), fica o filete de 2 px no latão fixo da prancha.
2. **36 achados, não 38.** O plano cita 38; os 2 de `arvore.css:157,186` já tinham saído com o #433.
3. **O detector não zera o dark-glow** (resíduo 3): o passo 1 tira o halo de seleção que o plano apontou, mas a
   linha "dark-glow #a8822a" continua no relatório, por causa da trilha antiga de técnicas. Fica nomeado aqui em vez
   de ampliar o escopo para um estado que não é seleção, num caminho desligado.
4. **"Ao vivo" com DOM destampado**: os prints do ponto saem com o `#duelo` aberto à força, porque montar um duelo ao
   vivo com duas contas só para o print não muda nada no CSS conferido.

## Ambiente

- O `/tmp` desta VM é tmpfs de 512 MB, dividido com outras sessões. A primeira rodada do pytest da vizinhança
  encheu o disco ("database or disk is full", 69 falhas e 171 erros, todos disso) e derrubou o servidor no meio dos
  últimos checadores. Refeito com TMPDIR em disco (`../f4e-tmp`) e servidor novo.
- duelo-cabecalho deu exit 1 com 0 FALHA duas vezes por motivos de ambiente: na 1ª o servidor caiu (timeout de 50 min);
  na 2ª o `page.goto` estourou 10 s com o pytest `-n 4` ocupando a CPU (intermitência já conhecida). Com a CPU
  livre, passou nas duas rodadas seguintes, 216 OK e 0 FALHA em cada.
