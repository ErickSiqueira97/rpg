# Fase F4a residual: hierarquia de títulos no celular

Frente da auditoria anti-"cara de IA" (F4). O levantamento do Duet (23/12) derrubou quase tudo da F4a como artefato
de medição (h1 do lobby visually-hidden no computador, h1 do admin escondido até o login, `mesa/mesa.html` inexistente).
Sobra o resíduo real, só no celular. Worktree `rpg-f4a-sasa`, branch `caju/f4-hierarquia-titulos`, saída de
`23576e97` (main). Sem push e sem PR: a mesa publica.

## Régua

Em cada tela, o h1 **à vista** é o maior texto (empate vale; o h1 nunca fica abaixo). Ajusta o h1 para cima ou o
número para baixo, o que perturbar menos o desenho. Paleta e layout não mudam. Telas fora da lista não mudam.

## Medição de partida (navegador, `scripts/ux/checar-hierarquia-titulos.mjs`, main `23576e97`)

| Tela | 360×640 | 412×892 | 1366×768 |
|---|---|---|---|
| #duelo | **h1 22,4 px < placar (PV e "VS") 23,2 px** | h1 24,7 ≥ 23,2 | h1 35,2 ≥ 28 |
| #lobby (Ranqueada) | h1 23,2 px escondido; divisão 28 px | igual | h1 38,4 escondido |
| #jogo (cartão dos dados) | h1 21,4 px escondido pelo HUD; número 38,4 px | h1 21,7; 38,4 | h1 27,2; 38,4 |
| #jogo (Ficha aberta) | h2 da Ficha 32 px | 33 px | 41,6 px |

## Divergência do levantamento (para o corpo do PR)

Dos três casos, **só o duelo é real**. Os outros dois são o mesmo artefato que o Duet achou no computador, agora no
celular:

- **#lobby:** o topo inteiro do lobby é `<header class="topo visually-hidden">` (`static/index.html:186`) em todos
  os tamanhos. O detector leu os 1,45rem do `#lobby .topo h1` no celular (`ux.css`, `@media (max-width: 40rem)`),
  mas o h1 fica num recorte de 1 px, só para o leitor de tela. Não há título à vista para a divisão da ranqueada
  (28 px) ou o selo de rank da carta (23,2 px) passarem. Mudar isso seria criar um título visível no lobby, o que
  mexe no layout (fora do escopo).
- **#jogo:** o HUD da missão baixa junto com a missão (`app.js`, `carregarHudMissao()` em `abrirSaga`) e esconde o
  topo antigo com o h1 (`hud-missao.css:27`) em todo tamanho. O h1 só aparece se o HUD não carregar. Encolher o
  número dos dados (38,4 px, o destaque do cartão) para ganhar de um título que não está na tela mudaria o que todo
  jogador vê por nada. A Ficha da aventura é um diálogo por cima, com o próprio título (h2).
- **`.carta-rank`:** o único lugar onde aparece é a capa da carta, onde já é `--fs-2xl` (23,2 px) no celular. A
  regra `#lobby .carta-rank { font-size: var(--fs-3xl) }` no `@media (max-width: 40rem)` de `ux.css` perde para a da
  capa (código morto; deixado como está, fora do escopo).

O checador trava os três: compara quando o h1 está à vista e confere que o do lobby segue visually-hidden e que o
topo da missão sai quando o HUD monta. Se um dia um deles aparecer, a régua passa a valer ali.

## Passos

- [x] 1. Documento da fase — `63d848b7`.
- [x] 2. Checador `scripts/ux/checar-hierarquia-titulos.mjs`; na main falha só o duelo em 360 — `e70e27b5`.
- [x] 3. #duelo: piso do h1 de 1,4rem para 1,5rem (`gravura.css`), `?v=121 → 122` nas cinco páginas — `e9a135a7`.
      360: 22,4 → 24 px. 412 e computador iguais (o `6vw` já passava do piso).
- [x] 4. #jogo e #lobby: sem mudança (artefato, acima).
- [x] 5. Provas: checador verde nos três tamanhos; `checar-duelo-cabecalho` 216 OK (rodado numa cópia em série e
      com `--no-sandbox`: o original abre 5 contextos em paralelo e o Chromium caía por memória nesta máquina, antes
      de qualquer asserção); `checar-duelos` 114 OK; `checar-duelo-ao-vivo` verde; stylelint de tokens no
      `gravura.css` 1013 avisos antes e 1013 depois, mesmo conjunto, zero erro de sintaxe. Prints em
      `docs/ux/capturas/f4a-hierarquia/`.
- [x] 6. Testes Python da vizinhança (76 arquivos): 903 passaram. RESUMO.md escrito. Fase fechada.
