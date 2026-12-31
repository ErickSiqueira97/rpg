# F4e — brilho, pulsação e mola (frente anti-"cara de IA")

Branch `caju/f4-brilho-mola`, criada da main `88792a4d` (#492). Conta 3, 24/12/2026.

**Decisão do Erick (ligação de 23/12/2026, plano `refatoracao-sem-cara-de-ia-23-12/plano.md`, seção
"Decisão F4e"):** APROVADO o recomendado. O halo dourado de seleção sai e vira filete carmim. O ponto
"ao vivo" fica aceso, sem pulsar. Mola e elástico ficam só na cerimônia.

**Fora do escopo (F4f, decisão do Erick):** o papel pautado e a faixa da cor do rank FICAM.

## Base medida (Impeccable estático, `detect --json static/`, na main 88792a4d)

36 achados (o plano cita 38; os 2 de `arvore.css:157,186` saíram com o #433). Os da F4e são estes:

| Padrão | Onde | Origem real |
|---|---|---|
| dark-glow #a8822a | index, changelog, privacidade, excluir-conta, admin, art/ancora | uma regra só: `#lobby .card-personagem.selecionado` em `gravura.css` (todas as páginas carregam a gravura) |
| dark-glow #3c230a | art/inventario-ancora.html | `<style>` da própria página |
| dark-glow #e9c97b (text) | mesa-prototipo.html | `mesa/mesa.css:52`, `.mesa-2d-dado.destaque` (dado 2D) |
| pulsing-dot | index, changelog, privacidade, excluir-conta | `ux.css`, `.ao-vivo::before` |
| bounce-easing | gravura 2459/2500, mesa 225/340, pos-partida 53/57, recompensa 32/34 | ver item 4 |
| side-tab | `mesa/mesa.css:171` | `.mesa-faixa`, barra de 4 px à esquerda numa caixa de raio 8 px |
| dark-glow #0a1e28 (renderizado, tela 22) | `.loja-miniatura-mesa` | vinheta interna colorida do tabuleiro "convés" (`mesa/mesa.css`) |

## Passos (checkpoint vivo)

- [x] 1. Seleção do herói: borda `--carmim` + filete interno de 1 px no mesmo token, sem halo (`47eee18a`).
  Saíram também a regra duplicada e morta de `gravura.css:719` e a animação `brilho-ouro` de `ux.css`
  (o mesmo halo, animado para quem aceita movimento; os prints com movimento reduzido não a mostravam).
- [x] 2. Miniatura da Loja: a moldura de cada tabuleiro virou `--mesa-moldura` em `mesa/mesa.css` (mesmo
  valor computado na mesa do jogo); a miniatura usa só a moldura, sem a vinheta borrada (`727587f8`).
- [x] 3. Ponto "ao vivo" aceso e parado, nos dois temas e com qualquer preferência de movimento (`727587f8`).
- [x] 4. Mola só na cerimônia (`185ea0cb`). Régua: cerimônia é o momento raro e conquistado; UI comum é o
  que sai em toda rolagem, compra ou resultado, e passa a `ease-out` (o easing mais usado da casa).

  | Onde | O que é | Veredito |
  |---|---|---|
  | `gravura.css` `.mesa-placar-selo` | selo Acerto/Erro de toda rolagem | comum → `ease-out` |
  | `gravura.css` `.celebracao-selo` | compra e Diamantes | comum → `ease-out` |
  | `gravura.css` `.celebracao-selo[data-tipo=nivel/critico]` | subir de nível, 20 natural | cerimônia, mola fica |
  | `mesa.css` `.mesa-destaque` | destaque de toda rolagem | comum → `ease-out` |
  | `mesa.css` momento do crítico | 20 natural | cerimônia, mola fica |
  | `pos-partida.css` `.pp-entra` | placar de pontos de todo duelo | comum → `ease-out` |
  | `pos-partida.css` `.pp-subiu .pp-emblema` | subir de divisão | cerimônia, mola fica |
  | `recompensa.css` `.rec-item` comum/incomum/raro | item de toda missão | comum → `ease-out` |
  | `recompensa.css` `.rec-item` épico/lendário/mítico | item raro de verdade | cerimônia, mola fica |
  | `recompensa.css` `.rec-nivel` | subida de nível | cerimônia, mola fica |
- [x] 5. side-tab da `.mesa-faixa`: barra de 4 px à esquerda → filete de 1 px em volta no mesmo tom; altura
  +2 px para as três linhas seguirem inteiras (`b26bd8d8`). Pins: gravura v122, ux v24, mesa v24.
- [x] 6. Páginas internas. `art/ancora.html` e `art/inventario-ancora.html` são pranchas de referência de
  arte, sem link no jogo nem em teste: protótipo morto, **não mexi**. O glow de `ancora.html` vinha da
  `gravura.css` (a seleção do passo 1) e some junto; o de `inventario-ancora.html` (#3c230a) é do `<style>`
  da própria prancha e fica. `mesa-prototipo.html` é página de bancada da mesa de dados
  (`docs/mesa-de-dados.md`), sem link no jogo: não mexi na página (só o pin, pela régua de versão única).
  O glow que o detector vê nela vem de `mesa/mesa.css:52` (`.mesa-2d-dado.destaque`, o dado 2D do
  aparelho sem WebGL): é destaque do resultado do dado, não halo de seleção, então ficou fora da decisão.
  Vai para o RESUMO como resíduo.
- [x] 7. Provas (`~/workspace/orquestracao-claude/f4e-provas/`): 27 prints antes (base 88792a4d) e 27 depois nas 3 telas,
  com as medidas computadas; checar-ci com axe 239 OK / 0 FALHA (igual à base); testes de tela do job do CI com 0 FALHA;
  stylelint de tokens igual à base nos 5 CSS; ruff limpo; catraca verde; pytest da vizinhança 1862 passed.
  Impeccable estático 36 → 28 (pulsing-dot 4 → 0, side-tab 1 → 0, bounce 8 → 5, só cerimônia). **Correção do passo 6:**
  o glow #a8822a de `ancora.html` e das páginas estáticas não sumiu do relatório. O detector mostra um glow por página
  e o seguinte da fila é `gravura.css:3245`, o nó "pronto" da trilha antiga de técnicas (só com `FEATURE_ARVORE=0`),
  que não é seleção: ficou fora e está nomeado no RESUMO.
- [x] 8. RESUMO.md: passos, vereditos, provas com números, resíduos e divergências.
