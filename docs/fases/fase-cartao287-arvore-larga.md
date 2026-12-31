# Cartão 287 — a Árvore preenche a tela larga

Frente Sasa (paralela). Branch `caju/cartao287-arvore-larga`, worktree `rpg-287-arvore`.

## Pedido (Erick, 26/12 ~16:18, print no desktop)

> "Ainda tem muito espaçamento preto em volta, teria que preencher tudo"

1. O palco da Árvore ocupa 100% da largura e da altura úteis, em qualquer régua; sem faixa preta nas laterais no desktop.
2. O grafo se espalha pelo espaço disponível em tela larga (usa a largura real). No celular (360×640 e 412×892) nada piora.
3. Regras da Árvore mantidas: medalhão da técnica = arte inteira com a borda (cartão 268/#628), simetria, regra 10.

## Diagnóstico

- O palco (`.arv-palco`, em `[data-arvore-cheia]`) já cobre a janela inteira: o preto vem do **mundo**, não da caixa.
- O servidor (`app/arvore_tela.py`) distribui a teia num **círculo** de raio `mundo.raio`. Numa tela 16:9 o círculo
  só ocupa a altura; as laterais ficam com o fundo escuro, e o `zoomMin` (que é `min(w, h) / 2R`) nunca deixa a teia
  passar da altura.

## Plano

- Só cliente (`static/arvore.js`), sem mexer no contrato da API: um fator de largura `esticar = clamp(w/h, 1, MAX)`
  do palco multiplica o `x` de mundo dos nós, dos anéis (círculo → elipse), dos portões e dos rótulos de camada.
  O centro (foto do herói), os dons e os selos das Vias ficam como estão (o "primeiro anel" da vista inicial).
- Esticar só afasta os nós na horizontal: o espaço mínimo entre nós (108) nunca diminui.
- Em pé (w ≤ h) o fator é 1: o celular em pé fica idêntico.
- `zoomMin` passa a usar a caixa da elipse (`2R·esticar × 2R`): afastado ao máximo, a teia enche a tela.
- Mudou a proporção (girar o celular, redimensionar a janela) → a teia redesenha com o fator novo, sem perder a
  seleção, o caminho aceso nem o ponto central da câmera.

## Checkpoint

- [x] Diagnóstico e plano (este documento)
- [x] Capturas "antes" nas 3 réguas (+640×360 e 1920×1080): afastada ao máximo, a teia ocupava 48% da largura no 1366×768
- [x] Implementação (`static/arvore.js`: `esticarDoPalco`, `esticarNos`, anéis em elipse, `zoomMin` da elipse, `redesenharEsticado` no giro)
- [x] Pin `arvore.js?v=8` → `v=9` em `static/app.js` e `static/tela-jogo.js` (o `?v=` tem cache de um ano: sem subir, o jogador seguia com o JS antigo); `arvore.css` não mudou, fica `v=8`
- [x] Teste focado: `tests/js/arvore-larga.test.mjs` (5 testes; roda os métodos da `Teia` numa VM). Falha na base, passa aqui
- [x] Capturas "depois" + checador novo `scripts/ux/checar-arvore-larga.mjs` (TUDO OK, 5 réguas + giro)
- [x] ruff + catraca (exit 0) + `node --test tests/js/*.test.mjs` (483/483) + vizinhança pytest (270 passed, fora do tmpfs)
- [x] Op push+pr na fila de publicação (`push-pr-cartao287-arvore-larga`)

## Resultado (medido por `checar-arvore-larga.mjs`, afastada ao máximo; anéis em % do palco)

| Régua | Antes (largura × altura) | Depois | Nós no lugar do servidor |
|---|---|---|---|
| 360×640 (em pé) | 92% × 57% | 92% × 57% | sim, idênticos |
| 412×892 (em pé) | 92% × 45% | 92% × 45% | sim, idênticos |
| 640×360 (deitado) | 44% × 92% | 92% × 92% | x × 2,2 |
| 1366×768 | 48% × 92% | 92% × 92% | x × 1,91 |
| 1920×1080 | 49% × 92% | 92% × 92% | x × 1,87 |

Espaço mínimo entre nós: 108,3 → 108,4 (nunca diminui). Provas: `~/workspace/orquestracao-claude/provas-cartao287/`.

## Divergências e observações

- Em pé a teia continua um círculo (fator 1): a altura sobrando no celular em pé é por desenho (o pedido era não
  piorar o celular). Se o Erick quiser encher a altura em pé também, é o mesmo fator no `y` — fica para outro cartão.
- Anterior a este cartão (igual na base): girar o celular com o pergaminho aberto e sem ter mexido na câmera refaz a
  vista inicial, e o nó escolhido pode ficar perto da borda de cima (captura `giro-892x412-pergaminho.png` antes e
  depois). Não mexi.
- O checador novo não entrou no CI (como os outros `checar-arvore-*`: precisam do servidor com `FEATURE_ARVORE=1` e da
  semente da Árvore). O teste JS entra no CI pelo job "testes js".
