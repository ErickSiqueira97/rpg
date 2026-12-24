# Fase — Foto do herói dentro da carta da vitrine (cartão 143)

Origem: QA do Erick, 24/12/2026 13:53–13:54 (folha do jogador aberta pelos Rankings). Brief:
`brief-vitrine-foto-heroi.md` (mesa). Branch `caju/vitrine-foto-heroi`, base `b22bf7da`.

## Plano

1. `rankings.js::corpoPerfil` passa o herói (nome, nível, foto, raça, corpo) para a prévia da moldura.
2. `cosmeticos.js::previa(encaixe, visual, heroi)` — terceiro argumento opcional; sem ele (Loja, Coleção) nada muda.
3. `retrato.js` ganha `cartaDoHeroi(retrato, ctx)`: foto → gravura da raça → **capuz** (silhueta neutra em SVG de código).
   O `estudo()` não entra nesse caminho; os outros usos dele ficam como estão.
4. API: `heroiPrincipal` passa a levar `nivel` (o `valor` da linha do ranking de nível, já gravada) — o numeral da carta.
5. Provas: prints 360×640 e 412×892 (com foto: própria e de outro; sem foto), checadores dos Rankings, testes focados.

## Checkpoint

- [x] 0. Brief lido, diagnóstico conferido no código.
- [ ] 1. Código (retrato.js, cosmeticos.js, rankings.js, app/rankings.py).
- [ ] 2. Teste JS da carta do herói.
- [ ] 3. Prints e checadores.
- [ ] 4. RESUMO.md.
