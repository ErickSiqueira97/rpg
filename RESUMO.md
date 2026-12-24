# RESUMO — F4a residual: hierarquia de títulos no celular

Branch local `caju/f4-hierarquia-titulos` (worktree `rpg-f4a-sasa`), saída de `23576e97` (main).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-f4a-hierarquia-titulos.md`.

## Commits

| Commit | O quê |
|---|---|
| `63d848b7` | Documento da fase |
| `e70e27b5` | Checador `scripts/ux/checar-hierarquia-titulos.mjs` |
| `e9a135a7` | Duelo: piso do h1 em 1,5rem; `gravura.css?v=122` nas cinco páginas |
| `bd0f4453` | Checkpoint, prints antes/depois, item no mapa |
| (este) | RESUMO.md |

## O que mudou

**#duelo** (`static/gravura.css`, `#duelo .topo h1`): `clamp(1.4rem, 6vw, 2.2rem)` → `clamp(1.5rem, 6vw, 2.2rem)`.
Em 360 o título do confronto ia a 22,4 px, abaixo do PV e do "VS" do placar (23,2 px). Agora 24 px. Em 412 e no
computador nada muda (o `6vw` já passava do piso). Paleta e layout iguais. O nome longo continua encurtando com
reticências (`checar-duelo-cabecalho`: 216 OK).

## Divergência do brief (nomear no corpo do PR)

O brief trazia três casos. **Só o duelo era real.** Os outros dois são o mesmo artefato que o Duet já tinha
achado no computador, agora no celular:

- **#lobby (`.ranq-divisao` 28 px, `.carta-rank`):** o topo do lobby é `<header class="topo visually-hidden">`
  (`static/index.html:186`) em **todo** tamanho. O detector leu os 1,45rem do `#lobby .topo h1` do `@media` do
  celular, mas esse h1 fica num recorte de 1 px, só para o leitor de tela. Não há título à vista para ser
  ultrapassado. Fazer a régua valer ali seria criar um título visível no lobby (mudança de layout, fora do escopo;
  decisão de design se alguém quiser). O `.carta-rank` na capa (o único lugar onde aparece) já é 23,2 px no
  celular; a regra de 1,75rem é código morto que perde para a da capa.
- **#jogo (número dos dados 38,4 px, h2 da Ficha 32–33 px):** o HUD da missão baixa junto com a missão e esconde o
  topo antigo com o h1 (`hud-missao.css:27`) em todo tamanho. O h1 só aparece se o HUD falhar. Encolher o "17" do
  cartão (o destaque da jogada) para ganhar de um título que não está na tela mudaria o que todo jogador vê por
  nada. A Ficha é um diálogo por cima, com o título dela.

Nada mudou nessas duas telas. O checador trava as três situações: compara quando o h1 está à vista, confere que o
do lobby segue visually-hidden e que o topo da missão sai quando o HUD monta. Se um deles passar a aparecer, a
régua passa a valer ali.

## Provas

- `scripts/ux/checar-hierarquia-titulos.mjs` em 360×640, 412×892 e 1366×768: na main, **1 falha** (duelo 360,
  22,4 < 23,2); depois, **tudo certo** (duelo 360: 24,0 ≥ 23,2).
- Prints em `docs/ux/capturas/f4a-hierarquia/`: duelo antes/depois em 360 e 412; ranqueada do lobby e missão com o
  cartão dos dados (412) e com a Ficha aberta (360), que mostram que essas telas não têm h1 à vista.
- Vizinhança do duelo: `checar-duelo-cabecalho` 216 OK; `checar-duelos` 114 OK; `checar-duelo-ao-vivo` verde.
  O `checar-duelo-cabecalho` foi rodado numa **cópia** em `/tmp` com `--no-sandbox` e os 5 tamanhos em série:
  o original abre 5 contextos em paralelo e o Chromium caía ("Page crashed", antes de qualquer asserção) por falta
  de memória nesta máquina (2 GB livres). As asserções são as mesmas; no CI ele roda como está.
  Uma primeira rodada do `checar-duelos` deu 8 falhas de pintura em 1920×1080 com a máquina sem memória; na main e
  de novo no branch, com a máquina livre, passou limpo (falha intermitente, não da mudança).
- Testes Python da vizinhança (76 arquivos que citam `gravura.css`, `?v=`, `scripts/ux`, o mapa ou o título do
  duelo): **903 passaram**.
- stylelint de tokens (`stylelint-tokens.config.cjs` da auditoria) no `gravura.css`: 1013 avisos antes, 1013
  depois, mesmo conjunto, zero erro de sintaxe. Os `.html` só trocaram o `?v=`.

## Para a mesa

- No PR: trocar o "branch `caju/f4-hierarquia-titulos`" do item do mapa pelo número do PR.
- O checador novo precisa de servidor no ar (como os outros de `scripts/ux/`); não entrou no CI.
