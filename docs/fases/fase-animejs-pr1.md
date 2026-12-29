# Fase — Anime.js, PR 1 (cartão 135): o motor de animação entra no jogo

Ordem do Erick (24/12 01:29, reforçada em 25/12): implementar o Anime.js para melhorar a animação do jogo em geral.
Este é o PR 1 da frente, pequeno e de ciclo completo. Branch `caju/animejs-pr1`, criada da main `a66cb020`.
Cadeira: perfil padrão (Sasa), sob coordenação do Caju. A mesa publica (sem push, PR nem merge daqui).

Briefs que mandam: `brief-animejs-pr1.md` (escopo fechado) e `brief-animejs-pr1-sessao.md`, mais o Padrão
Anti-IA (`padrao-anti-ia.md`, §1, §4, §5, §7 e §8). O cartão 104 (rolagem em tela cheia) é frente própria e
fica fora: confete só no 20 natural e nada de dado genérico valem aqui como fronteira.

## Escopo

1. Vendoring do Anime.js v5.1.0 (`static/vendor/anime.umd.min.js`), carregado só no `static/index.html`, sem CDN.
2. Ajudante da casa `static/animar.js` (`window.rpgAnimar`): uma entrada só para as animações do jogo.
   - `prefers-reduced-motion` ligado: estado final na hora, sem movimento;
   - um toque em qualquer ponto leva toda animação em curso ao estado final;
   - animação é enfeite assíncrono: nada espera por ela; sem o Anime.js, a tela fica no CSS normal (o estado final).
3. Cartas de Aventuras em cascata: na primeira vez que um rank abre e a cada troca de rank.
4. Dano flutuante na missão (solo e mesa em grupo): o número sobe a partir do cartão do inimigo e some.

Fora deste PR: coreografia da rolagem em tela cheia (104), traço no mapa, mochila, cerimônias, selos.

## Decisões de desenho

- **Carga:** sob demanda (ver Divergência 1). O `app.js` baixa o `animar.js` pelo `carregarTardio` quando
  Aventuras ou a missão abrem, e o ajudante baixa o bundle UMD local (`static/vendor/`). O global `anime` (com
  `animate`) é lido na hora de animar. Sem o global, o ajudante não faz nada e a tela fica no CSS normal. Com
  movimento reduzido, o bundle nem é baixado.
- **Estado final = CSS normal.** A animação só sai dele com `from` (opacidade e deslocamento iniciais) e volta;
  ao terminar (ou no toque, ou na rede de segurança por tempo), o ajudante devolve o estilo inline original
  (`revert`), então nenhuma carta fica presa em `opacity: 0`.
- **Cascata:** 45 ms entre cartas, 300 ms por carta, teto de 600 ms no total: as cartas além da sétima chegam
  juntas com a última da cascata (o atraso de cada uma é `min(i × 45, 600 − 300)`). Tudo chega completo e
  visível; nada de lista que abre. Dispara quando a chave (vista + rank) muda e a lista está à vista; reentrar na
  aba com o mesmo rank não repete.
- **Dano flutuante:** o número é a diferença de PV do inimigo entre dois estados do servidor (o PV que o cartão
  mostrava antes e o que mostra agora), no mesmo `desenharCombate` que a missão e a mesa em grupo já usam. Nunca é
  número calculado na tela: é exatamente o que a barra e o "x/y PV" do cartão mostram. Fica `aria-hidden`, não entra
  no log, não segura o próximo lance. Cor e tamanho reusam o tratamento do dano no placar (`--carmim`, `--fs-xl`,
  `--texto` 600). Sobe e some em ~900 ms, com leve overshoot de escala no nascimento (`outBack`, sem mola).

## Divergências do plano (nomeadas)

1. **Carga sob demanda, não `<script>` no `index.html`.** O brief manda carregar o bundle no `index.html`. A primeira
   tela já estava em 238,8 KB gzip com o teto de 240 KB imposto por `tests/test_peso_do_front.py`; o bundle soma
   44,5 KB gzip (283 KB no total) e até o `animar.js` sozinho no HTML levava a 239,9 KB, sem folga para o resto do PR.
   Enfraquecer o teste é proibido; a causa é carregar na primeira tela o que ela não usa (a primeira tela é Heróis;
   Aventuras e a missão já baixam à parte). Então o `animar.js` e o bundle baixam pelo `carregarTardio` da casa
   quando Aventuras ou a missão abrem (`prepararAnimacao` no `app.js`), do mesmo arquivo local e com o `?v=` da casa
   (o servidor troca pelo hash do conteúdo). Só o `index.html` os usa; nada de CDN; o app empacotado não depende de
   rede. A primeira tela não muda de peso por causa deste PR.

## Tensões registradas (não escondidas)

- **Auditoria 141, A6 ("combate: bônus muda sem explicação, dano não fecha PV").** O dano flutuante mostra os PV
  que o inimigo perdeu entre dois estados do servidor; o placar da mesa mostra o "Dano N" do golpe. Se a
  matemática sob achado fizer os dois divergirem, a animação **não corrige nem esconde**: ela segue a barra de PV,
  e a divergência continua visível no placar e no log como antes. PV perdido por outra fonte no mesmo estado
  (sombras, aliado na mesa) entra no mesmo número, porque é o que o cartão mostra.
- **Auditoria 141, A2 ("toast velho de dano na tela de recompensas", "PV do cabeçalho atrasado").** O dano
  flutuante vive dentro do cartão do inimigo e some com ele: o próximo desenho do combate o apaga, então não
  pode sobrar na tela de recompensas. A primeira vez que um combate é desenhado (recarga, volta à missão) não
  gera número: só uma queda de PV vista ao vivo gera.
- **Padrão §8 (mola/elástico só na cerimônia).** O brief pede overshoot de escala no nascimento do número. Fica
  um `outBack` curto (só a escala, sem oscilar), não mola nem elástico; se a mesa entender que é cerimônia, sai
  numa linha.
- **Padrão §4 (primeira tela ≤ 240 KB).** O bundle tem 131.263 B (44,5 KB gzip). O brief assumia a tensão de
  carregá-lo no `index.html`; a medição mostrou que isso estourava o teto, então ele saiu da primeira tela
  (Divergência 1). Medição antes e depois no checkpoint abaixo.

- **Aparelho afogado e carga sob demanda (medido na retomada, não corrigido).** Com a máquina das provas
  saturada (load 12–33 em 4 CPUs, outras sessões), o primeiro quadro depois do toque num rank chegou 400–1100 ms
  depois: montar a lista de 10 cartas com arte segura a página (custo que já existe na base). Quando a página volta a
  pintar, a cascata já correu quase toda, e a carta aparece pronta. É o que o brief pede (nada segura a jogada), mas
  ali a animação quase não se vê. Do mesmo jeito, quem tocar num rank antes de o motor chegar (`animar.js` e depois
  o bundle, em cadeia: ~1,9 s depois do toque na aba nesta máquina) vê a primeira cascata daquele rank já no estado
  final, e ela não se repete. Nos dois casos a tela fica certa; o que se perde é o enfeite. **Falta o teste no
  celular de verdade (Sasa)**, que é quem decide se vale baixar o bundle em paralelo com o `animar.js`.

## Vendoring

- Arquivo: `static/vendor/anime.umd.min.js` = `dist/bundles/anime.umd.min.js` do pacote npm `animejs` v5.1.0 (MIT,
  licença no cabeçalho do próprio arquivo), o mesmo provado na bancada de animação.
- 131.263 bytes · SHA-256 `9df840054841d06180fd6c745210647316baaef08b63b066497c38c4590defd2` · cabeçalho
  `@version v5.1.0` (conferido nesta sessão).

## Checkpoint

- [x] Documento da fase (este arquivo).
- [x] Vendoring comitado (`static/vendor/anime.umd.min.js`, hash conferido). Carga sob demanda: ver Divergências.
- [x] Ajudante `static/animar.js` (commit `b6127e84`).
- [x] Cascata das cartas de Aventuras (commit `56971e92`).
- [x] Dano flutuante na missão, solo e mesa (commit `bda55736`). Primeira tela 238,80 → 239,13 KB gzip (teto 240): o que entrou nela foi só a cola do `app.js` e 3 linhas de CSS no `ux.css`.
- [ ] Gates (retomada de 25/12 depois do SIGTERM; head `68c9dff5`, nada comitado foi refeito):
  - [x] `node --test tests/js/animar.test.mjs`: **8/8**.
  - [x] pytest núcleo (`test_animar_vendor.py`, `test_peso_do_front.py`, `test_paleta_fixa.py`): **8 passed**.
  - [x] pytest dos 121 arquivos de `tests/` que citam `app.js`, `aventuras.js`, `ux.css`, `index.html`, `animar` ou
    `vendor`: **1365 passed, 3 skipped**, 0 falha (27 min com `-n 4`).
  - [x] `ruff check app` e `ruff check .` (0.16.9): limpos.
  - [x] `python scripts/catraca.py`: exit 0 (complexidade 54 acima de 12, mypy no motor 0: sem piora).
  - [x] stylelint 16.26.1 da casa (`scripts/anti-ia/stylelint-tokens.config.cjs`) no único CSS tocado,
    `static/ux.css`: **0** (base 0). `trava_padrao.py --base a66cb020`: "Nenhum arquivo mudado piorou". Nenhum texto
    coberto pelo Vale mudou.
  - [x] Peso da primeira tela: **244.529 → 244.871 B** (238,80 → 239,13 KB gzip, +342 B; teto 240).
  - [x] Prints A/B nas 3 telas, estado final (`animejs-pr1-provas/ab/`, roteiro `ab-estado-final.mjs`, base
    `a66cb020` na porta 8772 × ramo na 8771, mesma semente, uma tela por processo). Aventuras no rank E: **0 / 0 / 1 px**
    de diferença (360 / 412 / 1366). Combate da Prova da Guilda: 0,05 % / 0,03 % / 0,13 %, só a linha do dado
    sorteado ("Acrobacia: 3 + 0 = 3 — falha" × "19 + 0 = 19 — sucesso") e a frase que sai dela. Lado a lado em `ab/diff/`.
  - [x] Prova do movimento nas 3 telas (`animejs-pr1-provas/depois/`, roteiro `provas-animejs.mjs`): **14/14 OK por
    tela, 0 falha** — a cascata anima depois do toque e termina sem estilo da animação; reentrar no mesmo rank não repete;
    o toque no meio leva tudo ao fim na hora; movimento reduzido fica no fim aos 60 ms e nem baixa o Anime.js; com o
    Anime.js barrado, as cartas aparecem na hora; o dano flutuante mostra exatamente o PV que o servidor tirou (−6, −3,
    −6), `aria-hidden`, fora do log, some sozinho, e o campo de ação segue livre. Vídeo da cascata em 360 em `depois/video/`.
  - [x] Checadores de tela — **verificação da mesa (25/12), inconclusiva nesta máquina, sem regressão
    atribuível ao PR.** As duas sessões da frente morreram por SIGTERM antes deste item; a mesa rodou
    `checar-aventuras.mjs` e `checar-combate-celular.mjs` 2× no ramo e 1× na base `a66cb020`, mesma
    receita (servidor falso local, banco próprio, Chromium headless). A máquina estava saturada o
    tempo todo (load 10–33 em VM de 1,5 CPU compartilhada, com várias sessões irmãs rodando).
    Combate: nas 3 corridas (2 do ramo, 1 da base) o checador morreu no mesmo ponto — `page.goto`
    com timeout de 8 s logo após a semente, **idêntico na base**: é a página não carregando a tempo
    nesta máquina, não o diff. Aventuras: ramo com 341–345 OK por corrida e falhas só na família
    "rede lenta" (a lista final não pintou na janela de amostragem), mudando de tela entre corridas
    (1 na rodada 1; 4 na rodada 2); a base, na mesma receita, teve 343 OK e 2 falhas dela — inclusive
    "rank E com 0 aventuras", que o ramo nunca falhou. Nenhuma falha, em nenhuma corrida, toca a
    cascata, o dano flutuante, opacidade ou layout do diff. A corrida que decide é a do CI (runner
    próprio), na publicação. Logs: `tmp-animejs/checar-*-mesa*.log` e `checar-*-base.log`; capturas
    em `animejs-pr1-provas/checadores-mesa/` e `checadores-base/`.
