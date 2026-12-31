# Fase: HUD enxuto da missão (Missão 13 do Astra, item 15 do Samuel)

Branch `caju/hud-missao`, base `main` `412f891`. Desenho da Missão 13 do Astra, aprovado pelo Erick
(ponteiro `missao13-astra-hud-lore.md` na pasta da orquestração). Só a Parte 1 (HUD); a Parte 2 (lore por partes)
é outra frente.

Regra: dentro da missão (solo e mesa em grupo, espelho único) o topo permanente mostra **só a barra de PV e a de
XP** do herói, com voltar à esquerda e "⋯" à direita. Saldo, dinheiro, turnos, sininho, avatar e nome do herói saem
do topo da missão (moram na Guilda / na ficha).

## Desenho técnico

- Componente único `static/hud-missao.js` + `static/hud-missao.css`, **baixados à parte** (a primeira tela está em
  230 KB de 240; o HUD não entra nela). O `app.js` pede o módulo ao abrir a missão (e no ócio do lobby, para não
  piscar o topo velho); o `grupo.js` pede ao abrir a mesa em jogo.
- O modo liga por CSS: `body:has(#jogo:not([hidden]))` (solo) e `body:has(#grupo-mesa[data-em-jogo]:not([hidden]))`
  (mesa em jogo; a sala de espera **não** é missão e segue com o topo de fora). Os botões antigos do topo
  (`#inicio`, `#abrir-ficha-aventura`, `.jogo-menu`, `#voz-alternar`, `#meta-jogo`, `#grupo-voltar`, `#grupo-ficha`
  ...) **continuam no DOM, só escondidos**: o HUD e o menu "⋯" disparam os mesmos botões, então nenhum fluxo
  (abandonar com confirmação, Início sem abandonar, ficha, voz) é reescrito.
- Faixa contextual separada do HUD (`#hud-contexto`): combate (alvo + barra do inimigo + iniciativa atual + 2
  próximos + "Ordem" + rodada) ou diálogo (retrato 36/44 px, nome, ocupação do NPC).
- PE sai do topo e vai para junto da ação (`.hud-pe`, acima do campo/cartas).
- Turnos: aviso discreto uma vez no último turno do dia; sem turno, painel inferior "Seus turnos acabaram"
  ([Ver opções de turnos] vai à Guilda e abre a Loja › Diamantes **sem abandonar**; [Voltar à aventura]).

## Critérios HUD-01..25

O arquivo-ponteiro só resume o desenho ("25 critérios HUD-01..25"); o texto integral ficou na conversa do
ChatGPT, fora do alcance desta cadeira. A lista abaixo foi **reconstruída do brief do Caju** (que detalha cada
regra do desenho) — divergência nomeada; se o texto do Astra numerar diferente, a mesa remapeia.

| # | Critério | Onde se prova |
|---|---|---|
| HUD-01 | Topo da missão só com PV e XP (+ voltar e ⋯): sem saldo, turnos, sino, avatar, nome do herói | checador |
| HUD-02 | Altura do HUD 56 px em 360×640 | checador |
| HUD-03 | Altura do HUD 64 px em 412×892 | checador |
| HUD-04 | Altura 68 px no desktop; conteúdo do HUD com no máx. 760 px, centrado | checador |
| HUD-05 | Voltar à esquerda, alvo de toque ≥ 44×44, com nome acessível | checador |
| HUD-06 | "⋯" à direita, alvo ≥ 44×44, `aria-haspopup`/`aria-expanded` | checador |
| HUD-07 | Nada de moldura de moeda, contador ou selo dentro do HUD | checador |
| HUD-08 | PV: coração + sigla PV visível, preenchimento #8C1C22, atual/máximo à direita | checador |
| HUD-09 | PV crítico (≤ 25%): coração fissurado + valor em #E07A7F; no máx. 2 pulsos | checador |
| HUD-10 | XP: estrela de 4 pontas + sigla XP, preenchimento #CFA94A, barra mais fina que a de PV | checador |
| HUD-11 | XP grande abreviado ("12,5 mil") e o exato no toque | checador + teste JS |
| HUD-12 | Dano confirmado: "−17 PV" junto da barra por 300–900 ms | checador |
| HUD-13 | Cura confirmada: "+12 PV" em #A9D79A (XP ganho: "+N XP") | checador |
| HUD-14 | Faixa de combate separada: alvo + barra do inimigo + iniciativa (atual + 2) + "Ordem" + rodada | checador |
| HUD-15 | PE junto da ação, nunca no topo | checador |
| HUD-16 | Faixa de diálogo: retrato 36 px (celular) / 44 px (desktop), nome e ocupação | checador |
| HUD-17 | Menu ⋯: Aventura (Ficha, Inventário, Árvore, Diário, Histórico) e Sistema (Preferências, Ajuda, Voltar à Guilda); Abandonar separado, vermelho suave, com confirmação | checador |
| HUD-18 | Seção Mesa (Participantes, Iniciativa completa) só na mesa em grupo; a Info da mesa saiu no cartão 146 | checador |
| HUD-19 | Menu em painel inferior no celular (≤ 85% em 360×640, ≤ 75% em 412×892) e lateral no desktop | checador |
| HUD-20 | Aviso discreto uma vez só ao atingir o último turno | checador + teste JS |
| HUD-21 | Sem turno: painel "Seus turnos acabaram" com [Ver opções de turnos] (Guilda, sem abandonar) e [Voltar à aventura] | checador |
| HUD-22 | Espelho único: a mesa em grupo usa o mesmo HUD (mesmo componente e medidas) | checador |
| HUD-23 | Fora da missão o topo segue com o saldo do #424; Licença SRD some na missão (#427) | checador |
| HUD-24 | Sem rolagem horizontal; todo controle do HUD/faixa/menu com toque ≥ 44 px | checador |
| HUD-25 | Contraste ≥ 4,5:1 nos textos do HUD/faixa/menu; sem violeta | checador |

## Checkpoint (fonte da verdade)

- [x] 0. Mapeamento: topo atual (barra-superior + `#jogo .topo` + `#cena-estado`), mesa (`grupo.js`,
  `meuTopo`/`meuMundo`), #403 (`caju/mesa-espelho-topo`, ainda fora da main), #424 (saldo), #427 (licença).
- [x] 1. Módulo `hud-missao.js/.css` (HUD, faixa, PE, menu, turnos) + `tests/js/hud-missao.test.mjs` (regras
  puras: abreviar, crítico, último turno, janela de iniciativa, NPC em conversa) — 5/5.
- [x] 2. Solo ligado (`app.js`): `carregarHudMissao` (tardio), `hudSolo` no `atualizarCena` e depois da ficha no
  `done`; `mostrarCota` → aviso do último turno; evento `cota`/`limite_ia` → painel sem turnos; `contextoDaCena`
  (combate/diálogo, usado também pela mesa).
- [x] 3. Mesa ligada (`grupo.js`): `hudMesa` a cada resposta; `data-em-jogo` só em ativo/encerrado; seção Mesa
  (Participantes, Iniciativa, Info); `d.limiteIa` → painel uma vez por mesa; voltar = `#grupo-voltar` (não sai).
- NOTA de ambiente: `/tmp` (tmpfs 512 MB) chegou a ficar 100% cheio por `/tmp/pytest-of-root` (de outras
  sessões). Rodar tudo com `TMPDIR`/`TMPPREFIX` em `tmp-testes` e sem heredoc.
- [x] 4. Testes de guarda `tests/test_hud_missao.py` (6) + versões: `app.js?v=120`, `grupo.js?v=34` (testes
  `test_ajustes_turno_v98`/`test_sala_fecha_pra_todos` acompanham), `hud-missao.*?v=1` (nunca publicado).
  Guardas vizinhas acompanham a regra nova sem afrouxar: `test_limite_ia_visivel` (o `limite_ia` também abre o
  painel sem turnos) e o arnês de `tests/js/entrada-saguao.test.mjs` (stubs `carregarHudMissao`/`hudSolo`).
  Na guarda de violeta, o comentário "Nada de violeta" do CSS não conta como cor.
- [x] 5. `scripts/ux/checar-hud-missao.mjs` nas 3 vistas (23/12, conta 3): **127 OK, 0 falhas** (HUD-01..25).
  O HUD-12 oscilava (~1.000 ms medidos do início do `atualizarCena`): o "−17 PV" passou a 800 ms e o checador
  mede do entrar ao sair do próprio aviso (MutationObserver) → 800–807 ms. `checar-hud.mjs`: 126 OK, 0 falhas.
- [x] 5b. Job "testes de tela" do CI rodado local (servidor próprio, banco próprio): `checar-ci` 239,
  `duelo-ao-vivo` 20, `duelo-cabecalho` 130, `termo-a1` 33, `saguao-link` 99, `herois-tecnicas` 63 — 0 falhas.
  `checar-aventuras` 341 OK e **1 falha causada pelo HUD**: em 360×640 o atalho "Votar na decisão" rolava a
  votação para trás do HUD grudado no topo. Causa corrigida: o HUD publica `--hud-rolagem` (altura do HUD + faixa
  quando gruda) e a página usa `scroll-padding-top` só no modo missão.
- [x] 5c. (23/12, retomada depois da reciclagem do ambiente) A 2ª rodada do `checar-aventuras` **ainda falhava** no
  mesmo ponto: a sonda mostrou a caixa da votação parada 144 px abaixo do topo = `scroll-padding-top` do HUD (64)
  + `scroll-margin-top: 5rem` da votação (`ux.css`, #306, que guardava lugar para o topo antigo da mesa). Contados
  em dobro, os votos caíam atrás do painel da ação (367 px de 640). Causa corrigida no `hud-missao.css`: com o HUD,
  na mesa em jogo, a votação fica com `scroll-margin-top: 0` (o padding do HUD já desconta o topo).
- [x] 6. Verificação da casa (23/12, depois das correções): servidor próprio (porta 8791, banco próprio):
  `checar-hud-missao` **134 OK, 0 falhas** (HUD-01..25; 23 por vista + HUD-02/03/04, um por vista),
  `checar-hud` 126 OK, `checar-aventuras` **342 OK, 0 falhas**, `checar-ci` 239, `duelo-ao-vivo` 19 (duelo de 5
  turnos), `duelo-cabecalho` 130, `termo-a1` 33, `saguao-link` 99, `herois-tecnicas` 63 — 0 falhas. Pytest focado
  (100 arquivos da vizinhança) 1196 OK / 3 pulados; JS 325/325; `ruff check .` limpo; catraca rc 0.
  `docs/mapa-do-que-falta.md` não tem item desta frente (nada a marcar). Merge de teste contra a `origin/main` do
  último fetch: sem conflito. **Frente fechada; falta só publicar (mesa).**
- [x] 7. Atualizada contra a `main` `dee226b2` (já com #403, #437, #442, #446). O git não acusou conflito de texto; os de
  comportamento foram resolvidos assim: (a) o `#grupo-estado` (Vida/PE/XP do #403) segue a regra do `#cena-estado` e
  some com o HUD, para não repetir PV e XP; (b) o "Silenciar os sons" que o #403 pôs no ⋯ antigo da mesa entrou no ⋯ do
  HUD; (c) o `checar-mesa-topo` barra o HUD e prova o topo espelho como reserva (o que fica se o HUD não baixar).
  Versões: `app.js?v=120`, `grupo.js?v=34` (daqui), `ux.css?v=20`, `gravura.css?v=120`, `acao.js?v=7` (da main).
  Provas: `checar-hud-missao` 137, `checar-hud` 122 (o #442 tirou 4 checagens do nome cortado), `checar-aventuras` 342,
  `checar-mesa-topo` 117, `checar-caixa-acao` 111, `checar-treino` 33, `checar-ci` 239, 0 falhas; pytest completo 6352.

## Divergências nomeadas

- **Lista HUD-01..25 reconstruída** do brief (ver acima).
- **#403** (já na main; ver o item 7 do checkpoint). Esta frente não copia nada dele:
  o HUD é um componente novo, em arquivos novos, que **substitui** o topo da mesa só com a partida em jogo. Onde os
  dois tocam os mesmos arquivos (`index.html`, `app.js`, `grupo.js`, versões `?v=`), o conflito é de versão/linha,
  não de regra: com os dois na main, o topo de fora da missão é o do #403/#424 e o de dentro é este HUD.
