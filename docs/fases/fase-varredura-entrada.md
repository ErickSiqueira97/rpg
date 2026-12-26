# Fase — Varredura Visual, cartão 205: Entrada com cara de jogo

**Achado:** seção "Entrada" de `varredura-visual-resultado.md`. Quarto (último) cartão da cadeia
`app.js`/`index.html`/JS de tela (194 → 188 → 198 → 205). Não toca `gravura.css` nem `ux.css`.
Branch empilhada sobre o 198 (que está sobre 188 e 194): mesma cadeia, mesmo teto de peso.

## Checkpoint vivo

- [x] 1. Leitura dos prints e mapa das causas (abaixo).
- [x] 2. Peso: abrir folga (a primeira tela estava a 21 B do teto) — `8ac8db11`, −947 B.
- [x] 3. Validação própria em português (Entrada e Amigos), sem balão nativo.
- [x] 4. Entrada sem quadrado dentro de quadrado; Aparência em painel único — **para a mesa**: a causa
  inteira está em `gravura.css`/`ux.css`, que não são desta cadeia (ver "Para a mesa").
- [x] 5. Aparência das páginas internas sem flutuar por cima do texto.
- [x] 6. Testes focados, prints A/B nas 3 réguas, saldo de peso, relatório e op na fila.

Retomada (26/12): a sessão anterior morreu no reboot da VM das 03:27 UTC com os passos 3 e 5 escritos e
sem commit. O código foi revisto e mantido; uma correção nova: a busca do "primeiro campo inválido" olha só
`input`/`select`/`textarea`, porque um `fieldset` também casa com `:invalid` e calaria o aviso. As fotos
"depois" foram tiradas de novo, porque as antigas eram de antes da última mudança no `app.js`.

## Causas

1. **Balão nativo em inglês ("Please fill out this field.")**: os formulários da Entrada (`#auth-form`)
   e de Amigos (`#amigos-form`) usam `required`/`minlength` e deixam o navegador validar; o texto do
   balão vem da língua do navegador, não da página.
2. **Formulário cru, quadrado dentro de quadrado**: a moldura dupla em volta do formulário e os campos
   com borda própria dentro dela.
3. **Aparência caixa dentro de caixa dentro de caixa**: painel com borda, as abas Visual/Dados e
   som/Voz num grupo com borda, e os chips com borda dentro; os chips quebram linha e sobram à direita.
4. **Aparência das páginas internas** (Privacidade, Changelog, Excluir conta): é outro painel, com
   Tinta e Modo escuro, em `position: absolute` (`styles.css:171`), e por isso abre por cima do texto.

## Correção

1. **Peso** (`8ac8db11`): os ícones de Discord e WhatsApp do saguão passam a reaproveitar o desenho que já
   está na Entrada (`<use href="#ic-discord">`), em vez de repetir o caminho do SVG. −947 B no `index.html`.
2. **Validação em português** (`static/app.js`, um ouvinte de `invalid` para a página toda): o balão do
   navegador é barrado (`preventDefault`) e sai um aviso no padrão do jogo, um por envio, para o primeiro
   campo com problema: "Preencha o campo “Usuário”.", "Use pelo menos 6 caracteres no campo “Sua senha”."; o
   aviso próprio do usuário (`setCustomValidity`) continua valendo. O texto vai para a linha de aviso do
   formulário (`[role=alert]`, o `#auth-erro` da Entrada); sem ela, vai para a linha de status (Amigos); dentro
   de diálogo, logo abaixo do campo (`.campo-erro`). O campo ganha `aria-invalid` e foco, e o aviso sai quando
   o jogador volta a digitar. Vale também para Biblioteca, Desafio e o diálogo de Feedback, que usam
   `required`. A ficha usa `novalidate` e não chama a validação, então fica igual.
3. **Aparência das páginas de texto** (Privacidade, Changelog, Excluir conta): `class="aparencia aparencia-pagina"`
   e uma regra em `styles.css` que abre o painel no fluxo (`position: static`, sem borda, sombra nem fundo):
   Tinta e Modo escuro numa linha só, que empurra o título em vez de cobri-lo.

## Para a mesa (fora dos meus arquivos)

- **Formulário da Entrada, quadrado dentro de quadrado:** a moldura dupla é `gravura.css:668-674` (`#auth-form`:
  `outline` + duas sombras `inset`) e a borda de cada campo é `gravura.css:2584-2590`. Para o padrão da Regra
  10, uma das duas sai: a moldura do formulário (preferível; os campos são as folhas).
- **Aparência caixa dentro de caixa dentro de caixa:** borda do painel em `gravura.css:1040-1043`, borda do grupo
  de abas em `ux.css:2770` (`.aparencia-abas` com `border-width: 1px`) e borda de cada chip. A sobra à direita
  dos chips (Tinta quebra 3+1 no 412) vem do `flex-wrap` de `ux.css:786`; uma grade de 2 colunas fecha a
  simetria. As abas já perdem a borda no desktop (`ux.css:2799`); falta o mesmo no celular.

## Provas

- Medidas (`tmp-varredura-c3/provas/c205-{antes,depois}/medidas.json`), nas 3 réguas: antes, todos os
  `invalid` passavam ao navegador ("Please fill out this field.", "Please lengthen this text to 6
  characters or more…"), sem aviso na página; depois, todos barrados e o aviso em português no lugar. Páginas
  de texto: antes, painel `absolute` com fundo em 216 px (191 no desktop) sobre um título em 64 px; depois,
  `static`, título empurrado para 132 px, nada coberto.
- Prints A/B: `auditoria-141-sprint/prints-extra/fix-entrada-{antes,depois}-*` (48 arquivos).
- Testes: 114 pytest focados (aparência, design, privacidade, excluir conta, textos, peso, feedback, segurança
  da conta, amigos, CSP de estilo, JS da mesa) verdes; JS 397/397; `checar-ci` "Tudo certo";
  `checar-termo-a1` 33 OK; catraca sem piora.
- Peso da primeira tela: **245.162 B** (teto 245.760). Contra o 198 (245.739 B): **−577 B**.

