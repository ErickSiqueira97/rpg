# Cartão 181 — banner das histórias em gravura

**Cadeira:** Conta 2 · **Branch:** `conta2/181-banner-historias` · **Base:** `ssh/main` `2440f9b1`
**Origem:** Varredura Visual (25/12), achado do dono 1.2 — print `image-ad02fbb3.png` ("Os Sinos da Noite Longa").
**Gate de arte:** Erick (PR em draft até ele aprovar a cara nova).

## Defeito

História sem pintura (ou com pintura guardada até a revelação, como a mesa do Krampus) cai no compositor de
`static/banner.js`, que desenha glifos chapados em cor viva (sino creme, chama laranja) soltos no céu, sem chão,
sem sombra e sem hachura: arte plana genérica, fora da gravura da casa (`docs/arte/ART-BIBLE.md` §4: pena,
hachura a 45°, luz do alto à esquerda, sépia). É o padrão de **todos** os banners sem pintura, não um evento.

Botão "Detalhes" do cartão: sem defeito geométrico (medido na varredura); o problema é legibilidade —
contorno com texto carmim fino ao lado do "Rever" cheio.

## Plano (causa, não remendo)

1. `static/banner.js` — o compositor passa a gravar à pena, para todos os banners de uma vez:
   - motivos em papel + tinta, sem cor chapada viva; o tom escuro vira hachura a 45° (régua da Art Bible),
     sombra do lado direito de cada forma (luz do alto à esquerda);
   - motivos assentados no chão (base no horizonte) com sombra projetada hachurada; o principal ao centro e
     maior, os outros menores ao lado;
   - cenário com hachura de sombra (fachadas, morros) no lugar do preenchimento liso.
2. `static/ux.css` — "Detalhes" com peso de texto legível (mesmo componente, sem caixa nova).

## Checkpoint

- [x] Doc da fase e PR em draft (#690)
- [x] Compositor em gravura (`static/banner.js`): `motivo()` sem cor chapada (papel + contorno de tinta 3; acento =
  hachura 45°; madeira = contra-hachura; luz limpa; sombra à direita por máscara na caixa de cada forma); composição
  com o primeiro motivo ao centro e maior, todos de pé em `chao = hz + 34` com sombra projetada hachurada; fachadas,
  morros e chão de `cena()` hachurados (fachadas a 45% para o motivo destacar). A lua segue no céu. Névoa intocada.
- [x] Detalhes legível (`static/ux.css`, `.carta-detalhes` com peso 700)
- [x] Gates: ruff ok, catraca ok, node `banner-pintura` + `carrossel-carta` 11/11, pytest `test_banners`,
  `test_design_d1`, `test_fase41_aventuras`, `test_ux5_visual`, `test_csp_estilo` 39/39, trava do Padrão (stylelint
  `ux.css` 0 → 0)
- [x] Prints 360×640, 412×892, 1366×768 antes/depois + bancada com os 9 tipos de banner
  (`orquestracao-claude/conta2-varredura-prints/181/`)

## Notas para a mesa

- Conta nova não vê a gravura do Krampus (cartão de rank A bloqueado manda banner de névoa): os prints do app trocam a
  capa do 1º cartão pelo banner do Krampus desenhado pelo `rpgBanner` da própria página, no CSS real da capa.
- O "Detalhes" só aparece em cartão jogável; o print desta frente não o captura (mudança de uma linha de CSS).
- Gate de arte: Erick aprova a cara nova; a direção (gravura de código) não substitui a pintura, que segue cobrindo as
  histórias da lista `IMAGENS`.
