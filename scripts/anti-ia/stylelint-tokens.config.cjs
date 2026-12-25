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
const ignoradosGravura = Object.fromEntries(concretas.map((p) => [
  `/^${p}$/`,
  [...new Set([...neutros, ...excecoesGravura.flatMap((grupo) => grupo[p] || [])])],
]));
const semDono = Object.keys(Object.assign({}, ...excecoesGravura)).filter((p) => !concretas.includes(p));
if (semDono.length) throw new Error(`stylelint-tokens: exceção em propriedade fora da régua: ${semDono}`);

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
  ],
};
