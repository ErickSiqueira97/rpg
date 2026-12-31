# Fase — Cartão 384 · Auditoria 108 · F6 Sala de espera

Branch `caju/cartao384-sala-espera` · Conta 2 · base `0e1d3dd2` (ssh/main de 31/12).
Fonte: `auditoria-108-rodada-nova-30-12.md`, seções 3.8 e 6 (frente F6: R50, R51, R52, R53, R55).

## Escopo

| # | achado | o que muda | arquivos |
|---|---|---|---|
| R51 | vagas livres viram a palavra "Livre" solta, sem moldura, numa grade torta | vaga livre com a MESMA moldura do assento ocupado e o "+" no lugar do retrato; a grade mostra os ocupados + as vagas até o mínimo + 1, e o resto vira uma célula "+N vagas" | `static/grupo.js`, `static/ux.css` (bloco da sala), `static/celular.css` (as 3 linhas que tiravam a moldura) |
| R52 | o anfitrião vê "Recusar" na própria sala | o anfitrião vê só "Entrar com este herói"; "Recusar" fica para o convidado. Fechar a sala continua no botão de sempre | `static/grupo.js` |
| R53 | "Partida ranqueada" e "Sala pública" em caixas próprias, chave em pílula estilo iOS | linhas planas (sem caixa nem fundo, filete só entre elas) e chave com o raio do token (`--raio`), não 999px | `static/ux.css` (bloco da chave) |

## Fora (com o motivo)

- **R50** (6 jeitos de chamar gente): resolvido pelo cartão 350 (#778, "um Copiar link só"), já na main.
- **R55** (Bloquear sozinho no pedido de amizade): é a lista de Amigos, arquivos da frente 382 (menu/busca da
  Guilda/Amigos) que roda nesta conta. O brief manda não cruzar: fica para a 382 ou um cartão próprio.
- **R52, parte "o anfitrião senta com o herói ativo ao criar a sala"**: contraria a decisão 1 do Erick no cartão
  147 (24/12: quem abre a sala nasce convidado dela e entra pelo mesmo aceitar). Não mudo o servidor sem ele;
  a parte da tela (sem "Recusar") entra. Divergência nomeada no PR.

## Checkpoint

- [x] documento da fase
- [x] R51 assentos (JS + CSS)
- [x] R52 sem "Recusar" para o anfitrião
- [x] R53 linhas planas e chave com o raio do token
- [x] testes/checadores que fixavam a grade de 8 e o "Recusar" do anfitrião seguem o desenho novo — `checar-saguao-link.mjs` 123 OK / 0 FALHA nos 3 tamanhos (360, 412, 1366)
- [x] gates (31/12): ruff ok · catraca ok · JS 656/656 · anti-IA (stylelint+Vale) sem piora · pytest da área 91 arquivos + CSP/peso/cota: 1549 passed, 1 failed → `test_convite_propria_sala` fixava o "Recusar" do anfitrião (= fechar a sala); passou a fixar o requisito novo (anfitrião sem Recusar, convidado com Recusar que sai da sala): 9/9
- [x] mapa-do-que-falta marcado · relatório em comentarios/ (`384-conta2-20261231-*.md`)
