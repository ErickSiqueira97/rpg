# Exceções registradas do `static/torre.css`

Folha da Torre Infinita (entrada na Guilda e subida solo), criada pelo PR #655 e baixada sob demanda com o
`torre.js`. O override da trava (`scripts/anti-ia/stylelint-tokens.config.cjs`, bloco `excecoesTorre`, aplicado
só a `**/torre.css`) nomeia **um valor**. Qualquer outro valor fora de token continua acusando.

| origem | propriedade | valor | seletor no `torre.css` | motivo |
|---|---|---|---|---|
| gravura § B7 | `padding` | `calc(var(--espaco-largo) + env(safe-area-inset-bottom))` | `#torre` | o pé da subida não pode ficar sob a barra do iPhone; só tokens e área segura |
