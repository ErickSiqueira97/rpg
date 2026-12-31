# Fase — Impeccable estático: dark-glow e listras (páginas fora do jogo)

Frente da conta 2, ordem do Erick (25/12 08:47): "Coloca todo mundo finalizando o anti ia".
Item 8 da lista de resíduos da reauditoria de 25/12. Branch `caju/impeccable-estatico`, base main
`2fc60aa8`. Sem push nem PR nesta sessão: a mesa publica.

**Escopo:** só os grupos `dark-glow` e `repeating-stripes-gradient` do Impeccable estático, nas
páginas `index.html`, `admin.html`, `changelog.html`, `privacidade.html`, `excluir-conta.html`,
`art/ancora.html`, `art/inventario-ancora.html` e `mesa-prototipo.html`.
**Fora:** `static/ux.css` (frente `caju/ux-residuais`), os outros 5 grupos do Impeccable, pins `?v=`.

## Medição-base (reconfirmada no worktree, head `2fc60aa8`)

`impeccable detect --json static/` = **28** achados, idêntico ao JSON da mesa
(`impeccable-estatico-base-2fc60aa8.json`): dark-glow 8 · listras 7 · bounce-easing 5 ·
tight-leading 3 · skipped-heading 2 · border-accent-on-rounded 2 · cramped-padding 1.

Stylelint da casa (`scripts/anti-ia/stylelint-tokens.config.cjs`): `gravura.css` **1** (o
`.banner-nevoa`, com dono) · `mesa/mesa.css` **16**.

## Onde mora cada achado (bisseção numa cópia do `static/`)

O detector agrega 1 achado por página e grupo. Para achar a declaração, cada candidata foi apagada
numa cópia e o detector rodou de novo. Só as sombras **com desfoque** contam; anel sem desfoque
(`0 0 0 1px`) não acusa.

| Declaração | Grupo | Páginas que ela acusa | Juízo |
|---|---|---|---|
| `gravura.css:3158` `.tec-no[data-situacao="pronto"] .tec-medalha` halo dourado `0 0 14px 4px` | dark-glow | as 5 com gravura (`#a8822a`) | **corrige**: halo de agência dourado (§4/§8) vira filete de tinta |
| `gravura.css:3159` `.tec-no-nome` `text-shadow: 0 0 3px/6px var(--papel)` (+ `:3160` `.tec-no-nivel`, mesmo mecanismo) | dark-glow | as 6 com gravura (`#eee2c6`) | **corrige** (ver checkpoint) |
| `ux.css:2275-2277` `@keyframes` com halo de ouro `0 0 14px` | dark-glow | index, changelog, privacidade, excluir-conta | **resíduo com dono** (frente do ux.css) |
| `art/inventario-ancora.html:25` `.prancha::after` vinheta `inset 0 0 40px rgb(60 35 10 / 55%)` | dark-glow | inventario-ancora (`#3c230a`) | **corrige**: vinheta neutra |
| `mesa/mesa.css:56` dado 2D falha `0 0 8px #7a1c1c` | dark-glow | mesa-prototipo | exceção: sinal de estado + dado da mesa (§6) |
| `mesa/mesa.css:58` dado 2D arcano `0 0 6px #a98bff` | dark-glow | mesa-prototipo | **corrige**: o próprio comentário diz "sem clarão" |
| `mesa/mesa.css:304` convés `inset 0 0 70px rgba(10,30,40,.65)` | dark-glow | mesa-prototipo | exceção: tampo da mesa (§6 S20/S21/D8) |
| `mesa/mesa.css:326` carta `inset 0 0 50px rgba(60,35,10,.55)` | dark-glow | mesa-prototipo | exceção: tampo da mesa (§6 S20/S21/D8) |
| `mesa/mesa.css:333-334` destaque crítico (20 natural) | dark-glow | mesa-prototipo | exceção: sinal de estado (crítico) |
| `gravura.css:134` pauta do textarea | listras | as 6 com gravura | exceção F4f (papel pautado FICA) |
| `gravura.css:2943` hachura 45° do ícone de reserva | listras | as 6 com gravura | **corrige**: superfície lisa |
| `gravura.css:3136` hachura 135° da vaga livre | listras | as 6 com gravura | **corrige**: superfície lisa (a borda tracejada já diz "vaga") |
| `ux.css:2153` hachura | listras | index, changelog, privacidade, excluir-conta | resíduo com dono (frente do ux.css); mascarado pela pauta |
| `mesa/mesa.css:301-302, 419` tábuas e juntas do convés | listras | mesa-prototipo | exceção: tampo/veio de madeira (§6 S20/S21/D8) |

Fora do alcance do detector a partir destas páginas (não mexer, só registrar): `mesa.css:54`,
`:155`, `:206`, `:232-233` (variáveis que o detector não resolve nestas páginas).

## Plano (commits pequenos por arquivo-fonte)

1. `static/gravura.css` — 3158, 3159/3160, 2943, 3136.
2. `static/mesa/mesa.css` — 58.
3. `static/art/inventario-ancora.html` — vinheta neutra.
4. `scripts/anti-ia/excecoes-paginas.md` — exceções, uma por ocorrência.
5. Verificação completa + prova visual A/B; relatório na mesa.

## Checkpoint

- [x] Medição-base reconfirmada (28, igual à da mesa).
- [x] Bisseção: declaração exata de cada achado (tabela acima).
- [x] gravura.css — `:3158` halo dourado do nó pronto → `box-shadow: 0 0 0 2px var(--carmim)` (filete da
  tinta, sem desfoque); `:3159-3160` halo de papel do nome/nível → contorno nítido `-webkit-text-stroke`
  em `var(--papel)` com `paint-order: stroke fill` (mesma função de recortar o fio da trilha atrás das
  letras, sem brilho); `:2943` hachura 45° da medalha de reserva sai (fica o degradê radial);
  `:3136` hachura da vaga livre → `background: transparent` (a borda tracejada já diz "vaga").
  Detector: 28 → 26 (dark-glow sai de admin e ancora; as listras seguem pela pauta F4f).
  Páginas estáticas: 0 px de diferença nas 3 telas; a mudança só aparece no hub antigo de Técnicas.
- [x] mesa/mesa.css — `:58` sai o `text-shadow: 0 0 6px #a98bff` do dado 2D no Lance Arcano; o dado
  herda a sombra neutra da base (`0 1px 2px #000`). Efeito colateral bom, medido: antes o halo violeta
  cobria o sinal do 1 natural (`.destaque.falha`) no Lance Arcano; agora o sinal de falha volta a valer
  também ali. Cor violeta e selo "Lance Arcano" iguais. O resto da folha é tampo/dado (exceções).
- [x] inventario-ancora.html — `<style>` linha 25: vinheta da prancha `rgb(60 35 10 / 55%)` →
  `rgb(0 0 0 / 55%)` (mesmo raio, mesma força, cor neutra). Detector: 26 → 25.
- [x] excecoes-paginas.md — 9 exceções (P1 pauta F4f; P2–P4 e P6–P7 tampo da mesa; P5, P8, P9 sinal de estado do dado).
- [x] Impeccable 28 → 25 (dark-glow 8 → 5; listras 7 → 7, todas sustentadas por exceção ou resíduo
  com dono; os outros 5 grupos intactos). Stylelint gravura 1 → 1, mesa 16 → 16. Trava do Padrão:
  "Nenhum arquivo mudado piorou" (0 textos do Vale mudados). Catraca limpa; ruff limpo.
- [x] Testes focados + vizinhança: 99 arquivos (os 97 de `tests/` que citam as páginas/folhas +
  `test_csp_estilo`, `test_mesa_entrega`, `test_peso_do_front`, `test_paleta_fixa`): **1087 passed**.
- [x] Prova visual A/B nas 3 telas (servidor falso com `FEATURE_ARVORE=0` pra desenhar o hub antigo de
  Técnicas, onde moram as peças do gravura.css): as 8 páginas do escopo dão **0 px** de diferença, menos
  `inventario-ancora` (só a vinheta da prancha); no jogo, a diferença fica na trilha (nó pronto, nomes),
  na vaga livre e nas medalhas de reserva; a mesa 2D só muda no Lance Arcano. Mochila: 0 px.
  Provas em `~/workspace/orquestracao-claude/impeccable-estatico-provas/` (antes/, depois/, lado-a-lado/,
  diferencas.tsv). O nó "pronto" foi marcado no DOM, igual no antes e no depois (o servidor falso não
  chega a técnica descoberta).

## Divergências do plano (nomear no corpo do PR)

- O brief esperava zerar dark-glow e listras nas páginas do escopo, restando exceção ou resíduo com
  dono. Fechado assim: **dark-glow 8 → 5**, **listras 7 → 7**. Os 5 dark-glow restantes são 4 do
  `ux.css:2275-2277` (resíduo da frente do ux.css) + 1 da mesa-prototipo (exceções P5–P9). As 7 listras
  seguem porque cada página tem ao menos uma ocorrência que FICA: pauta F4f (6 páginas) e tampo da
  mesa (mesa-prototipo); as hachuras de enfeite do gravura.css saíram, mas ficam mascaradas pela pauta.
- As correções do gravura.css só aparecem no **hub antigo de Técnicas** (válvula `FEATURE_ARVORE=0`) e na
  medalha de reserva; a Árvore ligada por padrão não usa essas classes.
- Lance Arcano é cosmético pago: no 2D perdeu só o halo violeta (o comentário da regra já pedia "sem
  clarão"); o 3D não foi tocado.
- Pins `?v=` não renumerados (o servidor troca `?v=` pelo hash do conteúdo, `app/estaticos.py`).
