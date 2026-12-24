# F4e — brilho, pulsação e mola (frente anti-"cara de IA")

Branch `caju/f4-brilho-mola`, criada da main `88792a4d` (#492). Conta 3, 24/12/2026.

**Decisão do Erick (ligação de 23/12/2026, plano `refatoracao-sem-cara-de-ia-23-12/plano.md`, seção
"Decisão F4e"):** APROVADO o recomendado. O halo dourado de seleção sai e vira filete carmim. O ponto
"ao vivo" fica aceso, sem pulsar. Mola e elástico ficam só na cerimônia.

**Fora do escopo (F4f, decisão do Erick):** o papel pautado e a faixa da cor do rank FICAM.

## Base medida (Impeccable estático, `detect --json static/`, na main 88792a4d)

36 achados (o plano cita 38; os 2 de `arvore.css:157,186` saíram com o #433). Os da F4e são estes:

| Padrão | Onde | Origem real |
|---|---|---|
| dark-glow #a8822a | index, changelog, privacidade, excluir-conta, admin, art/ancora | uma regra só: `#lobby .card-personagem.selecionado` em `gravura.css` (todas as páginas carregam a gravura) |
| dark-glow #3c230a | art/inventario-ancora.html | `<style>` da própria página |
| dark-glow #e9c97b (text) | mesa-prototipo.html | `mesa/mesa.css:52`, `.mesa-2d-dado.destaque` (dado 2D) |
| pulsing-dot | index, changelog, privacidade, excluir-conta | `ux.css`, `.ao-vivo::before` |
| bounce-easing | gravura 2459/2500, mesa 225/340, pos-partida 53/57, recompensa 32/34 | ver item 4 |
| side-tab | `mesa/mesa.css:171` | `.mesa-faixa`, barra de 4 px à esquerda numa caixa de raio 8 px |
| dark-glow #0a1e28 (renderizado, tela 22) | `.loja-miniatura-mesa` | vinheta interna colorida do tabuleiro "convés" (`mesa/mesa.css`) |

## Passos (checkpoint vivo)

- [ ] 1. Seleção do herói: filete carmim (`--carmim`), sem halo.
- [ ] 2. Miniatura da Loja: sai a vinheta borrada, a moldura de filetes fica.
- [ ] 3. Ponto "ao vivo" aceso e parado, nos dois temas.
- [ ] 4. Mola só na cerimônia, caso a caso.
- [ ] 5. side-tab da faixa da mesa.
- [ ] 6. Páginas internas (art/ancora, art/inventario-ancora, mesa-prototipo): vivas ou mortas?
- [ ] 7. Provas: prints antes/depois, axe, stylelint, testes da vizinhança, ruff + catraca.
- [ ] 8. RESUMO.md.
