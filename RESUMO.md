# RESUMO — F3 (tokens de CSS): `static/styles.css`

Branch `caju/f3-styles`, base `main` `23311e71`. Sem push e sem PR (a mesa publica). Documento da fase:
`docs/fases/fase-f3-tokens-styles.md`. Ordem 2 da F3 no plano; vem depois do pacote pequeno (#477, #479, #485).

O `styles.css` é a folha que **define** os tokens. Nada nos blocos de definição mudou: só os usos, mais abaixo no
arquivo, passaram a apontar para tokens que já existiam.

## Migrados

Contagem do stylelint (`saida/stylelint.json`): 63 avisos → **50** (13 declarações saíram; a do `#hub` migrou só
em parte e segue contada). Conta feita à mão sobre a lista de avisos: o stylelint não está instalado nesta máquina.

| Linha | Seletor | Antes | Depois |
|---|---|---|---|
| 147 | `input, textarea, select, button` | `padding: 0.5rem` | `padding: var(--espaco-grupo)` |
| 155 | `.barra-superior` | `gap: 0.5rem` | `gap: var(--espaco-grupo)` |
| 158 | `.aparencia > summary` | `padding: 0 0.5rem` | `padding: 0 var(--espaco-grupo)` |
| 160 | `.aparencia-painel` | `padding: 0.75rem` | `padding: var(--espaco)` |
| 165 | `.cards` | `gap: 0.75rem` | `gap: var(--espaco)` |
| 166 | `.arquetipo-opcoes` | `gap: 0.5rem` | `gap: var(--espaco-grupo)` |
| 169 | `.card` | `padding: 0.75rem` | `padding: var(--espaco)` |
| 180 | `#hub` | `margin: 0.5rem 0 1.5rem` | `margin: var(--espaco-grupo) 0 1.5rem` (1,5rem fica: sem token) |
| 200 | `.reference-results` | `gap: 0.5rem; margin: 0.5rem 0` | `gap: var(--espaco-grupo); margin: var(--espaco-grupo) 0` |
| 204 | `.reference-picker` | `padding: 0.5rem` | `padding: var(--espaco-grupo)` |
| 212 | `.catalog-options` | `gap: 0.5rem; margin-top: 0.5rem` | `gap: var(--espaco-grupo); margin-top: var(--espaco-grupo)` |
| 284 | `.carregando-frase` | `font-family: "IM Fell English", Georgia, serif` | `font-family: var(--titulo-italico)` |

Fora da contagem do stylelint (que não olha `min-height`), o mesmo token que o #477 e o #485 usaram:
`min-height: 2.75rem` → `var(--toque)` nas linhas 147, 155, 158 e 162 (`input/textarea/select/button`,
`.barra-superior`, `.aparencia > summary`, `.aparencia-painel select`). A definição `--toque: 2.75rem` (l. 119) fica.

Valores: `--espaco-grupo: 0.5rem`, `--espaco: 0.75rem`, `--toque: 2.75rem` (`:root`, l. 119–127) e
`--titulo-italico: "IM Fell English", Georgia, serif` (`.gravura, body`, l. 29). Nenhum dos quatro é redefinido em
outro lugar de `static/` (CSS, JS ou HTML), e a `.carregando` mora dentro do `body`, onde o `--titulo-italico` vale.

**Pins:** `styles.css?v=11` → `?v=12` em `index.html`, `admin.html`, `changelog.html`, `privacidade.html` e
`excluir-conta.html` (todos os que referenciam a folha).

## Preservados (50 avisos)

### Definições de token (regra 1: literal que DEFINE um token fica)

| Linha | Definição | Igual a | Por que fica |
|---|---|---|---|
| 46 / 53 | `--fs-2xl` e `--fs-titulo-secao: 1.45rem` | um ao outro | São duas definições; o comentário já diz que são iguais |
| 41 / 50 | `--fs-sm` e `--fs-min: 0.875rem` | idem | O `--fs-min` muda para 0,8125rem no celular: não é apelido do `--fs-sm` |
| 128 | `--botao-raio: 0.5rem` | valor de `--espaco-grupo` | É raio, não espaço; definição |
| 59–69 / 11–30 | `--fixo-*` com o mesmo hex de `--papel`, `--ouro`, `--tinta`... | paleta do tema | Os `--fixo-*` existem para NÃO mudar com o tema (`test_paleta_fixa.py`) |
| 77, 85 | `--ouro-texto: #cfa94a` no escuro | `--ouro` escuro | Definição de tema |

### Cor (2)

| Linha | Valor | Por que fica |
|---|---|---|
| 268 | `.carregando { color: #cfa94a }` | É o `--ouro` do tema escuro, mas a tela de carregamento usa a paleta escura nos **dois** temas: `var(--ouro)` daria `#a8822a` no claro. Não há `--fixo-*` com esse valor, e criar um é token novo (fora desta fatia) |
| 285 | `.carregando-frase { color: #e6cf94 }` | Não existe na paleta (mais perto: `--fixo-ouro-areia` #d8b86a) |

### Fonte (2)

| Linha | Valor | Por que fica |
|---|---|---|
| 168 | `.arquetipo-opcoes span { font-size: 0.85em }` | Em `em`: livre pela regra da escala de texto (l. 36–38) |
| 284 | `.carregando-frase { font-size: 1.15rem }` | Sem passo igual (`--fs-lg` 1,1 e `--fs-xl` 1,25rem); arredondar move pixel |

### Espaço (46) — sem token igual; a escala de espaço é a decisão F3.0 do Erick

46 avisos (um por declaração); a tabela lista cada ocorrência do valor dentro dessas declarações.

| Valor | Linhas | Observação |
|---|---|---|
| `1rem` | 143 (`body`), 164 (gap `0.6rem 1rem`), 182, 205, 230, 242 | `--respiro` é `clamp()` (fluido), `--fs-md` é tamanho de texto |
| `0.6rem` | 146, 164, 181, 184, 189 (×2) | `--cartao-raio` 0,6rem é raio, não espaço |
| `0.2rem` | 146, 149, 171, 179, 198, 202, 211, 215, 216, 243 | |
| `0.4rem` | 149, 160 (gap), 186, 190 (gap), 209, 240, 245, 254 | |
| `0.3rem` | 170, 190, 241, 245 | |
| `0.8rem` | 187, 188, 240 | |
| `0.65rem` | 201, 213 | |
| `0.25rem` / `0.15rem` / `0.35rem` / `0.45rem` / `0.7rem` | 195, 219 / 209 / 217 / 179 / 204 | |
| `1.25rem` | 194, 267 | |
| `1.5rem` | 180 (parte do `#hub`), 205, 268 | |
| `1.7rem` / `2.6rem` | 244 / 173 | 2,6rem: acima de 2rem, não é deriva |
| `-1px` | 223 (`.visually-hidden`) | Padrão fixo de texto só para leitor de tela |

## Provas

| O quê | Resultado |
|---|---|
| Estilos computados antes/depois (`tmp-testes/f3styles/medir.mjs` + `rodar.sh`) | **0 diferenças** e página estável (A = A') nos **60 estados**: 10 telas × 360×640, 412×892 e 1366×768 × claro e escuro (logs `depois-<tela>-<tema>.log`). Cada estado compara de 1.092 a 87.076 valores |
| Controle negativo 1 (`body` `padding: 1rem` → `1.01rem`) | Diferença acusada em todas as telas menos a mesa e o `/admin`, que não usam esse padding (o `admin.css` redefine o `body`) |
| Controle negativo 2 (`input, textarea, select, button` `padding: 0.5rem` → `0.51rem`, 360×640 claro) | Diferença acusada em entrar, carregando, lobby, fixture, Aventuras **e na mesa**; nas páginas avulsas este controle não acusou (outra folha sobrepõe esse padding nelas; não investiguei qual). O `/admin` não acusou em nenhum dos dois controles: ali a prova é só de que nada muda, sem controle de sensibilidade próprio |
| pytest focado (17 arquivos: `test_carregando`, `test_design_d1`, `test_design_d3`, `test_feedback_jogadores`, `test_hub_titulo`, `test_paleta_fixa`, `test_regressao_celular`, `test_ux5_celular`, `test_ux5_redundancias`, `test_ux5_visual`, `test_arvore_cor_sangue`, `test_csp_estilo`, `test_cota_estaticos`, `test_peso_do_front`, `test_mesa_entrega`, `test_ux1_jogo`, `test_modulos_divididos`) | **113 passed** |
| `ruff check .` | All checks passed |
| `python scripts/catraca.py` | ok (saída 0; complexidade 54, mypy no motor 0) |
| `checar-ci.mjs` (porta 8813) | **Incompleto:** 237 OK e 0 FALHA (375 e 1440, claro e escuro, até a mesa do 1440 escuro), depois a aba do Chrome caiu ("Target crashed" em `emAndamento`) com o volume do /tmp a 0 MB livres e a máquina sem memória. Falta rodar até o fim: `BASE=http://127.0.0.1:<porta> CHROME=…/chrome-headless-shell NODE_PATH=/tmp/pw/node_modules AXE=/tmp/pw/node_modules/axe-core/axe.min.js node scripts/ux/checar-ci.mjs <pasta>` |
| Peso | `styles.css` minificado+gzip 4.208 → 4.232 B (+24 B); primeira tela 237,16 KB gzip (teto 240) |

**Como o medidor funciona.** Servidor falso (`RPG_LLM_FAKE=1`, banco em `tmp-testes/f3styles/`, porta **8813**:
a 8765 e outras estavam com servidores de outras sessões e não foram tocadas), uma conta com herói e saga começada.
Para cada tela × tema, a página abre com o `styles.css` de antes (servido pela rota do Playwright), espera parar (o
número de nós não muda por 1,5 s), congela as animações e lê **A**; troca o `<link>` do `styles.css` no mesmo lugar
da cascata pelo de depois (confere que a regra nova entrou) e lê **B**; volta ao de antes e lê **A'**. Só vale a
leitura com A = A' (página parada); senão repete, até 4 vezes. Compara B com A nó a nó.

Estados medidos (10 por combinação): entrar (sem sessão), tela de carregamento ligada (`data-abrindo`), lobby com
sessão, lobby com uma fixture de todos os componentes que só o JS cria (cartão de herói normal/selecionado/adormecido,
opções de arquétipo, log com jogador/narrador/erro, atributo, detalhamento, catálogo, abas, marcos, painel de
Aparência aberto, `dialog.sheet-drawer` aberto com `showModal()`), Aventuras › Em andamento, a mesa da saga,
`/changelog`, `/privacidade`, `/excluir-conta` e `/admin`. O estilo computado vale também para nós ocultos
(`display: none`), então seções escondidas entram na conta.

Propriedades lidas: `padding-*`, `margin-*`, `row-gap`, `column-gap`, `min-height`, `font-family`, `font-size`,
`width`, `height` (inclusive de `::before`/`::after` com conteúdo, `::marker`, `::placeholder` e `::backdrop`) e a
caixa de cada nó (x, y, largura, altura). A primeira rodada lia **todas** as propriedades, mas com a máquina em carga
56 (4 núcleos, 1,2 GB livres) não terminava e as abas caíam; como o diff só mexe nessas propriedades, uma diferença
só pode aparecer nelas ou na geometria, que a caixa cobre. Na rodada parcial com todas as propriedades, o único estado que
chegou ao fim com a página parada (360×640 claro, entrar: 845.911 valores) também deu 0 diferenças.

## Divergências do pedido (para o corpo do PR)

- **O CSS cresce 24 B no gzip.** O plano diz que a F3 "não deve crescer o CSS". Trocar `0.5rem` por
  `var(--espaco-grupo)` é mais longo por natureza; a primeira tela segue em 237,16 KB, abaixo do teto de 240.
- **Medição só das propriedades tocadas**, não de todas (motivo acima). A comparação é A → B → A' na mesma página,
  o que é mais forte que comparar duas cargas separadas.
- **`min-height: 2.75rem` → `var(--toque)`** não estava nos 63 do stylelint (a config não olha `min-height`), mas é
  literal igual a token existente e segue o precedente do #477 e do #485.
- **Pins `?v=12` são de convenção:** o `app/estaticos.py` troca todo `?v=` pelo hash do conteúdo.
- `docs/mapa-do-que-falta.md` não tem item da F3: nada a marcar.
- A escala de espaço continua pendente (F3.0, decisão do Erick): 46 dos 50 avisos que ficaram são espaço sem passo.
