// Portão de tokens do RPG Multiverso (auditoria total anti-"cara de IA", 23/12/2026).
// Toda cor, raio, espaçamento e família de fonte tem de vir de var(--token).
// Os valores neutros abaixo passam (não são escolha visual).
const neutros = [
  "0", "0px", "0rem", "auto", "none", "inherit", "initial", "unset", "revert",
  "transparent", "currentColor", "currentcolor", "normal",
];

module.exports = {
  plugins: ["stylelint-declaration-strict-value"],
  rules: {
    "scale-unlimited/declaration-strict-value": [
      [
        "/^color$/", "/^background-color$/", "/^border(-top|-right|-bottom|-left)?-color$/",
        "/^outline-color$/", "/^fill$/", "/^stroke$/", "/^caret-color$/", "/^accent-color$/",
        "/^text-decoration-color$/",
        "/^border(-top|-bottom)?(-left|-right)?-radius$/",
        "/^(padding|margin)(-top|-right|-bottom|-left|-block|-inline|-block-start|-block-end|-inline-start|-inline-end)?$/",
        "/^(gap|row-gap|column-gap)$/",
        "/^font-family$/",
        "/^font-size$/",
      ],
      {
        ignoreValues: neutros,
        // calc()/clamp()/min()/max() com var() dentro contam como token
        ignoreFunctions: false,
        disableFix: true,
        message: "Fora do token: ${property}: ${value} (use var(--token))",
      },
    ],
  },
};
