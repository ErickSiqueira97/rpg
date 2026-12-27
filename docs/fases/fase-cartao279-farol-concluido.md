# Cartão 279: Farol concluído não revela o chefe nem as opções da caixa

Achado do trio QA (Sol, 26/12; registrado em `noite-25-12-relatorio.md`): com o Farol de Véspera **já concluído**,
a tela revela o chefe e as opções da caixa (o destino final). O #572 (cartão 159) cobriu Ideias, objetivos e banner
**antes** da revelação; o estado concluído ficou de fora. Parente do 131 (#516), sem duplicar.

Branch `conta3/cartao279-farol-concluido`, base `origin/main` b1a51055.

## Plano

1. Reproduzir pela API (roteiro do Bambu até o fim) e registrar o que vaza e por qual caminho.
2. Corrigir na causa: o Farol concluído mostra o estado de concluído, sem chefe nem opções.
3. Conferir que quem ainda não concluiu não perde nada do fluxo normal.
4. Testes nos dois estados; vizinhança; `ruff check` e `scripts/catraca.py`.
5. Provas nas 3 réguas (360×640, 412×892, 1366×768) nos dois estados.

## Reprodução (27/12)

O roteiro do Bambu foi jogado pela API até concluir. Depois, as telas foram capturadas com o Playwright num servidor
próprio, em dois estados: uma conta que concluiu o Farol e uma que ainda não jogou. A mesa encerrada também foi capturada.

| Onde | O que aparece | Caminho |
|---|---|---|
| Detalhe do Farol em Aventuras (Histórico e Todas) | "Passar pelo Guardião" (o chefe) e "Decidir o destino da caixa", riscados como cumpridos. Antes de concluir, os mesmos dois aparecem. | `/api/missoes` → `previa.objetivos_publicos`. O corte do 131 só vale para missões com texto em `OBJETIVOS`. O Farol, o Livro do Sal, o Labirinto, a Longa Geada e a Prova ficam fora e listam todos os passos. |
| Diário da missão, "Objetivos da história" | Desde o 1º turno: "Passar pelo Guardião (Galeria da lanterna)" e "Decidir o destino da caixa (Topo do farol). A caixa de Maíra está nas suas mãos: entregue a quem a espera, esconda, abra ou use…" (as opções da caixa). | `pontos.objetivos_da_historia` só guarda o marco "guardado" da régua do Krampus. Ele ignora o marco que o mapa ainda cobre com a névoa. |

O mapa dos dois lugares põe esses passos sob a névoa, e `tests/test_nevoa.py` proíbe esses textos nele. **Causa:** as
listas de objetivos não seguem a névoa do mapa.

Sem vazamento: o Rever solo da missão concluída e o Rever da mesa encerrada (a tela só mostra o que o jogador viveu).
Jogar o Farol de novo depois de concluir também não muda nada: a 2ª corrida mostra o mesmo que a 1ª.

Achados fora do escopo, registrados para a mesa:

- O cartão "O que vem depois" diz "No fundo da caixa, um recibo…" mesmo quando o herói entregou a caixa lacrada. A
  frase é fixa em `data/ganchos.json`.
- No Rever solo concluído, o chip "Falar com Elói Varela" continua ativo no painel.
- O mapa do detalhe concluído diz "0 de 3 objetivos" com os 3 passos riscados.

## Checkpoint

- [x] Branch e documento da fase (este arquivo).
- [x] Reprodução (acima; ferramentas em `~/workspace/orquestracao-claude/cartao279-tmp/`).
- [x] Correção (commits f03f8683 e b5bd119c). `app/mapas.marcos_sob_nevoa` diz quais marcos o mapa cobre com a névoa.
  `previa.objetivos_publicos` troca o passo coberto por "Por descobrir.". `pontos.objetivos_da_historia` dá ao marco
  coberto a régua do marco guardado: a tarefa neutra fica, sem lugar e sem "como". Ele usa o mapa que `mundo_publico`
  já montou. No `aventuras.js`, a missão concluída mostra "Etapa cumprida" no passo guardado.
  A 1ª versão do Diário trocava também a tarefa por "Por descobrir.". Ela apagava os textos neutros escritos de
  propósito (o "alto da serra" da Longa Geada, `test_geada_conclusao`) e foi revista.
- [x] Testes: `tests/test_cartao279_farol_concluido.py` (91 casos) e `tests/js/aventura-objetivos-guardados.test.mjs`
  (3 casos). Contra o `app/` da main (só com o ajudante novo), 50 dos 91 falham. Entre eles está o Diário do 1º turno
  de 41 das 42 missões do catálogo. O teste JS da missão concluída falha com o `aventuras.js` da main. O fluxo normal
  (antes de concluir e em andamento) passa nas duas versões.
- [x] Vizinhança: 74 arquivos, 2921 passaram e 0 falharam no head b5bd119c. JS 481/481. `ruff check` limpo. A catraca
  passa (0 erros de mypy no motor). `checar-aventuras.mjs` contra um servidor com banco novo: 345 OK e 0 FALHA.
- [x] `tests/test_guilda_jornada.py` à parte: 3/3 passaram (4 min).
- [x] Provas de tela nas 3 réguas e nos dois estados: `~/workspace/orquestracao-claude/cartao279-tmp/antes-da-correcao/`
  e `depois-da-correcao/` (cartão, detalhe e Diário).
- [x] 27/12: rebase sobre a main 82c67e8c (#645, depois do #647). O único conflito foi no `docs/mapa-do-que-falta.md`,
  com duas linhas novas de lados diferentes (cartões 290 e 269 na main, 279 aqui). As duas ficam, e a do 279 ganha o
  número do PR (#641). A main não mexeu em nenhum arquivo do `app/` ou do `static/` desta frente. `ruff check` limpo,
  a catraca passa, JS 491/491.
- [x] Vizinhança (74 arquivos + `test_peso_do_front`) sobre a 82c67e8c: 2925 passaram e 0 falharam (18 min).
- [x] A main andou para f5facf28 (#643, folga no peso; #642, PvP) durante a vizinhança. Rebase sem conflito; nenhum
  arquivo em comum fora do mapa. Focados de novo sobre a f5facf28 (peso, 279, novato_fluxo 1 e 2, saga_1512): 156
  passaram. `ruff` e catraca limpos.
- [x] Push 5fbe8224 e CI do PR: 15 verdes e o balanceamento pulado (só roda na main). Merge é do vigia.

## Divergências do plano

- **Escopo maior que o Farol.** A causa é geral. O Diário do 1º turno dava o lugar ou o "como" de passos ainda cobertos
  em 41 das 42 missões do catálogo. Na prévia, também vazavam o Livro do Sal, o Labirinto, a Longa Geada e a Prova, que
  deixa de mostrar "Enfrentar o Boneco de Aferição". A regra nova vale para todas.
- **Decisão para a mesa: o Diário mantém o nome neutro do passo.** No 1º turno, o Diário do Farol mostra "Passar pelo
  Guardião." e "Decidir o destino da caixa.", sem lugar e sem as opções. É a mesma régua do marco guardado (Krampus,
  #480). O Guardião do Farol é nome público desde a abertura. Se a régua do Erick pedir "Por descobrir." também no
  Diário, a troca é uma linha em `pontos.objetivos_da_historia`, mas apaga os textos neutros das outras missões.
- **Testes antigos atualizados (o defeito estava fixado neles).** `tests/test_novato_fluxo_2.py` fixava a prévia que
  vazava, e agora espera "Por descobrir.". `tests/test_playtest_saga_1512.py` (16/12, anterior à névoa de 21/12)
  fixava o lugar de um passo ainda coberto, e agora espera o lugar do passo da vez e o coberto vazio.
- **O que ficou de fora:** os três achados à parte listados acima (a frase fixa do gancho, o chip "Falar com" no Rever
  e o "0 de 3" no mapa do detalhe concluído).
