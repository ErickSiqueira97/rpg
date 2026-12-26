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
- [ ] Teste focado
- [ ] Capturas "depois" + checadores da Árvore
- [ ] ruff + catraca + testes da vizinhança
- [ ] Op push+pr na fila de publicação
