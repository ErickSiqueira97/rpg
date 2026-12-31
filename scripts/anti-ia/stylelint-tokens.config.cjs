// Portão de tokens do RPG Multiverso (auditoria total anti-"cara de IA", 23/12/2026).
// Toda cor, raio, espaçamento e família de fonte tem de vir de var(--token).
// Os valores neutros abaixo passam (não são escolha visual).
const neutros = [
  "0", "0px", "0rem", "auto", "none", "inherit", "initial", "unset", "revert",
  "transparent", "currentColor", "currentcolor", "normal",
];

const propriedades = [
  "/^color$/", "/^background-color$/", "/^border(-top|-right|-bottom|-left)?-color$/",
  "/^outline-color$/", "/^fill$/", "/^stroke$/", "/^caret-color$/", "/^accent-color$/",
  "/^text-decoration-color$/",
  "/^border(-top|-bottom)?(-left|-right)?-radius$/",
  "/^(padding|margin)(-top|-right|-bottom|-left|-block|-inline|-block-start|-block-end|-inline-start|-inline-end)?$/",
  "/^(gap|row-gap|column-gap)$/",
  "/^font-family$/",
  "/^font-size$/",
];

const opcoes = (ignoreValues) => ({
  ignoreValues,
  // calc()/clamp()/min()/max() com var() dentro contam como token
  ignoreFunctions: false,
  disableFix: true,
  message: "Fora do token: ${property}: ${value} (use var(--token))",
});

// ---------------------------------------------------------------------------------------------
// Exceções registradas do static/gravura.css (F3 gravura, PR 3, cartão 119).
// Lista completa, contagens, seletores e motivos: scripts/anti-ia/excecoes-gravura.md (o §
// de cada bloco abaixo aponta pra seção de lá). Exceção é VALOR NOMEADO por propriedade:
// valor que não está aqui continua acusando, inclusive numa propriedade vizinha.
// Ficam DE FORA de propósito (seguem acusando, com dono): `.banner-nevoa` `fill: #4a4238`
// (pendência da frente anti-spoiler).
// ---------------------------------------------------------------------------------------------
const excecoesGravura = [
  // § B1 micro-espaço de gravura: abaixo do menor passo (--espaco-minimo 0,25rem = 4px);
  // subir muda 2,4–3,2px, acima do teto de 1,6px. Fio entre letra e filete, não espaço de componente.
  {
    padding: ["0.1rem", "0.05rem", "0.12rem", "2px", "1px", "3px"],
    margin: ["0.1rem", "0.05rem"],
    "margin-top": ["0.1rem"],
    "margin-bottom": ["0.1rem"],
    "margin-right": ["0.05rem"],
    gap: ["0.1rem", "1px"],
  },
  // § B2 respiro 1,25rem de bloco de gravura (folha, fólio, log, painel, diálogo): fica entre
  // --espaco-amplo e --espaco-largo, 4px pra qualquer lado; é a margem da página impressa.
  {
    padding: ["1.25rem"],
    margin: ["1.25rem"],
    "margin-top": ["1.25rem"],
    "padding-left": ["1.25rem"],
  },
  // § B3 1,25rem de componente (botões do auth/lobby, navegação): mesmo valor, mas é espaço de
  // componente. Sem passo a ≤1,6px; arredondar é mudança visual. Fica com dono até a mesa decidir.
  {
    padding: ["1.25rem"],
    "margin-top": ["1.25rem"],
    gap: ["1.25rem"],
  },
  // § B4 respiro de página e cerimônia acima da escala (Padrão §1: espaço acima de 1,5rem),
  // incluída a sangria do colofão (-2,75rem/2,75rem, compensa o padding da folha).
  {
    margin: ["2rem", "2.5rem", "1.75rem", "-2.75rem"],
    "margin-top": ["2rem"],
    padding: ["2rem", "2.75rem"],
    gap: ["2.25rem"],
  },
  // § B5 reserva de layout: espaço guardado pra seta do select, selo/medalha posicionados e
  // barras fixas no celular. A medida é a do vizinho, não um passo de espaçamento.
  {
    "padding-right": ["1.75rem", "5rem", "4.2rem"],
    "padding-bottom": [
      "4.5rem", "55vh", "calc(4.6rem + env(safe-area-inset-bottom))",
      // reserva da barra de ação da mesa em grupo (altura medida pelo grupo.js + folga); a string é
      // pinada por tests/test_regressao_celular.py, por isso o 0.5rem não virou --espaco-grupo.
      "calc(var(--grupo-acao-altura, 13rem) + 0.5rem)",
    ],
  },
  // § B6 medida relativa à letra (Padrão §1: valores em em/lh): marcas ::before/::after,
  // capitular e glifos de lista acompanham o corpo do texto onde estão.
  {
    margin: ["0.4em", "0.1em", "0.08em", "0.12em"],
    padding: ["1.2em"],
    "column-gap": ["0.3em"],
    "margin-top": ["0.5lh"],
    "font-size": ["0.8em", "0.82em", "0.7em", "1em"],
  },
  // § B7 token composto (Padrão §1: var() dentro de calc()): só tokens, área segura do aparelho
  // (env) e sangria negativa de token. O plugin acusa toda função (ignoreFunctions: false).
  {
    padding: [
      "calc(var(--espaco) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-amplo) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-amplo) + var(--espaco-minimo))",
      "calc(var(--espaco-grupo) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-grupo) + env(safe-area-inset-top))",
      "calc(var(--espaco-minimo) + env(safe-area-inset-bottom))",
    ],
    "padding-bottom": [
      "calc(var(--espaco-largo) + env(safe-area-inset-bottom))",
    ],
    "padding-left": ["calc(var(--espaco-amplo) + var(--espaco-minimo))"],
    "padding-right": ["calc(var(--toque) + var(--espaco-grupo))"],
    margin: [
      "calc(-1 * var(--espaco))",
      "calc(-1 * var(--espaco-amplo))",
      "calc(-1 * var(--espaco-compacto))",
      "calc(-1 * var(--espaco-grupo))",
      "calc(-1 * var(--espaco-minimo))",
    ],
    "margin-left": ["calc(-1 * var(--espaco-grupo))", "calc(-1 * var(--espaco-largo))"],
    gap: ["calc(var(--espaco-amplo) + var(--espaco-minimo))"],
  },
  // § B8 proporção de arte: o respiro da gravura dentro do medalhão de Técnica (14% da medalha)
  // e o título fluido da cena (fonte display em clamp, Padrão §1).
  {
    padding: ["14%"],
    "font-size": ["clamp(1.15rem, 5.4vw, 1.5rem)"],
  },
  // § B9 círculo (Padrão §1: border-radius 50%): medalhões, pontos, selos e ícones redondos.
  {
    "border-radius": ["50%"],
  },
  // § B10 moldura: caixa de marco desenhada (2px), quadro pequeno da arte (3px), arco do
  // retrato do mestre (50% 50% 4px 4px / 38% 38% 4px 4px) e a aba que encaixa no filete (-1px).
  {
    "border-radius": ["2px", "3px", "/", "38%", "4px"],
    margin: ["-1px"],
  },
  // § B11 pílula residual (contador do item, alça da folha): o Padrão pede 8px em chips; trocar
  // é mudança visual, fora deste PR. Com dono até a mesa decidir.
  {
    "border-radius": ["999px", "99px"],
  },
  // § B12 mistura só de tokens (Padrão §1: color-mix() só de var()/currentColor): tinta dos
  // medalhões e figuras (raridade, sépia, tinta) e véus de filete. O plugin acusa toda função.
  {
    color: [
      "color-mix(in srgb, var(--tinta) 85%, var(--cor-raridade))",
      "color-mix(in srgb, var(--carmim) 60%, var(--fixo-neve))",
    ],
    "border-left-color": ["color-mix(in srgb, var(--filete) 50%, transparent)"],
    "text-decoration-color": ["color-mix(in srgb, currentColor 45%, transparent)"],
    fill: [
      "color-mix(in srgb, var(--cor-raridade) 34%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 36%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 46%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 48%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 60%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 62%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 64%, var(--papel))",
      "color-mix(in srgb, var(--cor-raridade) 82%, var(--tinta))",
      "color-mix(in srgb, var(--ouro) 55%, color-mix(in srgb, var(--cor-raridade) 40%, var(--papel)))",
      "color-mix(in srgb, var(--sepia) 40%, var(--papel))",
      "color-mix(in srgb, var(--sepia) 45%, color-mix(in srgb, var(--tinta) 36%, var(--papel)))",
      "color-mix(in srgb, var(--sepia) 55%, color-mix(in srgb, var(--tinta) 56%, var(--papel)))",
      "color-mix(in srgb, var(--sepia) 60%, var(--papel))",
      "color-mix(in srgb, var(--sepia) 62%, var(--papel))",
      "color-mix(in srgb, var(--sepia) 70%, var(--papel))",
      "color-mix(in srgb, var(--sepia) 82%, var(--papel))",
      "color-mix(in srgb, var(--sepia) 85%, var(--papel))",
      "color-mix(in srgb, var(--tinta) 36%, var(--papel))",
      "color-mix(in srgb, var(--tinta) 56%, var(--papel))",
      "color-mix(in srgb, var(--tinta) 70%, var(--papel))",
      "color-mix(in srgb, var(--tinta) 80%, var(--cor-raridade))",
      "color-mix(in srgb, var(--tinta) 85%, var(--papel))",
    ],
    stroke: [
      "color-mix(in srgb, var(--cor-raridade) 65%, var(--tinta))",
      "color-mix(in srgb, var(--cor-raridade) 80%, var(--tinta))",
      "color-mix(in srgb, var(--tinta) 80%, var(--cor-raridade))",
    ],
  },
  // § B13 cor do desenho e cor de estado com dono (PRs 1–2, E1/E6): traço da figura, cravo e gema
  // do aro, face do dado e o filete de erro do aviso. Sem --fixo-* igual; não se aproxima.
  {
    stroke: ["#4a2e16", "#1a120a", "#f0d9a0"],
    fill: ["color-mix(in srgb, #fff 30%, var(--papel))"],
    "border-left-color": ["#e07a7f"],
  },
  // § B14 cor de texto sem token (PRs 1–2, E7): rótulos do boneco, ganho/perda, selo crítico.
  // Nenhum --fixo-* igual (#4e3620 = --tinta-suave, de tema: inverteria no escuro). Candidatas a
  // token novo em styles.css, outra frente.
  {
    color: [
      "#a8956f", "#ecdcb8", "#f0c66b", "#2f5a2a", "#7a1f24", "#c9b48a",
      "#e7d3a4", "#d8c398", "#a9d39a", "#f0a59a", "#4e3620",
    ],
  },
  // § B15 destaque de estado (presença): o contorno do cartão do amigo online. Mistura só de tokens,
  // dourado de estado que já existia (não doura nada novo, não apaga dourado). Só esta string, só
  // em border-color: outra mistura com --ouro no arquivo continua acusando.
  {
    "border-color": ["color-mix(in srgb, var(--ouro) 70%, var(--filete))"],
  },
];

// ---------------------------------------------------------------------------------------------
// Exceções registradas do static/ux.css (F3 residuais do ux.css, fecho da F3, cartão 119).
// Lista completa, contagens, seletores e motivos: scripts/anti-ia/excecoes-ux.md (o § de cada
// bloco abaixo aponta pra seção de lá). Mesmo mecanismo do gravura: VALOR NOMEADO por
// propriedade concreta; valor fora daqui continua acusando. O `.carta-nevoa` (cartão 131,
// anti-spoiler) não tem pedaço medido pela régua e não aparece aqui.
// ---------------------------------------------------------------------------------------------
const excecoesUx = [
  // § U1 micro-espaço: abaixo do menor passo (4px); subir muda 2–2,4px, acima do teto de 1,6px.
  {
    padding: ["0.1rem", "0.12rem", "0.125rem"],
    "padding-inline": ["0.1rem"],
    "padding-top": ["0.1rem"],
    margin: ["0.1rem"],
    "margin-top": ["0.1rem"],
    gap: ["0.1rem"],
  },
  // § U2 1,25rem (com dono, o mesmo B2/B3 do gravura): 4px de qualquer passo; arredondar é
  // mudança visual. Fica com dono até a mesa decidir passo novo ou arredondamento com prova.
  {
    padding: ["1.25rem"],
    "padding-top": ["1.25rem"],
    "padding-left": ["1.25rem"],
    "padding-bottom": ["calc(1.25rem + env(safe-area-inset-bottom))"],
    "margin-top": ["1.25rem"],
    gap: ["1.25rem"],
    "column-gap": ["1.25rem"],
  },
  // § U3 respiro de página acima da escala (Padrão §1: espaço acima de 1,5rem): auth no
  // desktop, changelog e barra do hub.
  {
    margin: ["2.5rem", "3rem"],
    gap: ["2rem", "2.5rem"],
    "column-gap": ["3rem"],
  },
  // § U4 reserva de layout: o "Licença SRD" fixo sob a mesa, a barra fixa da loja no celular e o
  // recuo do marcador da lista do Caderno. A medida é a do vizinho, não um passo.
  {
    "padding-bottom": ["3rem", "calc(4.6rem + env(safe-area-inset-bottom))"],
    "padding-left": ["1.2rem"],
  },
  // § U5 geometria de layout e de arte: trilho do carrossel centrado (10%, calc(50% - min())),
  // polegar do volume centrado na trilha e o enquadramento do rosto no avatar (-12%/-35%).
  {
    padding: ["10%"],
    "padding-inline": ["calc(50% - min(17rem, 35%))"],
    "margin-top": ["-0.7rem"],
    margin: ["-12%", "-35%"],
  },
  // § U6 medida relativa à letra (Padrão §1: em): seta do "personalizar" e o selo do rank.
  {
    "font-size": ["0.9em"],
    padding: ["0.4em"],
  },
  // § U7 token composto (Padrão §1: var() dentro de calc()): só tokens, área segura (env) e
  // sangria negativa de token. O plugin acusa toda função (ignoreFunctions: false).
  {
    margin: [
      "calc(-1 * var(--espaco-amplo))",
      "calc(-1 * var(--espaco-compacto))",
      "calc(-1 * var(--espaco-grupo))",
      "calc(-1 * var(--espaco-minimo))",
      "calc(var(--espaco-grupo) + var(--espaco-compacto))",
    ],
    // cartão 328: o aviso do bestiário fica fora do fluxo com 1 linha (sangria = line-height 1,5rem)
    "margin-bottom": ["calc(-1 * var(--espaco-largo))"],
    "margin-right": ["calc(-1 * var(--espaco-amplo))", "calc(-1 * var(--espaco-minimo))"],
    "margin-top": ["calc(var(--espaco-grupo) + var(--espaco-compacto))"],
    padding: [
      "calc(var(--espaco-amplo) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-amplo) + var(--espaco-minimo))",
      "calc(var(--espaco-compacto) + var(--espaco-minimo))",
      "calc(var(--espaco-grupo) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-grupo) + var(--espaco-compacto))",
    ],
    "padding-bottom": ["calc(var(--espaco-grupo) + env(safe-area-inset-bottom))"],
    "padding-inline": ["calc(var(--toque) + var(--espaco-minimo))"],
    "row-gap": ["calc(var(--espaco-amplo) + var(--espaco-minimo))"],
  },
  // § U8 fonte fluida (Padrão §1: clamp()): título da missão e cabeçalho do perfil.
  {
    "font-size": ["clamp(1.1rem, 1.2rem + 0.6vw, 1.7rem)", "clamp(1.25rem, 6vw, 2rem)"],
  },
  // § U9 círculo (Padrão §1: border-radius 50%): avatares, bolinhas, setas, selos, polegares.
  {
    "border-radius": ["50%"],
  },
  // § U10 moldura e forma: barra fina de XP (2px), bolinha ativa do carrossel alongada (raio =
  // metade da altura, 0.3rem) e a aba que encaixa no filete (-1px).
  {
    "border-radius": ["2px", "0.3rem"],
    margin: ["-1px"],
  },
  // § U11 pílula residual (com dono, o mesmo B11 do gravura): contadores, trilhas e alça.
  {
    "border-radius": ["999px"],
  },
  // § U12 mistura só de tokens (Padrão §1: color-mix() só de var()/currentColor).
  {
    color: [
      "color-mix(in srgb, var(--evento-cor) 60%, var(--tinta))",
      "color-mix(in srgb, var(--tinta) 55%, var(--papel))",
    ],
    "border-color": [
      "color-mix(in srgb, var(--filete) 55%, transparent)",
      "color-mix(in srgb, var(--tinta) 30%, var(--papel))",
    ],
    fill: [
      "color-mix(in srgb, currentColor 22%, transparent)",
      "color-mix(in srgb, var(--ouro) 18%, var(--papel))",
    ],
    stroke: ["color-mix(in srgb, var(--tinta) 14%, transparent)"],
  },
  // § U13 rótulo comprimido das sete abas em 360px (com dono): 11px pra caber; --fs-xs (12px)
  // não cabe sem prova visual. Fica com dono até a frente do lobby decidir.
  {
    "font-size": ["0.6875rem"],
  },
  // § U14 medida do HUD fixada por teste de feedback (com dono): turnos e moedas da barra
  // superior, pinados por tests/test_hud_chips.py e tests/test_saldo_moeda.py (feedback 21–22/12).
  {
    gap: ["0.2rem", "0.3rem", "0.45rem"],
    padding: ["0.85rem", "0.15rem"],
  },
];

// ---------------------------------------------------------------------------------------------
// Exceções registradas do static/rankings.css (F3 rankings: frentes de espaço/medidas e de cor).
// Lista completa, contagens, seletores e motivos: scripts/anti-ia/excecoes-rankings.md (§ R1–R8).
// Mesmo molde da gravura: VALOR NOMEADO por propriedade, só neste arquivo.
// ---------------------------------------------------------------------------------------------
const excecoesRankings = [
  // § R1 fio de desenho: abaixo do menor passo (--espaco-minimo 4px), subir muda 2,4px+ e engorda o
  // chip da liga na linha da lista. Fio entre emblema/letra e borda do chip e do selo da opção, e o
  // vão de 2px entre os escudos desenhados.
  {
    padding: ["0.1rem", "0.05rem"],
    gap: ["2px"],
  },
  // § R2 1,25rem de componente (vão entre fileiras do layout de computador): fica entre
  // --espaco-amplo e --espaco-largo, 4px pra qualquer lado. Com dono até a mesa decidir (como o § B3).
  {
    gap: ["1.25rem"],
  },
  // § R3 reserva de layout: o espaço guardado sob o banner do perfil pro avatar que pendura nele.
  // A medida é a do avatar (4,5rem) menos o que fica dentro do banner, não um passo de espaçamento.
  {
    "padding-bottom": ["2.4rem"],
  },
  // § R4 proporção de layout: a espiada dos cartões vizinhos no carrossel das ligas é % da largura.
  {
    "padding-inline": ["7%", "4%"],
  },
  // § R5 token composto (Padrão §1: var() dentro de calc()/clamp()): só tokens, vw e área segura.
  {
    padding: ["clamp(var(--espaco), 3vw, var(--espaco-largo))"],
    "padding-inline": ["calc(var(--toque) + var(--espaco-minimo))"],
    "padding-bottom": ["calc(var(--espaco-grupo) + env(safe-area-inset-bottom))"],
  },
  // § R6 círculo (Padrão §1: border-radius 50%): cadeira do Trono, bolinhas V/D, avatar, foto, recorte.
  {
    "border-radius": ["50%"],
  },
  // § R7 mistura só de tokens (Padrão §1: color-mix() só de var()): o corpo da lasca de Fragmento
  // (acesa e apagada) e a face do dado da folha de recortes, tingidos sobre o papel do tema; e o
  // halo do número do dado (.rk-dado-num, T07-B37): a MESMA mistura do corpo em `stroke`, com
  // paint-order, apaga as arestas atrás do número — a cor é a do corpo por desenho.
  {
    fill: [
      "color-mix(in srgb, var(--ouro) 30%, var(--papel))",
      "color-mix(in srgb, var(--tinta) 8%, var(--papel))",
      "color-mix(in srgb, var(--sepia) 25%, var(--papel))",
    ],
    stroke: ["color-mix(in srgb, var(--sepia) 25%, var(--papel))"],
  },
  // § R8 tinta escura fixa sobre metal fixo: o número da cadeira do Trono (sobre o ouro fixo) e o do
  // degrau do pódio (sobre o metal da colocação). O fundo não segue tema nem paleta, então a letra
  // também não: --carmim-tinta inverte no claro e na paleta clássica, e nenhum --fixo-* vale #1b140d.
  {
    color: ["#1b140d"],
  },
];

// ---------------------------------------------------------------------------------------------
// Exceções registradas do static/styles.css (F3 resíduo do styles.css, cartão 119).
// Lista completa, seletores e motivos: scripts/anti-ia/excecoes-styles.md (§ S1–S5). Mesmo
// mecanismo do gravura/ux: VALOR NOMEADO por propriedade concreta; valor fora daqui acusa.
// ---------------------------------------------------------------------------------------------
const excecoesStyles = [
  // § S1 medida relativa à letra (Padrão §1: em): a linha de apoio do botão de arquétipo.
  {
    "font-size": ["0.85em"],
  },
  // § S2 técnica sr-only (.visually-hidden): -1px é funcional, não visual.
  {
    margin: ["-1px"],
  },
  // § S3 reserva de layout: o respiro do título do cartão de personagem pro botão posicionado
  // (2,6rem = 41,6px, acima da escala; nenhum passo a ≤1,6px).
  {
    "padding-right": ["2.6rem"],
  },
  // § S4 recuo de lista e vão sem passo perto: 1,25rem (20px, 4px de qualquer passo; o mesmo
  // B2/B3/U2 com dono) e 1,7rem (27,2px, 3,2px do --espaco-largo).
  {
    "padding-left": ["1.25rem", "1.7rem"],
    gap: ["1.25rem"],
  },
  // § S5 tinta fixa da tela de carregamento (paleta escura fixa nos dois temas): --ouro só vale
  // #cfa94a no tema escuro (#a8822a no claro) e nenhum --fixo-* é igual; trocar mudaria a cor no claro.
  {
    color: ["#cfa94a", "#e6cf94"],
  },
];

// Exceções registradas do static/admin.css (F3 resíduo do painel /admin, cartão 119).
// Lista completa, contagens, seletores e motivos: scripts/anti-ia/excecoes-admin.md (§ A1–A7).
// Mesmo molde do rankings: VALOR NOMEADO por propriedade, só neste arquivo.
// ---------------------------------------------------------------------------------------------
const excecoesAdmin = [
  // § A1 respiro acima da escala (Padrão §1: espaço acima de 1,5rem): o pé da página do painel
  // (body.admin) e o respiro da tela de acesso restrito.
  {
    padding: ["2rem", "3rem"],
  },
  // § A2 sobreposição funcional: a aba desce 1px sobre a borda da faixa de abas pra "abrir" nela.
  {
    "margin-bottom": ["-1px"],
  },
  // § A3 1,25rem de componente (com dono, como o § R2 do rankings): 4px de --espaco-amplo e de
  // --espaco-largo. A declaração é vencida pela regra repetida no fim do arquivo (ver o documento).
  {
    margin: ["1.25rem"],
  },
  // § A4 fio de desenho (como o § R1 do rankings): abaixo do menor passo (--espaco-minimo 4px).
  {
    margin: ["0.1rem"],
    padding: ["0.05rem"],
    gap: ["2px"],
  },
  // § A5 raio de desenho fora do --raio (8px): a pílula do contador de novos, o canto da caixa de
  // marcar (4,8px) e o topo da barra do gráfico (4px).
  {
    "border-radius": ["999px", "0.3rem", "4px"],
  },
  // § A6 círculo (Padrão §1: border-radius 50%): a bolinha de status da conta.
  {
    "border-radius": ["50%"],
  },
  // § A7 valor em em (Padrão §1): o número do contador de novos, relativo ao texto do botão.
  {
    "font-size": ["0.8em"],
  },
];

// ---------------------------------------------------------------------------------------------
// Exceções registradas do static/tecnicas.css (folha do hub de Técnicas, PR #643). Não há valor
// novo: as regras .tec-* saíram do gravura.css e do ux.css para baixar com o tecnicas.js, e cada
// valor abaixo é um que já estava registrado lá, no seletor .tec-* que se mudou. Lista, seletores
// e a seção de origem: scripts/anti-ia/excecoes-tecnicas.md. Só os valores que vieram, nomeados
// por propriedade; o resto das listas do gravura/ux NÃO vale aqui.
// ---------------------------------------------------------------------------------------------
const excecoesTecnicas = [
  // do gravura.css § B1 micro-espaço de gravura
  { padding: ["0.1rem"], margin: ["0.1rem"], gap: ["0.1rem"] },
  // do gravura.css § B7 / ux.css § U7 token composto (só tokens e área segura)
  {
    padding: [
      "calc(var(--espaco-amplo) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-minimo) + env(safe-area-inset-bottom))",
      "calc(var(--espaco-amplo) + var(--espaco-minimo))",
    ],
    margin: [
      "calc(-1 * var(--espaco-minimo))",
      "calc(-1 * var(--espaco-compacto))",
      "calc(-1 * var(--espaco-grupo))",
    ],
    "margin-left": ["calc(-1 * var(--espaco-grupo))"],
    gap: ["calc(var(--espaco-amplo) + var(--espaco-minimo))"],
  },
  // do gravura.css § B8 respiro da gravura dentro do medalhão (14% da medalha)
  { padding: ["14%"] },
  // do gravura.css § B9 círculo
  { "border-radius": ["50%"] },
  // do gravura.css § B10 arco do retrato do mestre (50% 50% 4px 4px / 38% 38% 4px 4px)
  { "border-radius": ["/", "38%", "4px"] },
  // do gravura.css § B11 pílula residual (alça da folha)
  { "border-radius": ["99px"] },
  // do gravura.css § B13 face do dado
  { fill: ["color-mix(in srgb, #fff 30%, var(--papel))"] },
  // do gravura.css § B14 cor de texto sem token (cadeado)
  { color: ["#4e3620"] },
  // do ux.css § U2 1,25rem de componente (vão das colunas no desktop)
  { gap: ["1.25rem"] },
];

// Exceção registrada do static/torre.css (Torre Infinita, PR #655): só o pé da subida somando a
// área segura do iPhone ao maior passo, o mesmo token composto do gravura.css § B7.
// Registro: scripts/anti-ia/excecoes-torre.md.
const excecoesTorre = [
  { padding: ["calc(var(--espaco-largo) + env(safe-area-inset-bottom))"] },
];

// O override troca as opções da regra inteiras e casa o hash de ignoreValues pela entrada exata
// da lista de propriedades; entradas que se sobrepõem checam a declaração duas vezes. Por isso a
// lista do override é a mesma cobertura da global expandida em nomes concretos (disjuntos).
const expandir = (familia, sufixos) => sufixos.map((s) => familia + s);
const lados = ["", "-top", "-right", "-bottom", "-left"];
const logicos = ["-block", "-inline", "-block-start", "-block-end", "-inline-start", "-inline-end"];
const concretas = [
  "color", "background-color", ...expandir("border", lados).map((p) => p + "-color"),
  "outline-color", "fill", "stroke", "caret-color", "accent-color", "text-decoration-color",
  ...["", "-top", "-bottom"].flatMap((v) => ["", "-left", "-right"].map((h) => `border${v}${h}-radius`)),
  ...expandir("padding", [...lados, ...logicos]), ...expandir("margin", [...lados, ...logicos]),
  "gap", "row-gap", "column-gap", "font-family", "font-size",
];
const globais = propriedades.map((p) => new RegExp(p.slice(1, -1)));
if (concretas.some((p) => !globais.some((re) => re.test(p)))) {
  throw new Error("stylelint-tokens: expansão das propriedades do override não bate com a lista global");
}
const ignorados = (excecoes) => {
  const semDono = Object.keys(Object.assign({}, ...excecoes)).filter((p) => !concretas.includes(p));
  if (semDono.length) throw new Error(`stylelint-tokens: exceção em propriedade fora da régua: ${semDono}`);
  return Object.fromEntries(concretas.map((p) => [
    `/^${p}$/`,
    [...new Set([...neutros, ...excecoes.flatMap((grupo) => grupo[p] || [])])],
  ]));
};
const ignoradosGravura = ignorados(excecoesGravura);
const ignoradosUx = ignorados(excecoesUx);
const ignoradosRankings = ignorados(excecoesRankings);
const ignoradosStyles = ignorados(excecoesStyles);
const ignoradosAdmin = ignorados(excecoesAdmin);
const ignoradosTecnicas = ignorados(excecoesTecnicas);
const ignoradosTorre = ignorados(excecoesTorre);

module.exports = {
  plugins: ["stylelint-declaration-strict-value"],
  rules: {
    "scale-unlimited/declaration-strict-value": [propriedades, opcoes(neutros)],
  },
  overrides: [
    {
      files: ["**/gravura.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosGravura)],
      },
    },
    {
      files: ["**/ux.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosUx)],
      },
    },
    {
      files: ["**/rankings.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosRankings)],
      },
    },
    {
      files: ["**/styles.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosStyles)],
      },
    },
    {
      files: ["**/admin.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosAdmin)],
      },
    },
    {
      files: ["**/tecnicas.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosTecnicas)],
      },
    },
    {
      files: ["**/torre.css"],
      rules: {
        "scale-unlimited/declaration-strict-value": [concretas.map((p) => `/^${p}$/`), opcoes(ignoradosTorre)],
      },
    },
  ],
};
