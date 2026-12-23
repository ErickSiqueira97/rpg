# RESUMO: Árvore sem Via (#464) sobre a main nova, e a Árvore abre centrada no herói

Branch local `caju/464-atualizado` (worktree `rpg-464-centro`), conta 2, saída de `ssh/main` = `8c315458`.
**Sem push e sem PR novo**: a mesa publica por cima do PR #464. Checkpoint: `docs/fases/fase-arvore-464-centro.md`.

## Estado

**Concluído.** 7 commits sobre a main:

| Commit | O quê |
|---|---|
| `b22119bf` | o #464 rebaseado |
| `54a20a67` | a vista inicial centrada no herói |
| `1dbd2e9e` | checador: mede a foto no meio do palco; "toque fora" com folga |
| `9e404125` | servidor: teia mais espaçada; textos das Vias e reserva no estado |
| `5fe9fdc6` | nome sob todos os emblemas, ramo aceso, emblema clicável |
| `5f901f8f` | teste novo `checar-arvore-centro.mjs`; `checar-arvore.mjs` conta 11 selos |
| último | doc da fase e este RESUMO |

## Parte 1: o rebase do #464

- O head do #464 (`2e9163ae`, 1 commit) toca em 4 arquivos: `app/arvore_tela.py`, `scripts/ux/checar-arvore-sem-via.mjs`
  (novo), `static/arvore.css` e `static/arvore.js`. Só o #433 (`5c3c8ce8`) mexeu nesses arquivos depois da base.
- **`static/arvore.js`, em `desenhar()`**: fica a sequência do #433, `ouvirRetrato()` → `enquadrar()` → `observarTamanho()`
  (foto no centro, vista inicial). O `rolarAteATeia()` e o `mostrarCarta()` do #464 antigo saíram, porque o #433 já os
  tinha tirado. Do #464 entram o aviso com `semTecnicas()` ("criado sem Via" / traço Nulo + "estão na Ficha") e a carta
  do nó travado sem o botão sem efeito.
- **`aviso()`**: fica a versão do #433, que já ia no palco e troca o aviso antigo em vez de empilhar. Do #464 entra
  só o comentário corrigido.
- **`static/arvore.css`, `.arv-aviso`**: o #433 tinha o aviso solto no alto do palco; o #464 o queria como faixa
  presa no topo. Ficou a faixa do #464 com os dois ajustes de integração:
  - (a) `padding: 0.6rem calc(var(--toque) + 1rem)`, igual nos dois lados (simetria), para deixar livre a coluna dos
    botões de zoom; e `z-index: 1`, para os botões ficarem por cima da faixa;
  - o `[data-arvore-cheia] .arv-aviso { padding-inline }` do #464 saiu, porque o padding acima já cobre o caso.
  - Painel escuro, selos e foto do #433 seguem intactos.
- **(b) Checador**: `checar-arvore-sem-via.mjs` procura "Bloqueada", não "Travada".
- **`grupo.js` e `?v=`**: não houve conflito. O #464 não toca nesses arquivos nem em nenhum `?v=`, então não houve
  número a escolher.
- **Pendência:** não consegui ler o corpo do PR #464. O `gh` está sem login e a ferramenta do GitHub foi negada.
  Se o corpo listar ajustes além de (a) e (b), eles ainda não foram aplicados.

## Parte 2: por que a Árvore abria fora do centro, e a correção

- **Causa:** não era ordem de zoom/pan nem o resize. A regra da vista inicial do #433 (`enquadrar()` na main, linhas
  710–726) chamava `centrarEm(meio.cx, meio.cy, k)`, em que `meio` é o centro da caixa dos nós da primeira camada da
  Via do herói (`comecoDoHeroi()`). Essas raízes ficam todas num setor só do anel, então a câmera ia até lá e a foto
  (0, 0) caía para o lado oposto. No print de paisagem, ficava no terço esquerdo. O resize só repetia a mesma regra.
- **Correção (`54a20a67`):** `enquadrar()` centra em (0, 0) com `k = max(zoomMin, ZOOM_TOQUE, zoomQueCabe(caixa do
  primeiro anel))`, limitado a `ZOOM_ABERTURA`. A caixa leva os selos das Vias e o nome embaixo (`FOLGA_BAIXO`). O
  `observarTamanho()` refaz a mesma vista se o jogador não mexeu. Se mexeu, o ponto escolhido continua no meio.
  `caixaEmVolta` e o centrar nas raízes saíram.

## Parte 3: desenho da abertura

1. **Espaçamento:** no servidor, `ESPACO` foi de 100 para 108 e o primeiro anel (`RAIO_INICIAL`) de 250 para 300.
   Experimentei 360: a foto e os emblemas ficavam pequenos demais na vista inicial (27 px em 640×360). O selo da Via
   no anel ficou em 30 (era até 34). Os 11 selos ficam num anel de passo igual, girado para o mais perto possível dos
   meios dos setores, porque os setores estreitos deixavam Engenho, Culinária e Energia colados. O anel dos dons foi
   de 110 para 100.
2. **Nome embaixo de todos os emblemas:** os 10 e Qualquer Via, sempre à vista. O tamanho é o da tela: 10,5 px
   divididos pelo zoom (`--arv-k`, posto pelo CSSOM), e de perto nunca menos que 12 unidades do mundo. Nos lados do
   anel (até ~22° da horizontal) o nome vai numa linha; no resto, nome longo quebra em duas ("Qualquer / Via").
3. **Ramo da Via do herói aceso, os outros apagados:** `data-ramo` na raiz e nos nós e fios do tronco do herói.
   - No ramo, os fios e os nós ficam na cor da Via; o travado fica com opacidade 0,85, e o aceso com fio mais grosso.
   - Fora do ramo, nó com 0,28 e fio com 0,22. O que o herói já tem (dip, herança, concedida, suspensa) e o que ele
     toca continuam à vista.
   - Herói sem Via: nada apaga.

## Parte 4: emblema clicável explica a Via

- Cada selo é `role=button`, com área de toque maior que o desenho (raio 42). Toque curto ou Enter abre o painel;
  arrastar começando no selo move a teia, pela mesma regra de 6 px dos nós.
- O painel é o mesmo pergaminho escuro do detalhe da técnica e mostra:
  - o emblema, o nome e "Via de Energia" (ou "Energia sem Via" / "Técnicas de todas as Vias");
  - "A sua Via" / "Aberta para você" / "Outra Via", com quantas técnicas estão acesas;
  - o que ela é, o que faz, o custo e o atributo;
  - **na Via do herói, a reserva dele**: nome e nível de cada círculo, da tabela `TIERS_CIRCULO` do motor (ex.:
    "Plena — círculos I e II no nível 1, III no 3, IV no 5, V no 7, VI no 9");
  - "Voltar à teia". O × e o ESC também fecham.
- O selo aberto fica destacado com aro de ouro grosso e o nome em ouro.
- **De onde vem o texto:** `app/arvore_tela.py::SOBRE_AS_VIAS` é cópia literal da tabela "Vias de Energia" de
  `docs/catalogo.md` (sabor, regra, custo ou fraqueza, atributo). Um teste confere palavra por palavra contra o
  catálogo.

### Vias sem descrição oficial no repo (para a mesa levar ao Erick)

- **Energia (sem Via)** e **Qualquer Via** não estão na tabela do catálogo e não têm "o que ela é" (sabor). O painel
  delas mostra só a regra, que escrevi a partir do motor (`app/arvore.py`):
  - Energia: "O tronco de quem tem reserva de energia e não escolheu Via: sem Via, o herói aprende aqui e em
    Qualquer Via." Vem de `troncos_proprios`.
  - Qualquer Via: "Aberta a todo herói que usa técnicas: aprender aqui não conta como entrar em outra Via, e o
    portão de atributo usa o atributo da Via do herói." Vem de `de_outra_via` e `_atributo_do_tronco`.
  - Vale o Erick aprovar ou reescrever essas duas frases.
- As 9 Vias usam o texto do catálogo sem mudança, que é linguagem de documento. Por exemplo, Engenho diz "armas de
  fogo do SRD" e Transmutação, "círculo N consome N unidades de Matéria". Se o Erick quiser em linguagem de jogador,
  é texto novo dele (não inventei).
- A reserva não é da Via, é da classe. Por isso o painel só a mostra na Via do herói.

## Provas

| O quê | Resultado |
|---|---|
| `checar-arvore-responsiva.mjs` (5 aparelhos × herói/missão + não roubar + não embutir) | **517 OK, Tudo certo** |
| `checar-arvore-centro.mjs` (**novo**; 360×640, 412×892, 1366×768, 640×360, 892×412; tolerância declarada `TOLERANCIA_PX = 2`) | **19 OK, Tudo certo**: foto a 0 px, 0 px do meio em todas; 11/11 selos inteiros; girar sem mexer segue centrado; no celular, depois de arrastar, girar mantém o ponto |
| `checar-arvore.mjs` (semente nova) | **93 OK, Tudo certo** |
| `checar-arvore-sem-via.mjs` (o do #464) | **Tudo certo**: aviso à vista, "Bloqueada" com o motivo, carta sem botão sem efeito |
| `checar-herois-tecnicas.mjs` (do CI) | **108 OK, Tudo certo** |
| pytest, vizinhança (41 arquivos: Árvore, técnicas, pergaminho, estáticos, CSP, cota, hub, mesa) | **603 passed** |
| `test_arvore_tela.py` | 26 passed, com o novo `test_o_painel_da_via_traz_o_texto_do_catalogo_sem_inventar` |
| `ruff check .` | All checks passed |
| `python scripts/catraca.py` | rc 0 (54 funções acima de 12; mypy do motor, 0 erros) |
| `node --test tests/js/*.test.mjs` | 343/343 |

Servidor falso: porta 8799, banco `/tmp/rpg-ux-arv464/rpg.sqlite`, `FEATURE_ARVORE=1`, `CADASTRO_MAX_POR_IP=100`.
Prints em `tmp-testes/arvore-464-centro/` (fora dos commits): abertura nas 5 vistas e painel da Via herói/missão.

### Ajustes de checador, e por quê (nenhuma asserção afrouxada)

- **`checar-arvore-responsiva.mjs`:**
  - O "toque fora" caía a poucos px de um nó, e o touch adjustment do Chromium puxava o toque para o nó (o
    `pointerdown` chegava em `arv-toque`). Reproduzi em 892×412. Agora o ponto vazio exige 24 px de folga em volta.
  - A centragem mede a foto contra o meio do palco (≤ 2 px), no lugar do meio das raízes.
  - Novos: os 11 nomes sem cruzar outro nome ou selo; a opacidade dos ramos; o painel da Via (toque, arrasto, Enter,
    voltar).
- **`checar-arvore.mjs`:** conta 11 selos.
- **`checar-arvore-sem-via.mjs`:** na primeira rodada, um `page.screenshot` estourou 8 s depois de todos os OK; a
  segunda rodada passou inteira. Parece intermitente; o checador não foi mexido.

## Notas para a mesa

- O commit `9e404125` fala em `ESPACO` 112 e anel 360; os valores finais (108 e 300) estão no `5fe9fdc6`.
- No computador, uma janela de 1366 trocada por 768×1366 **depois de um arrasto** volta ao centro. No celular, o
  ponto escolhido fica. Computador não gira, e está fora do pedido, que é a vista de abertura: o
  `checar-arvore-centro` só cobra esse item no celular.
- O `docs/mapa-do-que-falta.md` não tem item da Árvore: não havia o que marcar.
- Este `RESUMO.md` substitui o da frente anterior (#475), que tinha entrado na main.
