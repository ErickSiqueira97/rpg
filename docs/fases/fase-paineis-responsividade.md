# Fase — Painéis dentro da tela: a Aparência cortada e a página "descendo"

Relato do Erick (21/12 23:43, jogando): print do painel **Aparência** aberto mais largo que a
tela do celular, cortado dos dois lados, com a página de trás rolando por baixo. Palavras dele:
"Essa aparência bugou, rever a responsividade para não ficar descendo o site, isso ocorre em
todas as telas".

## Diagnóstico (causas provadas com medida, Playwright em 360×640, 412×892 e 1366×768)

Três defeitos, todos no painel Aparência — e a varredura de todos os outros painéis provou que
a classe NÃO está espalhada: menu da conta, sino de avisos, Loja, Perfil, Feedback, Termo,
Confirmar, Ficha (folha e gaveta), folha de técnicas e mapa em tela cheia passaram em todos os
critérios nos três tamanhos. Só a Aparência falhava — em 33 das 312 medições da varredura.

1. **Âncora errada (o corte horizontal).** O painel é `position: absolute` e a âncora dele era o
   `<details class="aparencia">` (styles.css: `.aparencia { position: relative }`): uma caixinha
   de ~77 px (a largura do texto "Aparência") encostada à esquerda da barra na tela de entrada.
   As regras que ancoram o painel na barra (ux.css) só valiam com o menu da conta visível
   (`:has(.menu-conta:not([hidden]))`). Fora do estado logado:
   - no celular, a regra de centrar (`right: calc(50% - min(12rem, 50vw - 0.5rem))`, ux.css)
     resolvia o 50% contra os 77 px do `<details>`: `right` usado = **−133 px** e o painel de
     344 px abria em **[−117..227]** numa tela de 360 (medido; a 412: [−137..247]);
   - no computador, o `right: 0` colava a borda direita do painel na borda direita do
     `<details>` (a 106 px da esquerda): painel de 608 px em **[−502..106]** numa tela de 1366.
2. **A página "descendo".** Era desenho, não acidente (UX-4): com o painel aberto, a barra
   ganhava `margin-bottom: var(--aparencia-altura)` (ux.css) e o app.js media a altura do
   painel nessa variável — o documento crescia exatamente a altura do painel (**+370 a
   +621 px** medidos, em TODOS os estados, inclusive logado) e o fundo rolava livre por trás.
3. **Sem teto de altura.** O painel não tinha `max-height` nem rolagem própria: a aba Voz
   (615 px) estourava o rodapé do celular de 640 (fundo do painel a 675/691 medidos).

## A correção (ux.css + app.js; bumps de versão e o pin do app.js acompanham)

- **Âncora única na barra:** `body > .barra-superior { position: relative }`,
  `.aparencia { position: static }` e o painel com `top: calc(100% + 0.3rem); right: 0` — sem o
  portão do menu da conta. A barra vai de fora a fora; o `<details>` não é mais bloco
  posicionado de nada (a lista do menu da conta e o selo do sino têm suas próprias âncoras,
  conferidas).
- **Celular:** a fórmula de centrar vira `left: -0.5rem; right: -0.5rem; width: auto` contra a
  barra (que fica a 1rem de cada borda da página): o painel abre a 0.5rem das bordas da tela,
  com a mesma folga dos dois lados — medido [8..352] a 360 e [8..404] a 412.
- **Camada de verdade:** saem as duas regras de `margin-bottom` e a medição
  `--aparencia-altura` do app.js (fica só o reacender dos chips ao abrir/trocar de aba, que
  dividia a mesma função). O painel ganha `max-height: calc(100dvh - 5.5rem)` com
  `overflow-y: auto` e `overscroll-behavior: contain`, e o fundo trava com
  `html:has(.barra-superior .aparencia[open]) { overflow: hidden }` — o mesmo padrão das
  gavetas (gravura.css, "4c").

## Verificação

- `scripts/ux/checar-paineis.mjs` (novo): abre de verdade cada painel/modal nos três tamanhos
  e exige — documento sem transbordo horizontal, caixa do painel inteira na viewport, nada
  visível fora da tela sem caixa que recorte, página de trás sem crescer, fundo travado/modal.
  **Antes: 33 falhas, todas na Aparência. Depois: 279 OK, 0 falhas.**
- Capturas antes/depois do Aparência (Visual e Voz) em 360×640 e 412×892.
- Vizinhança: checar-termo-a1, checar-aventuras e checar-herois-tecnicas (os do CI que
  exercitam a barra) verdes; testes JS 306/306; pytest da suíte; ruff limpo; catraca exit 0.

## Coordenação

- A frente do termo de conduta (#386) mexe no bloco `#auth-form` do gravura.css e no bump do
  gravura.css no index.html — esta frente não toca gravura.css e bumpa ux.css/app.js (linhas
  diferentes do mesmo index.html; o pin `app.js?v=` em tests/test_ajustes_turno_v98.py sobe
  junto, como manda a casa).
- A frente da Loja (#381) é dona do dialog.loja: a Loja foi MEDIDA aqui (dentro da tela nos
  três tamanhos) e não foi alterada.

## Rebase na main 59c3473 (22/12/2026, cura do #389)

- Base nova: `59c3473` (main com #381, #387, #369, #382, #397, #398, #399 e o bot do Discord).
- Conflitos e resolução (união das intenções, nada da main apagado):
  - `static/ux.css` — o bloco da Licença no canto inferior direito (rodapé fixo, da main) fica
    inteiro; logo depois entra a Aparência como camada (sem as duas regras de `margin-bottom`
    com `--aparencia-altura`, que este PR aboliu; com `max-height` + rolagem interna e o fundo
    travado por `html:has(...)`).
  - `static/index.html` — `duelos.js?v=36` da main.
  - `static/changelog.html` — `gravura.css?v=114` da main.
  - O commit "Teste: acompanha o app.js?v=115" saiu vazio (a main já tem o mesmo pin).
- Pins `?v=`: ficam os da main — `ux.css?v=15`, `app.js?v=115` (index.html e changelog.html).
  Sem bump novo: o servidor troca todo `?v=` pelo hash do conteúdo na entrega
  (`app/estaticos.py`), então o número escrito à mão não é o que derruba o cache.
- Re-verificação: pytest de aparência/abas, ux4_secundarias, ajustes_turno_v98, cota_estaticos e
  grupo_topo — 62 passed; ruff limpo; catraca exit 0; `checar-paineis.mjs` — 279 OK, 0 falhas.
