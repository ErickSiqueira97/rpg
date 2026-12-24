# F4b + F4c + F4d — quebra de linha, foco parado e contraste do ouro

Fonte da verdade do andamento. Branch `caju/f4-leitura-foco-contraste`, base `2fbb217c` (main).
Frente anti-"cara de IA", plano `refatoracao-sem-cara-de-ia-23-12/plano.md` (linhas F4b, F4c, F4d). Só correções.

## Escopo

- **F4b — quebra de linha:** palavra sozinha na última linha dos parágrafos (21 grupos, 47 ocorrências) e títulos da
  carta de missão desequilibrados (14). `text-wrap: pretty` em `p`, `dd`, `li`; `text-wrap: balance` em `.carta-titulo`.
- **F4c — foco que mexe no layout:** `#usuario`, `#senha`, `#senha2`, `#arma-inicial`, `#kit-fonte` mudam a margem em
  1 px no foco; o nó do mapa `g.mp-no` cresce 35–61 px no foco. Foco por `outline`/`box-shadow`, sem mudar caixa.
- **F4d — contraste (WCAG AA 4,5:1)** só com o token que já existe, `--ouro-texto`: `#duelo .placar-x`,
  `.carta-status` concluída, assento pendente da sala, o "0/1" do SVG do mapa.

Fora: `index.html` (só se inevitável), `arvore.css` (PR #484), cores novas, F4e–F4h.

## Passos

- [x] 1. Doc da fase (este arquivo).
- [x] 2. F4b — commit `0c821726`.
- [x] 3. F4c — commit `ddfe29ad`.
- [x] 4. F4d — commit `daca4109`.
- [ ] 5. Verificação: medição no navegador (360×640, 412×892, 1366×768), testes focados, ruff, catraca.
- [ ] 6. RESUMO.md.

## Andamento

### F4b — quebra de linha (`static/ux.css`)

- `p, dd, li { text-wrap: pretty; }` na fundação do `ux.css` (regra de tipo, especificidade mínima: qualquer regra
  própria vence). `#lobby .carta-titulo` ganhou `text-wrap: balance`. Navegador sem suporte quebra como antes.

### F4c — foco sem mexer na caixa (`static/gravura.css`, `static/mapa.css`)

- **Campos (`.gravura input/select/textarea:focus-visible`)**: antes `border-bottom: 2px` + `margin-bottom: -1px`;
  agora a borda fica em 1 px (só muda de cor) e o traço grosso é `box-shadow: inset 0 -1px 0 var(--foco)`.
  A textarea perdeu o `margin: 0` que só compensava a regra antiga. O login (`#auth-form`) e a busca de técnicas
  zeram a sombra (já têm `outline` próprio / são sem linha).
- **Medido no navegador** (360×640, 412×892, 1366×768): `#usuario`, `#senha`, `#senha2`, `#arma-inicial`,
  `#kit-fonte`, `#kit-habilidade`, `#kit-tecnica` com margem, borda e altura iguais antes e durante o foco.
- **Mapa (`g.mp-no`)**: medido o crescimento de 50 px no foco (360 e 412). Duas causas: (a) o negrito do nome no foco /
  escolhido alargava o texto para fora da plaqueta medida; (b) no zoom de longe, o nome dos pontos secundários
  (escondido) aparece quando o ponto ganha foco por teclado. **(a) corrigido**: o destaque virou cor
  (`fill: var(--mp-carmim)`). **(b) mantido de propósito**: é o que diz ao jogador de teclado qual ponto está em foco;
  é sobreposição dentro do SVG, nada da página se move. Trocar o `display: none` por `visibility` mudaria a colisão
  de rótulos do `mapa.js` (que mede só os visíveis) — fora do escopo de "só correções". **Divergência do plano.**

### F4d — contraste (`static/gravura.css`, `static/ux.css`, `static/mapa.css`)

| Onde | Antes | Agora | Claro | Escuro |
|---|---|---|---|---|
| `#duelo .placar-x` | `--ouro` sobre papel, 2,77:1 | `--ouro-texto` | 5,55:1 | 7,6:1 |
| `.carta-status` concluída | papel sobre `--ouro`, 2,77:1 | texto `--ouro-texto` sobre `--papel`, fio `--ouro` | 5,55:1 | 7,6:1 |
| Assento pendente (`.saguao-estado`) | `--ouro` | `--ouro-texto` | 5,55:1 | 7,6:1 |
| "0/1" do mapa (ponto disponível) | `#fff8e8` sobre `#c79a45`, 2,44:1 | `--mp-tinta` | 6,1:1 | (mapa é sempre carta clara) |

- **Divergência do plano no "0/1"**: o fundo dele é o próprio ponto dourado (`.mp-cheio`, `#c79a45`), não o papel.
  `--ouro-texto` ali daria 2,76:1 (ouro escuro sobre ouro). Usei `--mp-tinta`, que já existe no mapa (nenhuma cor nova):
  6,1:1, e 5,3–6,1:1 nas tintas carmim, violeta e rosa antigo. O ponto "atual" segue com `#fff8e8`.
- Selo da concluída virou papel com fio de ouro (pílula vazada); "em andamento" segue carmim cheio (fora do achado).

### Verificação

- `ruff check .`: limpo. `python scripts/catraca.py`: verde (exit 0).
- pytest focado (todo teste que lê `gravura.css`/`ux.css`/`mapa.css` + `test_csp_estilo` + `test_cota_estaticos`,
  inclui `test_peso_do_front` e `test_paleta_fixa`): **506 passed**.
- Checadores de tela: ver abaixo.
