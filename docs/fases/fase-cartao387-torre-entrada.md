# Fase — Cartão 387 · Auditoria 108 · F8 Entrada da Torre (visual) — R63, R64

Branch `caju/cartao387-torre-entrada` · Conta 2 · base `1b2580a9`.
Fonte: `auditoria-108-rodada-nova-30-12.md` (R63, R64; linha F8). Arquivos: `static/torre.js`, `static/torre.css`.

## Escopo

- **R63** (página 70% vazia para herói sem acesso): a entrada ganha uma capa desenhada, a **escada**. São os 20
  andares da escada escrita como degraus de traço (apagados acima do ponto alcançado), os marcos (5º, 10º, 15º,
  20º) em ouro, a escada seguindo tracejada acima do 20º (a Torre é infinita desde o cartão 336) e o 1º guardião
  **em silhueta** (a silhueta genérica do Bestiário: nada é revelado antes da hora, cartão 131). Componente
  novo e plano (regra 10): SVG sem caixa, sem borda.
- **R64 (parte visual)**: o subtítulo dizia "20 andares" numa Torre sem topo. Agora diz "sem topo" quando
  `catalogo.infinita`, e o número de andares só na Torre com topo. O nome é um só, "Torre Infinita".

## Fora (com dono)

- Textos do servidor de R64: "Guilda do Arremate" e "Falta: concluir a primeira missão" (`app/guilda.py`,
  `acesso`), e "(Taro está no 1)" (`app/torre_servico.py`, `porteiro`). São da frente F1 (texto de tela no servidor).
- Arte ilustrada da capa: é gate criativo do Erick. Esta fase não gera arte.
- Decisão do Erick sobre "Torre no menu antes do nível 3": nada muda, a Torre segue no menu como hoje.

## Checkpoint

- [x] documento da fase (branch no remoto; **PR não aberto**: o conector do GitHub negou `create_pull_request`
      nesta sessão, título e corpo abaixo)
- [x] escada (torre.js + torre.css)
- [x] subtítulo sem contradição ("Um guardião por andar, sem topo")
- [x] gates: ruff ok; catraca ok; trava anti-IA torre.css 0 → 0; pytest (csp, peso do front, design, saguão,
      torre_*, rankings_torre) 219 passed / 102 skipped; JS 656/656
- [x] prova visual: `scripts/ux/checar-torre.mjs` no ramo, tudo OK nos 3 tamanhos (sem rolar de lado, sem caixa
      dentro de caixa, sem erro de JS). Capturas em `orquestracao-claude/387-tmp/cap/` (torre-cadeado-*,
      torre-entrada-*, torre-fim-*)
- [x] relatório em comentarios/

## Notas

- A escada usa só o que `/api/torre` já devolve (`catalogo.andares`, `catalogo.infinita`, `catalogo.marcos`,
  `herois[].andar`, `ultima.andarMaximo`): nenhuma mudança no servidor.
- Degraus acesos até o ponto alcançado (subida em curso ou última subida). A silhueta é a genérica do Bestiário.
- O SVG é `aria-hidden`; o sentido vai na legenda (`figcaption`), que o leitor de tela lê.
- Divergência do plano: a auditoria sugere "capa da Torre" com arte; sem arte aprovada no repositório, a capa é
  a escada em traço. A arte fica para gate criativo do Erick.

## PR (pronto para abrir)

Título: `Cartão 387 — Auditoria 108 · F8 Entrada da Torre: a escada e o subtítulo sem topo (R63, R64)`
Corpo: Escopo + Fora + Checkpoint + Notas acima.
