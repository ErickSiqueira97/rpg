# Fase — Ajuste 2: o visualizador de mapa no celular

Branch `caju/mapa-visualizador` (conta 3). Relatos do Erick em produção, 20/12 19:01, com prints.
Escopo: só o visualizador (`static/mapa.js`, `static/mapa.css`, as regras do mapa em `static/ux.css`) e o checador.
Não muda conteúdo de mapa (pontos, rotas, arte) nem a exploração. Não depende do #313 (névoa) nem do #327 (modal).

## Onde o mapa abre

- Tela da missão: no celular, a aba **Mapa** (`#jogo-abrir-mapa`) e a bússola abrem `rpgMapa.abrir` (tela cheia,
  `cobrir: true`); a miniatura da aba Missão é só leitura. No computador, `#missao-mapa` é o mapa interativo embutido e
  "Ver em tela cheia" abre o mesmo diálogo.
- Aventuras: o detalhe monta a miniatura só leitura (`.prep-mapa`) e "Abrir mapa" chama o mesmo `rpgMapa.abrir`.
  Logo, a correção no diálogo de tela cheia e no `montar` vale para os dois contêineres (o detalhe em modal do #327 só
  muda quem chama).

## Diagnóstico (reproduzido com a missão "A muralha de Brumal", 9 marcos)

Sonda em 360×640, 412×892 e 1366×768, abrindo pela tela da missão:

| Tela | viewBox na abertura | área do svg | zoom (topo) | "Ver como lista" (topo) |
|---|---|---|---|---|
| 360×640 | x 225, largura 549 de 1000 | 345×440 | 519 | 517 |
| 412×892 | x 299, largura 402 de 1000 | 397×692 | 745 | 769 |
| 1366×768 | x −108, largura 1216 de 1000 | 1042×600 | 681 | 698 |

1. **Abre "estourando".** A área do svg em tela cheia tem altura fixa (`calc(100dvh - 12.5rem)` / `10.5rem`), sem
   relação com a proporção da carta (10:7). Daí dois caminhos ruins: `vistaInteira` encaixa a carta inteira e sobra
   faixa morta em cima e embaixo (o print "pequeno no meio de um contêiner alto"); e, para esconder essas faixas, a D3
   criou `preencherAltura`, que com a tela em pé corta a carta na altura e mostra só 40–55% da largura (o print do
   "zoom excessivo": em 412×892 só 402 de 1000 unidades à vista, marcos de fora). No computador a área é mais larga
   que a carta e sobra faixa dos lados.
2. **Rótulos cortados.** `rotuloDoNo` escolhe a âncora (início/meio/fim) e o lado (acima/abaixo) pela posição do ponto
   na **carta** (`x < 22%`, `y > 74%`), não na **vista**. Com zoom ou deslize, um ponto perto da borda da vista põe o
   nome para fora, e o svg corta ("…selheira de", "Descobrir o que o porão do…"). `evitarSobreposicao` só cuida de
   rótulo contra rótulo, nunca contra a borda.
3. **Controles fora do lugar.** Os botões +/−/Enquadrar vivem na `.mp-faixa`, *abaixo* da carta (decisão antiga de
   "nunca cobrir a arte"). Em tela cheia, `.mp-tela-corpo > .mp` é uma grade `minmax(0,1fr) auto`: a primeira linha
   encolhe abaixo do conteúdo (svg de altura fixa + faixa), o conteúdo vaza por cima da linha de baixo e a faixa com
   os botões fica desenhada sobre "Ver como lista" (sobreposição medida nas três telas, inclusive no desktop).

## Plano

1. **Enquadrar = caber tudo, sem faixa.** A área do mapa ganha a proporção da própria carta (`aspect-ratio` vindo de
   `coord`, em JS) e, em tela cheia, a largura é limitada pela altura disponível (`min(100%, altura × proporção)`),
   centrada. Com a área na proporção da carta, `vistaInteira` = a carta exata: nada cortado, nada sobrando.
   `preencherAltura` sai (era o zoom excessivo). A grade `1fr/auto` da tela cheia sai: o corpo rola se precisar.
2. **Rótulo nunca sai do mapa.** Depois de escalar, cada rótulo visível é medido contra a área do svg: se o ponto
   está fora da vista (ou colado na borda), o rótulo se esconde; senão, desliza para dentro na horizontal e troca de
   lado (abaixo↔acima) na vertical. A colisão entre rótulos roda já com a posição final. Os controles entram como
   obstáculo (rótulo não fica embaixo dos botões). O deslize continua limitado à carta (`limitar`).
3. **Controles dentro do mapa.** +/−/Enquadrar ancorados no canto inferior direito, dentro do `.mp-quadro`
   (posição absoluta), em linha (a carta é deitada: a linha cobre menos que a coluna), 48 px de toque, planos. A legenda fica na faixa de baixo, sozinha.
4. **Abertura animada e já enquadrada.** O diálogo e a carta entram com a linguagem das outras aberturas
   (`opacity` + leve `translateY/scale`, ~260 ms), com a vista já no "caber tudo" desde o 1º quadro; com
   `prefers-reduced-motion` (ou `reduzirMovimento`), sem animação.
5. **Checador** `scripts/ux/checar-mapa.mjs` (+ `semear_mapa.py`, herói rank S com Brumal aberta), em 360×640,
   412×892 e 1366×768: (a) ao abrir, todos os marcos dentro da área do mapa e da janela, viewBox = carta (±2%) e
   área do svg na proporção da carta (sem faixa morta); (b) com zoom máximo, deslizando ao extremo nas 4 direções,
   nenhum rótulo visível fora da área do mapa; (c) controles dentro do retângulo do mapa e sem sobrepor a faixa, o
   painel e "Ver como lista"; (d) animação ligada e desligada com movimento reduzido. Mais o mapa embutido do desktop.
6. Testes da casa, catraca, paleta, peso, `?v=` no `index.html`.

## Aceite

- [x] 360×640, 412×892, 1366×768: abre com a carta inteira, sem faixa morta e sem zoom além do necessário.
- [x] Em qualquer zoom/deslize, nenhum rótulo fora do mapa.
- [x] Controles dentro do mapa, nunca sobre o painel de baixo.
- [x] Abertura animada; parada com movimento reduzido.
- [x] `checar-mapa` + `checar-ci` verdes; `node --test tests/js`; pytest focado; ruff; catraca; paleta; ≤ 240 KB.

## Desvios (para o corpo do PR)

- Revoga a decisão "controles sempre fora da arte" (comentário em `mapa.js`/`mapa.css`) — o brief pede dentro do mapa.
  Mitigação: canto inferior direito, em linha, botões planos (sem borda, Regra 10), e rótulos tratam os botões como obstáculo.
- Revoga o `preencherAltura` da D3 ("carta ocupa a altura toda com a tela em pé"): ele era o zoom excessivo. A D3
  queria "sem faixa escura em cima e embaixo"; agora isso vem da área na proporção da carta (o teste da D3 continua
  valendo: a área não é mais alta que larga, então não há faixa).
- No celular estreito o "Enquadrar" vira só o ícone ⤢ (nome acessível "Enquadrar o mapa todo"), para os três caberem no canto.
- Achado de passagem, corrigido: no computador (`data-largo`) a regra que mostra todos os rótulos vencia o
  `data-oculto` na especificidade, e os rótulos que a colisão mandava sumir ficavam empilhados ("Conselheira de luvas
  brancas" três vezes, em Brumal). Mesmo sistema de rótulos, por isso entra aqui.
- Tela cheia no celular: o conteúdo começa no topo, com folga do × fixo (ux.css); o que sobra fica embaixo da lista,
  fora do mapa (a carta deitada numa tela em pé não preenche a altura sem cortar ou sem faixa: escolhemos caber tudo).
- Testes que fixavam as decisões revogadas foram reescritos para cobrar o novo desenho (não afrouxados):
  `test_design_d3::test_mapa_em_pe_ocupa_a_altura` → `test_mapa_em_pe_sem_faixa_morta`;
  `test_mapas::test_tela_cheia_abre_enquadrada_com_controles_fora_da_arte_e_teclado` → `..._com_controles_no_mapa_...`;
  novos `test_rotulo_nunca_sai_do_mapa` e `test_mapa_abre_animado_e_respeita_movimento_reduzido`.
  `tests/js/dom-minimo.mjs` ganhou `style.setProperty` (o DOM falso não tinha; o código usa a API padrão).
- `semear_mapa.py` põe rank S e nível 17 direto na ficha, só no banco de teste (o guarda recusa DATABASE_PATH que não
  seja temporário): Brumal pede rank S e não há caminho rápido pela API.
- `checar-mapa.mjs` ainda não está no workflow do CI (`.github/workflows`): fica para o Caju decidir se entra como
  etapa nova (precisa de `PYTHON`/`DATABASE_PATH` iguais aos do servidor; no CI, `python` e `/tmp/rpg-ci.sqlite`, que
  são os padrões do script).

## Checkpoint

- [x] Diagnóstico reproduzido (sonda) e documento da fase.
- [x] `mapa.js`: área na proporção da carta (`aspect-ratio` + `--mp-razao`), `preencherAltura` removido, rótulos
  presos à área visível (desliza/espelha/some), zoom dentro do `.mp-quadro`, abertura animada. `mapa.css`/`ux.css`:
  tela cheia em fluxo (sem a grade 1fr/auto), largura limitada pela altura, zoom no canto, oculto vence o largo.
  Sonda depois: 360×640 vista = carta (1000×700), svg 347×243; 412×892 svg 399×279; 1366×768 svg 811×568; zoom
  dentro do quadro; "Ver como lista" abaixo da legenda sem sobreposição.
- [x] `checar-mapa.mjs` + `semear_mapa.py`. Contra o visualizador da main: **29 falhas** (os 3 defeitos nas 3 telas,
  no embutido e no Aventuras). Com esta branch: **39 OK, tudo certo**.
- [x] Achado no checador: o teste de "fora" usava a caixa de colisão (+2 px), e o rótulo empurrado até a borda sumia;
  corrigido (`fora` mede o texto).
- [x] Testes reescritos para o novo desenho; `?v=` (mapa.js/mapa.css 22, ux.css 13 no index e no changelog).
- [x] Verificação final: `checar-mapa` 39/39; `checar-ci` exit 0 (227 OK; só o AVISO de baseline de acessibilidade que
  já encolheu, pré-existente); `node --test tests/js` 270/270; pytest focado (mapas, telas, peso, paleta,
  mesa_entrega) 108 passed; `ruff check app` limpo; catraca exit 0 (55 funções > 12, mypy 0) sem mexer no teto.
- Fora do CI e quebrados antes desta frente (não são do mapa): `checar-d3.mjs` para em `#tela-tab-saga` (não existe
  mais); `checar-jogo.mjs` passa todas as etapas de mapa e depois para no rascunho (`#texto` invisível após a viagem).
