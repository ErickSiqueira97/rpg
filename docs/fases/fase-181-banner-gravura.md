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

- [x] Doc da fase e PR em draft
- [ ] Compositor em gravura
- [ ] Detalhes legível
- [ ] Gates: ruff, catraca, testes de banner/histórias, test_csp_estilo
- [ ] Prints 360×640, 412×892, 1366×768 (antes/depois)
