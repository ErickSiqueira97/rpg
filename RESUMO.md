# RESUMO — a rolagem de vida por nível passa a ser a mesa de dados do jogo

Branch local `caju/vida-nivel-animacao-mesa` (worktree `rpg-vida-mesa`), saída de `40a13f00` (main).
**Sem push e sem PR**: quem publica é a mesa. Checkpoint da fase: `docs/fases/fase-vida-nivel-animacao-mesa.md`.

## Estado

**Concluído.** Três commits pequenos:
`f687ddcf` (jogo + teste JS), `954cefa1` (checador de tela) e o último (doc da fase, mapa e este RESUMO).

## O defeito (QA do Erick, 23/12 16:05, sobre o #470)

No modal "Você subiu para o nível N", o "Rolar o dN" só girava o **ícone SVG** (o losango com "d8") por CSS
(`@keyframes vida-dado-rolar`). Enquanto girava, ele trocava o número por `Math.random()` **no cliente**, a cada
70 ms. O valor final já vinha do servidor, mas a cena era outra animação, separada da do jogo.

## Onde a animação mora

- **Miolo:** `static/mesa/mesa.js::abrirMesa(container, opcoes)`. Abre a mesa 3D (`render3d.js` + `fisica.js`,
  baixados só na primeira mesa) ou o recuo 2D (sem WebGL, "Sem 3D" e movimento reduzido). Aceita o `ritmo`
  ("normal" | "rapido", que muda só a velocidade) e o visual do perfil. `lancar([{ tipo, valor }])` encena o
  valor recebido e confere que a face de cima é a do servidor.
- **Cena do turno:** `static/mesa/mesa-jogo.js::jogarPedido`, montada em cima dela: barra Pular/Ritmo/Som,
  faixa do passo, lista, som `tocar("rolarUm")` e teto `comTeto` de 6 s. Passam por ela a missão (`app.js`), a
  mesa em grupo (`grupo.js`), o duelo (`duelo-tela.js`) e a prévia da coleção (`colecao.js`).

## Como foi reusada (uma animação de dado só)

- **`mesa-jogo.js` ganhou `abrirLanceAvulso(area, opcoes)`.** É a mesma `abrirMesa`, com o mesmo som, o mesmo
  teto e o mesmo `ritmoValido`, para um dado só e sem a barra, a faixa e a lista do turno (o modal já tem
  título, texto e botão). Não existe uma segunda cena de dado.
- **`vida-nivel.js`:**
  - Antes de rolar, mostra a imagem do dado (o SVG de sempre, parado).
  - No toque em rolar, faz o POST da rolagem e, **em paralelo**, baixa `/static/mesa/mesa-jogo.js?v=21` (a
    mesma URL de app/grupo/duelo, então o navegador tem um módulo só) e abre a mesa no mesmo palco.
  - Quando o servidor responde, a mesa encena a face recebida e o botão vira **"Pular"**. O teto de 6 s fica
    garantido de qualquer jeito: nunca trava.
  - Quando o dado assenta, o número aparece no canto da mesa, em texto solto sem caixa (regra 10), e a conta
    aparece embaixo, como antes. O dado fica parado na mesa até o próximo nível ou o fim; fechar libera a GPU.
  - O `Math.random` e o giro CSS saíram.
- **Ritmo e visual do perfil:** `app.js` passa `visual: visualDaMesa` ao `rpgVidaNivel.abrir`. Os dois caminhos,
  o solo e a mesa em grupo (`window.rpgMomentoDaVida` → `momentoDaVida`), passam por esse mesmo ponto.
- **Primeira tela:** nada novo nela. `vida-nivel.js` continua tardio (só com pendência), e a mesa só baixa no
  toque em rolar. O `?v=` vira o hash do conteúdo ao servir (`app/estaticos.py`), então o cache se renova sozinho.
- **Sem a mesa** (o módulo não baixou): o número do servidor aparece direto na imagem do dado, sem animação.
- O resto do modal não mudou: título, texto, conta, PV, "Rolar a vida do nível N", "Continuar", Esc e a pendência.

## Provas

| O quê | Resultado |
|---|---|
| `node --test tests/js/*.test.mjs` | **343/343** (inclui o novo `vida-nivel-mesa.test.mjs`, 6 testes) |
| pytest, vizinhança (98 arquivos: vida por nível, mesa, app.js, estáticos, primeira tela) | **1227 passed, 3 skipped** |
| `ruff check .` | All checks passed |
| `scripts/catraca.py` | rc 0 (54 funções acima de 12, mypy do motor 0 erros, igual à base) |
| `checar-vida-nivel.mjs` (servidor falso, porta 8793) | **tudo certo**: missão 360/412, saguão 412/1366, mesa em grupo 1366, fechar 360 |
| `checar-ci.mjs` (telas + axe) | **239 OK, 0 FALHA** |
| `checar-duelo-ao-vivo.mjs` (usa a mesa do turno) | **18 OK, 0 FALHA** |

O que o teste JS confere: a mesa recebe o ritmo e o visual do perfil e lança `{ tipo: "d10", valor: 7 }`, o
número do servidor. O número só aparece quando o dado assenta. O "Pular" assenta na hora. Fechar libera a mesa.
Sem o módulo, o número aparece direto. Não há `Math.random` no momento, e a URL do módulo é a mesma da missão.

Do checador de tela, em cada rolagem:
- **durante:** a mesa (3D, qualidade média no Chrome headless) toca no palco (372×256 no celular, 374×256 no
  desktop), sem o ícone e sem o número;
- **depois:** o número assenta.

Ritmo do perfil, medido do lance até o número:

| Ritmo | 1ª rolagem | 2ª rolagem |
|---|---|---|
| Normal | 1177 ms | 1141 ms |
| Rápido | 921 ms | 703 ms |

`window.rpgMomentoDaVida` (a entrada da mesa em grupo) abre o mesmo momento e passa pela mesma mesa.

### Prints (em `tmp-testes/vida-nivel-mesa/`, fora do git; cópia em `/tmp/telas-vida/`)

- 360×640, missão: `vida-missao-antes-360x640.png` (imagem do dado), `vida-missao-durante-360x640.png` (o d10 3D
  rolando na mesa, botão "Pular"), `vida-missao-depois-360x640.png` (assentou: "7" no canto, "Tirou 7 no d10 ·
  Vigor +2 = +9 PV", "PV máximo 12 → 21 · PV agora 3 → 12", HUD já em 12/21).
- 1366×768, saguão (Rápido): `vida-saguao-antes-1366x768.png`, `vida-saguao-durante-1366x768.png`,
  `vida-saguao-nivel2-1366x768.png` (assentou no 2, oferece o nível 3), `vida-saguao-fim-1366x768.png`.
- Também: 412×892 (missão e saguão), `vida-grupo-durante-1366x768.png` e `vida-fechar-durante-360x640.png`.

## Notas para a mesa

- O `checar-vida-nivel.mjs` não está no CI (já não estava). A receita fica no cabeçalho dele.
- O `?v=21` do `mesa-jogo.js` foi mantido de propósito: `tests/test_um_natural_psiquico.py` fixa esse texto, e o
  hash real é posto ao servir.
- Mapa do que falta: a linha da subida de nível ganhou a nota desta correção (trocar a branch pelo número do PR).
