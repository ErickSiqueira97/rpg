# Subida de nível: a rolagem de vida com a animação da mesa

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/vida-nivel-animacao-mesa`, base `main`
`40a13f00`. Conta 3. **Sem push e sem PR**: a mesa publica.

## Origem

QA do Erick (23/12 16:05) sobre o #470: no modal "Você subiu para o nível N", "Rolar o dN" só girava o ícone SVG
(o losango com "d8") e sorteava números no cliente enquanto girava. O desenhado é: aparece a imagem do dado → o
jogador aperta rolar → **a animação da mesa** toca (o mesmo dado da missão) → o resultado assenta e o número aparece.

## Onde a animação mora (conferido no código, `40a13f00`)

- `static/mesa/mesa.js::abrirMesa(container, opcoes)` é o miolo: abre a mesa 3D (`render3d.js` + `fisica.js`, só
  baixados na primeira mesa) ou o recuo 2D (sem WebGL, "Sem 3D", movimento reduzido), com `ritmo` ("normal" |
  "rapido", só a velocidade muda) e o visual do perfil. `lancar([{ tipo, valor }])` encena o valor recebido.
- `static/mesa/mesa-jogo.js::jogarPedido` é a cena do turno em cima dele (barra Pular/Ritmo/Som, faixa do passo,
  lista, som `tocar("rolarUm")`, teto `comTeto` de 6 s). Missão (`app.js`), mesa em grupo (`grupo.js`), duelos e a
  prévia da coleção (`colecao.js`) passam por ele.

## Desenho

- Novo export em `mesa-jogo.js`: `abrirLanceAvulso(area, opcoes)` — a mesma `abrirMesa`, o mesmo som e o mesmo
  teto da cena do turno, para **um dado só**, sem a barra, a faixa e a lista do turno. Uma animação de dado só no
  jogo: não há segunda cena.
- `vida-nivel.js` importa `/static/mesa/mesa-jogo.js?v=21` sob demanda (a mesma URL de app/grupo/duelo: um módulo
  só), em paralelo com o POST da rolagem; quando o servidor responde, a mesa encena a face recebida. Nada de
  `Math.random` no cliente (o giro antigo saiu).
- Ritmo e visual do perfil: `app.js` passa `visual: visualDaMesa` ao abrir o momento (solo e
  `window.rpgMomentoDaVida` da mesa em grupo usam o mesmo `momentoDaVida`).
- Antes de rolar: a imagem do dado (o SVG de sempre). Rolando: a mesa no mesmo palco (altura fixa: nada pula) e o
  botão vira "Pular". Depois: o dado parado na mesa e o número grande no canto, texto solto sem caixa (regra 10).
  Sem a mesa (módulo não carregou): o número aparece direto na imagem do dado, sem animação nenhuma.
- Primeira tela: nada muda no `app.js` inicial além da opção; a mesa só baixa quando o jogador aperta rolar.

## Passos

- [x] 1. Mapear onde a animação mora (acima).
- [x] 2. `abrirLanceAvulso` em `mesa-jogo.js` + teste JS (`tests/js/vida-nivel-mesa.test.mjs`, 6 testes; suíte JS 343/343).
- [x] 3. `vida-nivel.js`/`.css` usando a mesa (botão vira "Pular" durante o lance); `app.js` passa o visual/ritmo.
- [x] 4. Checador `checar-vida-nivel.mjs` confere a mesa durante a rolagem, o Rápido e a mesa em grupo (`954cefa1`).
- [x] 5. Provas: JS 343/343, pytest vizinhos 1227 ok, ruff, catraca, checar-vida-nivel / checar-ci (239 OK) / duelo ao vivo (18 OK); prints em `tmp-testes/vida-nivel-mesa/`.
- [x] 6. RESUMO.md. **Frente concluída**; falta só a mesa publicar.
