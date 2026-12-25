# Exceções registradas do `static/ux.css`

Fecho da F3 (cartão 119, cartão-mãe 108): os residuais do `ux.css` depois dos PRs #529/#532/#533.
O que sobrou na folha é desenho, geometria de layout, falso positivo do plugin (`calc()` e
`color-mix()` feitos só de tokens) ou medida de interface que não tem passo a ≤1,6px e fica
**com dono** até a mesa decidir. Nada disso se migra à força: se classifica e se registra aqui.
Este registro não é brecha pra copiar o valor em outro lugar (Padrão anti-IA, §6).

Há dois registros, e os dois valem:

1. **Este documento**: a lista completa, por grupo, com função, contagem, seletores e motivo.
2. **O override da trava**: `scripts/anti-ia/stylelint-tokens.config.cjs`, bloco `excecoesUx`,
   aplicado só a `**/ux.css`, no mesmo mecanismo do `excecoesGravura` (propriedades concretas
   disjuntas, valor nomeado por propriedade). Cada bloco de lá aponta pra seção daqui (§ U1–U14).
   A regra **não** foi desligada pro arquivo: um valor que não está na lista continua acusando,
   mesmo numa propriedade vizinha (provado com um arquivo `ux.css` de teste: `margin: 0.15rem`,
   `gap: 0.85rem`, `outline-color` com a mistura do § U12, `color: #fff`,
   `border-top-left-radius: 999px` e `padding: 0.7rem` acusam; os valores nomeados passam).

## Como as contagens foram medidas

- **Base:** head `87986fc1`, `static/ux.css` com 2.996 linhas. O stylelint da casa dava **135
  achados**.
- **Pedaço:** o plugin acusa só o 1º valor fora do token em cada declaração. Pra contar todos, os
  pedaços já vistos foram exceptuados e o stylelint rodou de novo, até não aparecer pedaço novo
  (método do #537). Na base: **140 pedaços**.
- **Trocas diretas** (fora deste registro, já no código): 23 pedaços viraram token. Quatro deles
  viraram sangria/soma de token (`calc(-1 * var(--espaco-*))`, `calc(var(--toque) + var(--espaco-minimo))`)
  e entram no § U7. Detalhe no corpo dos commits "F3 ux.css residuais 1–3".
- **Depois:** 121 pedaços em 66 pares (propriedade, valor), todos nos § U1–U14. Rodando o
  stylelint da casa no arquivo, sai **0 achado**.
- Ferramentas (fora do repositório): `tmp-testes/exc/fer/esgotar.py` e
  `ux-residuais-provas/cls/classificar.py`.

## Grupos (override da trava, § U1–U14)

| § | Grupo | Pedaços | Valores nomeados |
|---|---|---:|---|
| U1 | micro-espaço | 15 | `0.1rem` `0.12rem` `0.125rem` |
| U2 | 1,25rem (com dono) | 10 | `1.25rem`, `calc(1.25rem + env(safe-area-inset-bottom))` |
| U3 | respiro de página acima da escala | 5 | `2rem` `2.5rem` `3rem` |
| U4 | reserva de layout | 3 | `padding-bottom` `3rem` e `calc(4.6rem + env(...))`, `padding-left` `1.2rem` |
| U5 | geometria de layout e de arte | 8 | `10%`, `calc(50% - min(17rem, 35%))`, `-0.7rem`, `-12%` `-35%` |
| U6 | medida relativa à letra | 2 | `font-size: 0.9em`, `padding: 0.4em` |
| U7 | token composto | 23 | 10 `calc()` só com tokens, `env()` e sangria `-1 * var()` |
| U8 | fonte fluida | 2 | 2 `clamp()` de `font-size` |
| U9 | círculo | 26 | `border-radius: 50%` |
| U10 | moldura e forma | 4 | `border-radius` `2px` `0.3rem`, `margin: -1px` |
| U11 | pílula residual (com dono) | 10 | `border-radius: 999px` |
| U12 | mistura só de tokens | 7 | 7 `color-mix()` sobre `var()`/`currentColor` |
| U13 | rótulo comprimido (com dono) | 1 | `font-size: 0.6875rem` |
| U14 | medida do HUD fixada por teste (com dono) | 5 | `gap` `0.2rem` `0.3rem` `0.45rem`, `padding` `0.85rem` `0.15rem` |
| U15 | geometria do cartão de Visuais da Loja (cartão 74) | 8 | `margin` `0.6rem`, `padding` `0.2rem` `3.3rem` `2.2rem` `3rem` `1.8rem` `0.6rem`, `padding-bottom` `calc(var(--espaco-minimo) - 2px)`, `border-radius` `0.6rem` |
| | **total** | **121** | |

### U1 · micro-espaço

- **Função:** o fio entre a letra e o vizinho: a dica do fólio, o parágrafo da opção da ficha, as
  bolinhas do carrossel, o retrato do placar, a carta do Bestiário, o saldo da moeda no celular.
- **Seletores:** `.tela-jogo .jogo-folha-botao` (`padding-inline`, ≤30rem), `.gravura .folio-dica`,
  `.gravura .arquetipo-cartao`/`.classe-cartao` (`gap`), `.gravura #ficha .catalog-option p`,
  `#ficha-dialog .frontispicio h2`, `#lobby .carrossel-bolinhas` (`margin-top`),
  `#duelo .placar-retrato.placar-retrato` (`0.125rem`), `#perfil-bestiario .bestiario-carta`,
  `#grupo-mesa .saguao-assento-botao`, `body > .barra-superior .moeda-saldo` (`0.12rem`) e
  `.hud-moedas` (`gap`, ≤30rem), `#loja-dialog .loja-abas.abas-pilula > [role="tab"]`,
  `.gravura .saguao-ranqueado-vale`, `#lobby #duelos .treino-caderno`,
  `.avisos-eventos .pendencia:first-child`.
- **Motivo:** abaixo do menor passo (`--espaco-minimo`, 4px). Subir até ele muda de 2 a 2,4px,
  acima do teto de 1,6px. Mesmo grupo do § B1 do gravura.

### U2 · 1,25rem (com dono)

- **Função:** respiro de painel e de diálogo (`.tela-jogo .coluna-painel` no desktop,
  `dialog.folha-baixo`, `#ficha-dialog form`, `dialog.perfil` no celular com a área segura) e vão de
  componente (`.gravura .cartao-heroi`, `.mp-tela-corpo .mp-legenda`, `.tecnicas-hub .tec-colunas`,
  `#duelos .desafio-recentes`, `.aparencia-painel`/`.aparencia-secao` no desktop).
- **Motivo:** 1,25rem (20px) cai a 4px de `--espaco-amplo` e de `--espaco-largo`; arredondar é
  mudança visual. É o mesmo par B2/B3 do gravura e fica **com dono até a mesa decidir** entre um
  passo novo na escala e o arredondamento com prova visual.

### U3 · respiro de página acima da escala

- **Função:** a abertura do auth no desktop (`.gravura#auth`, `margin: 3rem auto 2.5rem`,
  `column-gap: 3rem`), as colunas do changelog (`gap: 2rem`) e a barra do hub (`gap: 2.5rem`).
- **Motivo:** o Padrão (§1) aceita espaço acima de 1,5rem como respiro de página; a escala para em
  `--espaco-largo`.

### U4 · reserva de layout

- **Função:** o fim da página da mesa fica livre do "Licença SRD" fixo (`#grupo-mesa`,
  `padding-bottom: 3rem`), a barra fixa da loja de runas no celular
  (`calc(4.6rem + env(safe-area-inset-bottom))`, o mesmo do § B5 do gravura) e o recuo do marcador da
  lista do Caderno de treino (`.treino-caderno-lista`, `padding-left: 1.2rem`).
- **Motivo:** a medida acompanha o vizinho (barra, rodapé, marcador), não um passo de espaçamento.

### U5 · geometria de layout e de arte

- **Função:** o trilho do carrossel que centra a carta e mostra a vizinha (`#lobby .carrossel-trilho`,
  `padding: … 10% …` e `padding-inline: calc(50% - min(17rem, 35%))` no desktop, também com
  `[data-unico]`), o polegar do volume centrado na trilha
  (`input[type="range"]::-webkit-slider-thumb`, `margin-top: -0.7rem`) e o enquadramento do rosto
  dentro do avatar (`.avatar .avatar-rosto > svg`, `#duelo .placar-retrato .retrato > svg`,
  `margin: -12% 0 0 -35%`).
- **Motivo:** é conta de geometria (metade da largura, metade da diferença de alturas, recorte da
  arte), não espaço de componente. Token não expressa proporção.

### U6 · medida relativa à letra

- **Função:** a seta do "personalizar" (`.gravura details.personalizar > summary::after`,
  `font-size: 0.9em`) e o selo do rank na missão (`#jogo .gancho-rank`, `padding: 0 0.4em`).
- **Motivo:** o Padrão (§1) aceita `em`; a marca acompanha o corpo do texto em que está.

### U7 · token composto

- **Função:** soma de tokens com a área segura do aparelho (`#jogo #acao`, `.coluna-painel` no
  celular, `dialog.confirmar`, `dialog.folha-baixo`, `dialog.mp-tela-cheia .mp-tela-topo`), sangria
  negativa de token (`.acao-ajuda > summary`, `.folha-fechar`, `.arquetipos-rapidos`, o seletor de
  raça da ficha, `.loja-moeda-ajuda`, `.folha-baixo-topo` no desktop e no celular,
  `.loja-miniatura` dos encaixes, `.gravura .tec-topo .tec-voltar`, `#jogo .bestiario-aviso`), soma
  de dois passos (`.retorno-diario`, `.herois-amigos`, `.card-personagem` no celular, o hub de
  Técnicas no desktop, `.inv-arranjo`, `.tec-col-detalhe`) e a reserva das setas do carrossel
  (`#lobby .carrossel-bolinhas`, `calc(var(--toque) + var(--espaco-minimo))`).
- **Motivo:** o Padrão (§1) aceita `var()` dentro de `calc()`. O plugin acusa toda função
  (`ignoreFunctions: false`), então cada `calc()` é nomeado pela string exata. Quatro destas
  strings nasceram nas trocas diretas desta frente (valor igual ou a ≤0,8px do anterior).

### U8 · fonte fluida

- **Função:** o título da missão e da mesa (`:is(#jogo, #grupo-mesa) .topo h1`,
  `clamp(1.1rem, 1.2rem + 0.6vw, 1.7rem)`) e o cabeçalho do perfil
  (`.perfil .perfil-cabecalho h2`, `clamp(1.25rem, 6vw, 2rem)`).
- **Motivo:** fonte display em `clamp()` (Padrão §1). A escala `--fs-*` é fixa.

### U9 · círculo

- **Função:** avatares, retratos, bolinhas e setas do carrossel, polegar do volume, selos, sigilos
  do Bestiário, pontos do changelog e do "ao vivo", a bola da chave ranqueada, a amostra de cor.
- **Seletores (25):** `#jogo .acao-ajuda > summary`, `#jogo .npc-avatar`,
  `.gravura .decisao-numero`, `.gravura .opcao-monograma`,
  `.gravura .regra-curta-icone`, `.aparencia-painel .amostra-bolinha`, `.changelog-versao::before`,
  os dois polegares do `input[type="range"]`, `#lobby .carrossel-seta`,
  `#lobby .carrossel-bolinha::after`, `.bestiario-sigilo` (e o do perfil), `.avatar-conta`,
  `.ao-vivo::before`, `#duelo .placar-retrato` (3), `dialog.loja .loja-moeda-ajuda` (e o `::after`),
  `.avatar .avatar-rosto`, `.avatar-status`, `#grupo-mesa .saguao-mais`, `.chave-ranqueada-bola`,
  `#rk-paleta + .chips-escolha .chip-escolha::before`.
- **Motivo:** o Padrão (§1) aceita `border-radius: 50%` explicitamente (§ B9 do gravura).

### U10 · moldura e forma

- **Função:** a barra fina de XP do HUD (`.hud-xp`, 3px de altura, raio 2px), a bolinha ativa do
  carrossel que se alonga (`#lobby .carrossel-bolinha[aria-current="true"]::after`, raio 0.3rem =
  metade da altura de 0.6rem) e a aba que encaixa no filete (`#perfil-dialog .perfil-abas [role=tab]`
  e as abas do lobby no celular, `margin: -1px`).
- **Motivo:** é encaixe de forma. O único token de raio é `--raio` (8px), maior do que a própria
  barra/bolinha; a aba sobrepõe o traço de 1px (§ B10 do gravura).

### U11 · pílula residual (com dono)

- **Função:** contadores (`.jogo-folha-contador`, `.lobby-abas .contador`, `.avisos-contador`,
  `.contador`, o pendente do `#inicio`), trilhas (as duas do `input[type="range"]`,
  `.chave-ranqueada-trilho`), a alça da folha de baixo (`.folha-baixo-alca`) e os itens do retorno
  diário (`#lobby .retorno-diario li`).
- **Motivo:** o Padrão pede 8px em chips, sem pílula residual. Trocar é mudança visual, fora desta
  frente. Fica **com dono até a mesa decidir** (o mesmo § B11 do gravura). Trilha e alça são forma
  de controle e provavelmente ficam; os contadores são os candidatos à troca.

### U12 · mistura só de tokens

- **Função:** o botão desabilitado (`.botao-selo`/`.botao-contorno:disabled`, `color` e
  `border-color`), o selo do evento (`.aventura-janela-topo small[data-selo]`, sobre `--evento-cor`),
  o ícone da aba ativa do lobby (`fill` em `currentColor`), o anel e o miolo da medalha
  (`.medalha-anel-fundo`, `.medalha-item[data-desbloqueada="true"] .medalha-miolo`) e o assento
  vazio do saguão (`.saguao-mais-vazio`).
- **Motivo:** o Padrão (§1) aceita `color-mix()` só de `var()`/`currentColor` (§ B12 do gravura).
  O miolo dourado é da medalha **desbloqueada** (conquista, Regra do Dourado §2); não doura nada
  novo.

### U13 · rótulo comprimido das sete abas (com dono)

- **Função:** em telas de até 26rem (360px), as sete abas do lobby têm ~51px cada e o rótulo encolhe
  pra 11px pra caber inteiro (`#lobby .lobby-abas [role="tab"] .lobby-aba-rotulo`).
- **Motivo:** é medida de interface, mas nenhum passo `--fs-*` cabe: `--fs-xs` (12px) é a menor e
  pode cortar o rótulo. Trocar pede prova visual em 360px. Fica **com dono (frente do lobby)**.

### U14 · medida do HUD fixada por teste de feedback (com dono)

- **Função:** turnos e moedas da barra superior: `.hud-chip` (`gap: 0.45rem`, `padding: 0 0.85rem`,
  e `0 0.15rem` no celular), `.hud-moedas` (`gap: 0.3rem`) e `.moeda-saldo` no celular
  (`gap: 0.2rem`).
- **Motivo:** cada um fica a ≤1,6px de um passo, mas a declaração inteira é pinada por texto em
  `tests/test_hud_chips.py` e `tests/test_saldo_moeda.py`, que registram o feedback de 21–22/12
  ("estão muito pequenos"). O PR 3 do ux.css (#533) já os deixou literais pelo mesmo motivo. Mudar
  pede mexer no teto do feedback; fica **com dono (frente do HUD)**.

### U15 · geometria do cartão de Visuais da Loja (cartão 74)

- **Função:** o bloco do cartão 74 no fim do `ux.css` (Loja → Visuais): o respiro sob a régua de
  filtros (`#mesa-filtros.loja-filtros`, `margin: 0 0 0.6rem`), o respiro interno do filtro
  (`padding: var(--espaco-minimo) 0.2rem` — o 0,2rem é o par horizontal), as reservas da prévia
  do cartão (`.loja-miniatura`, `padding: 3.3rem var(--espaco-grupo) 2.2rem`; `.loja-miniatura-mesa`,
  `padding: 3rem 0 1.8rem`) e a etiqueta do nome (`.loja-cartao-nome`, `padding: 0.12rem 0.6rem` —
  o 0,12rem é o § U1 — e `border-radius: 0.6rem`).
- **Motivo:** são medidas do desenho da fase (docs/fases/fase-mesa-tabuleiro-qa.md): o topo da
  prévia reserva o lugar da etiqueta do nome e o pé, o do selo do preço; nenhum passo da escala
  F3.0 representa 3,3rem/3rem/2,2rem/1,8rem/0,6rem/0,2rem sem mudar o desenho aprovado pelo QA
  do Erick. Os valores que tinham token exato migraram na publicação (`0.25rem` →
  `var(--espaco-minimo)`; `0.5rem` → `var(--espaco-grupo)`). O `calc(var(--espaco-minimo) - 2px)`
  do `padding-bottom` do filtro escolhido entra nomeado porque o plugin não enxerga através do
  `calc()` com literal — o valor é o token menos a borda de 3px que entra no lugar da de 1px.
  O resto fica **com dono (frente da Loja)** até a mesa decidir passo novo.

## `.carta-nevoa` (cartão 131, anti-spoiler)

`#lobby .carta-nevoa` (linha 1079) só declara `position`, `inset`, `background` (gradiente com
`rgb()`) e `pointer-events`, que a régua de tokens não mede. Nenhum pedaço dela apareceu no
inventário; a regra não foi tocada nem exceptuada.

## Fora do registro

Nada: o stylelint da casa no `static/ux.css` sai com **0 achado**.
