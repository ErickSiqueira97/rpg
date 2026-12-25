# Exceções registradas do Impeccable estático nas páginas fora do jogo

Frente Impeccable estático (item 8 dos resíduos da reauditoria de 25/12; fase
`docs/fases/fase-impeccable-estatico.md`). Escopo: os grupos `dark-glow` e
`repeating-stripes-gradient` do `impeccable detect --json static/` nas páginas `index.html`,
`admin.html`, `changelog.html`, `privacidade.html`, `excluir-conta.html`, `art/ancora.html`,
`art/inventario-ancora.html` e `mesa-prototipo.html`.

O que está aqui é **desenho intencional** com motivo no Padrão Anti-IA (§6), não brecha: não serve
de modelo pra repetir o valor em outro lugar. Nenhuma regra do detector nem do stylelint foi
desligada pra arquivo nenhum; os achados que estas exceções sustentam **continuam aparecendo** no
detector, e é esperado.

## Como a origem foi achada

O detector agrega **1 achado por página e grupo** e não diz a linha. Cada declaração candidata foi
apagada numa cópia do `static/` e o detector rodou de novo; a declaração é a origem quando, sem ela,
o achado da página some ou troca de cor. Só sombra **com desfoque** conta como `dark-glow`; anel sem
desfoque (`0 0 0 1px`) não acusa.

## Exceções (uma por ocorrência)

| # | Arquivo e linha | Declaração | Grupo | Páginas onde acusa | Motivo |
|---|---|---|---|---|---|
| P1 | `static/gravura.css:134` | `.gravura textarea` `background-image: repeating-linear-gradient(to bottom, …var(--filete) 35%…)` ("Pauta de caderno de bordo") | listras | index, admin, changelog, privacidade, excluir-conta, art/ancora | **Papel pautado FICA** (Padrão §6, decisão F4f): a pauta do pergaminho é a identidade do jogo. |
| P2 | `static/mesa/mesa.css:301` | `.mesa-dados[data-tabuleiro="conves"]` 1ª camada: juntas escuras `repeating-linear-gradient(90deg, rgba(0,0,0,.35) 0 2px, transparent 2px 72px)` | listras | mesa-prototipo | **Tampo da mesa** (Padrão §6, S20/S21/D8: excluído da migração, decisão com o Erick). Textura com função: as juntas das tábuas do convés, tabuleiro cosmético. |
| P3 | `static/mesa/mesa.css:302` | mesmo tabuleiro, 2ª camada: tábuas `repeating-linear-gradient(90deg, #7a5233 0 24px, #6c482c 24px 48px, #83593a 48px 72px)` | listras | mesa-prototipo | **Tampo da mesa** (§6 S20/S21/D8): as próprias tábuas do convés (veio de madeira). |
| P4 | `static/mesa/mesa.css:419` | `.mesa-dados[data-textura][data-tabuleiro="conves"]` juntas `repeating-linear-gradient(0deg, rgba(40,22,8,.55) 0 2px, transparent 2px 54px)` | listras | mesa-prototipo | **Tampo da mesa** (§6 S20/S21/D8): juntas das tábuas sobre a textura de madeira. |
| P5 | `static/mesa/mesa.css:56` | `.mesa-2d-dado.destaque.falha` `text-shadow: 0 0 8px #7a1c1c, 0 1px 2px #000` | dark-glow | mesa-prototipo | **Sinal de estado + dado da mesa**: marca o 1 natural no dado 2D (o jogador precisa ler a falha crítica); sombra vermelho-escura sóbria por decisão registrada no comentário. Dado da mesa é §6 S20/S21/D8. |
| P6 | `static/mesa/mesa.css:304` | `.mesa-dados[data-tabuleiro="conves"]` `box-shadow: …, inset 0 0 70px rgba(10,30,40,.65)` | dark-glow | mesa-prototipo | **Tampo da mesa** (§6 S20/S21/D8): vinheta interna do tabuleiro Convés (tom de mar escuro), cosmético. |
| P7 | `static/mesa/mesa.css:326` | `.mesa-dados[data-tabuleiro="carta"]` `box-shadow: …, inset 0 0 50px rgba(60,35,10,.55)` | dark-glow | mesa-prototipo | **Tampo da mesa** (§6 S20/S21/D8): vinheta sépia do tabuleiro Carta (mapa envelhecido), cosmético. |
| P8 | `static/mesa/mesa.css:333` | `.mesa-destaque[data-momento="critico"] .mesa-destaque-momento` `text-shadow: 0 0 10px rgba(255,196,80,.85), 0 2px 0 #000` | dark-glow | mesa-prototipo | **Sinal de estado**: o título do crítico (20 natural) no destaque do d20, a cerimônia da rolagem; a falha crítica tem o seu tratamento sóbrio ao lado (`:336`, sem brilho). |
| P9 | `static/mesa/mesa.css:334` | `.mesa-destaque[data-momento="critico"]` `box-shadow: 0 0 0 1px rgba(0,0,0,.6), 0 0 42px rgba(255,205,100,.7)` | dark-glow | mesa-prototipo | **Sinal de estado**: o clarão do mesmo destaque de crítico (P8). |

## Fora deste registro (com dono)

- `static/ux.css:2275-2277` `@keyframes brilho-recompensa` (halo de ouro `0 0 14px`): origem do
  `dark-glow` que **resta** em index, changelog, privacidade e excluir-conta. Folha fechada por outra
  frente (`caju/ux-residuais`); não foi tocada aqui.
- `static/ux.css:2153` textura do botão desabilitado (`repeating-linear-gradient(135deg, …)`): também
  acusa listras nessas 4 páginas, mascarada pela pauta P1. Mesma frente do `ux.css`.
- `static/mesa/mesa.css:54`, `:155`, `:206`, `:232-233`: brilhos que o detector **não** enxerga a
  partir destas páginas (variáveis que ele não resolve aqui). Não foram julgados nesta frente.
