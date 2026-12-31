# Fase — Cartão 21 · Botões demais: fundir os nomes duplicados

Branch `caju/cartao21-botoes-nomes` · Conta 2 · base `1b2580a9`.
Ordem do Erick (brief da fila, 31/12): "fundir os nomes duplicados de ações/botões. Manter: botão da Loja no
cabeçalho, painel Ranqueada nos Duelos, 'Voltar ao início'. A frente é só a fusão dos duplicados."
Antes: #473 (botões duplicados comprovados fora) e #546 (destinos Mochila e Árvore).

## Inventário (rótulos de botão em `static/*.js` e `static/index.html`)

A mesma ação, "sair da tela e ir para o lobby", tinha quatro nomes. O botão de verdade se chama **Início**
(`#inicio`, `#grupo-voltar`, `#duelo-voltar`):

| onde | antes | depois |
|---|---|---|
| fim do duelo (`#duelo-fim-voltar`) e fim da mesa (`#grupo-fim`) | Voltar ao início | (fica) |
| fim da missão solo (`missao-tela.js`, `#fim-voltar`) | Voltar à cidade | Voltar ao início |
| cerimônia da Prova (`recompensa.js`, link de texto) | Voltar ao lobby | Voltar ao início |
| HUD da missão/mesa/Torre: seta ← (`aria-label`) e item do menu ⋯ | Voltar à Guilda | Voltar ao início |
| ajuda do HUD (duas frases) | Voltar à Guilda não abandona | Voltar ao início não abandona |

Pares olhados que **não** são a mesma ação e ficam como estão: "Continuar jogando" (o cancelar das
confirmações), "Voltar à aventura" (fecha o aviso dos turnos e continua na missão), "Voltar à missão" (do lobby
para a missão em curso), "Enviar jogada" do duelo × "Agir" da missão (mecânicas diferentes), "Sair da mesa" ×
"Encerrar para todos" (convidado × anfitrião).

## Checkpoint

- [x] documento da fase
- [x] rótulos trocados (missao-tela.js, recompensa.js, hud-missao.js, app.js; comentário do torre.js) — 591726be
- [x] testes/checadores que fixavam o nome antigo seguem o nome novo (`recompensa-animacao.test.mjs`,
      `checar-hud-missao.mjs`)
- [x] gates (31/12, pós-reboot): ruff ok · catraca ok · JS 656/656 · pytest da área 39 arquivos + CSP/peso/cota/redundâncias = 542 passed
- [ ] relatório em comentarios/

## Notas
