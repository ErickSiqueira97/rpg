# RESUMO — F3 (tokens de CSS): `vida-nivel.css` e `creditos.css`

Branch `caju/f3-vida-creditos`, base `main` `16c02097`. Sem push e sem PR (a mesa publica). Documento da fase:
`docs/fases/fase-f3-tokens-vida-creditos.md`. Fecha o pacote pequeno da F3 (ordem 1 do plano), junto com o #477
(`onboarding.css`) e o #479 (`celular.css`).

## Migrados (1)

| Arquivo:linha | Antes | Depois | Valor |
|---|---|---|---|
| `static/vida-nivel.css:22` (`.vida-nivel-rolar`) | `min-height: 2.75rem` | `min-height: var(--toque)` | 44 px nos dois casos (`--toque: 2.75rem`, `styles.css`) |

Mesmo token que a fatia do Codex usou no botão de herói do `onboarding.css`.

**Pin:** `vida-nivel.css?v=2` → `?v=3` em `static/vida-nivel.js:10` (é ali que a folha é referenciada, não num HTML).
O `creditos.css` não mudou, então o pin dele (`creditos.js`, `?v=1`) ficou.

## Preservados (sem token equivalente ou fora da regra)

O `creditos.css` não tem nenhum literal migrável: as cores e fontes dele já são todas `var(--...)`, e o resto são
espaços sem passo na escala (0,22 / 0,25 / 0,6 / 0,7 / 1 / 1,75rem). A escala de espaço é a decisão pendente do
Erick (F3.0); nenhum token novo foi criado.

| Arquivo:linha | Valor | Por que fica |
|---|---|---|
| `vida-nivel.css:4` | `calc(100% - 1.5rem)`; padding `1.25rem 1.25rem 1.4rem` | Sem token de espaço com 1,5 / 1,25 / 1,4rem (escala F3.0 pendente) |
| `vida-nivel.css:5` | `clamp(1.5rem, 6.5vw, 2rem)` | `clamp()`: fora da regra (título fluido) |
| `vida-nivel.css:5,6,10–12,20,21` | fallbacks em `var(--x, #hex)` / `var(--fs-md, 1rem)` | Já é token; o literal é só o recuo do `var()` e é igual ao valor do token |
| `vida-nivel.css:6` | margin `0.35rem` | Sem token de espaço (0,35rem) |
| `vida-nivel.css:8` | `clamp(9rem, 34dvh, 16rem)`; margin `0.9rem 0 0.6rem` | `clamp()` fora da regra; 0,9 e 0,6rem sem token de espaço (`--cartao-raio` 0,6rem é raio, não espaço) |
| `vida-nivel.css:9` | `7.5rem` | Acima de 2rem |
| `vida-nivel.css:10,12` | `stroke-width: 3` / `4` | Traço de SVG, sem escala |
| `vida-nivel.css:11,13` | `30px`, `38px` | `px` de texto dentro do SVG do dado: livre pela regra da escala de texto (`styles.css:36-38`) |
| `vida-nivel.css:18` | top `0.35rem`, left `0.7rem` | Sem token de espaço |
| `vida-nivel.css:18` | `clamp(2.4rem, 11vw, 3.2rem)` | `clamp()` e acima de 2rem |
| `vida-nivel.css:18` | `Georgia, "Times New Roman", serif` | Nenhum token de fonte é essa pilha (`--titulo`/`--texto` começam por IM Fell / EB Garamond): trocar mudaria a letra |
| `vida-nivel.css:18` | `#e9c97b`, `#000`, `rgba(0,0,0,.7)` | `#e9c97b` não existe na paleta (mais perto: `--fixo-areia` #d8b86a); sombra preta sem token. Número sobre a mesa escura, nos dois temas |
| `vida-nivel.css:20,21` | `min-height: 1.4em` | Em `em`: livre |
| `vida-nivel.css:21` | margin `0.2rem` | Sem token de espaço |
| `vida-nivel.css:22` | max-width `18rem` | Acima de 2rem |
| `vida-nivel.css:22` | margin `1rem auto 0` | Sem token de espaço com 1rem (`--fs-md` é tamanho de texto, `--respiro` é fluido) |
| `vida-nivel.css:23` | `1em`, `letter-spacing: 0.02em` | Em `em`: livre |
| `vida-nivel.css:28` | `100vw`, `90dvh` | Unidades de tela, sem token |
| `vida-nivel.css:29` | `border: 1px`; `border-radius: 0.9rem 0.9rem 0 0` | Fio de 1px sem token; não há raio 0,9rem (`--botao-raio` 0,5 e `--cartao-raio` 0,6) — é o mesmo raio da folha de `dialog.confirmar` em `ux.css` |
| `vida-nivel.css:30` | `calc(1.25rem + env(...))`; `180ms` | 1,25rem sem token de espaço; 180ms sem token (`--dur-curta` 140ms, `--dur-media` 240ms) e é o tempo de `ux-folha-sobe` das confirmações |
| `creditos.css:35` | padding `0.25rem 0 1rem` | Sem token de espaço |
| `creditos.css:36` | margin-top `1.75rem` | Sem token de espaço (`--fs-3xl` 1,75rem é tamanho de texto) |
| `creditos.css:37` | `/1.2` | Entrelinha, sem token |
| `creditos.css:38` | gap `0.6rem`; max-width `14rem`; margin `0.6rem auto 0.7rem` | 0,6 e 0,7rem sem token de espaço; 14rem acima de 2rem |
| `creditos.css:39` | `height: 1px` | Fio de 1px |
| `creditos.css:41` | `0.45rem`; `rotate(45deg)` | Losango do fio: sem token |
| `creditos.css:43` | padding `0.22rem 0`; `/1.35` | Sem token de espaço; entrelinha |

## Provas

| O quê | Resultado |
|---|---|
| Estilos computados antes/depois (`tmp-testes/f3vida/medir.js`): todos os nós dos diálogos de vida por nível (3 estados: antes de rolar, dado caído, mesa assentada com o número) e de créditos (com `::before`/`::after` do fio), abertos com `showModal()` sobre o `/` real com todas as folhas do jogo | **0 diferenças** em 199.974 propriedades de 318 nós, + caixas (x, y, largura, altura) idênticas |
| Tamanhos × temas | 360×640, 412×892 e 1366×768, claro e escuro (6 combinações) |
| `node --test tests/js/vida-nivel-mesa.test.mjs` | 6/6 |
| pytest focado (`test_creditos`, `test_nivel_rolagem_vida`, `test_csp_estilo`, `test_paleta_fixa`, `test_cota_estaticos`, `test_ajustes_vida`, `test_mesa_entrega`) | 35 passed |
| `ruff check .` | All checks passed |
| `python scripts/catraca.py` | ok (saída 0) |

Servidor falso numa porta própria (8796, banco em `tmp-testes/f3vida/`): a 8765 estava com o servidor de outra
sessão (`rpg-arvore-arv`) e não foi derrubada.

## Divergências do pedido (para o corpo do PR)

- O pedido fala em pins "nos HTMLs": nenhum HTML referencia essas duas folhas. Elas são carregadas tarde pelos JS
  (`vida-nivel.js` e `creditos.js`), e o pin subido foi o do `vida-nivel.js`. O `?v=1` do `vida-nivel.js` em `app.js`
  não subiu: o `app/estaticos.py` troca cada `?v=` pelo hash do conteúdo, incluindo as versões referenciadas, e o
  #475 seguiu o mesmo padrão.
- A prova é de estilo computado num DOM montado com a mesma estrutura de `vida-nivel.js` e `creditos.js`, não um
  print do fluxo jogado. Com a mudança só no CSS, a comparação propriedade a propriedade é mais forte que o print.
