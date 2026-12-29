# Fase: cartão 295 — mesa de dados sem vazio + voz sem travar os botões

Branch `caju/mesa-dados-voz-295`, base `main` em `d3ff9418` (#630). Brief:
`~/workspace/orquestracao-claude/brief-conta2-295-dados-voz.md` (ordem do Erick via Caju).

## Defeitos (Erick jogando, 27/12, Horto Borrado)

1. A rolagem abre o palco escuro de tela cheia com o dado pequeno no meio de um vazio enorme. Régua: tela inteira,
   limpa, sem botões, com o DADO ATUAL DO JOGO AMPLIADO.
2. A leitura em voz alta trava todos os botões até o "Parar". A voz não pode bloquear a interação.

## Passos

- [x] 1. PR em draft com este documento.
- [x] 2. Reproduzir e achar a causa dos dois.
- [x] 3. Corrigir.
- [x] 4. Provar em 360×640, 412×892 e 1366×768.
- [x] 5. Gates: testes focados + vizinhança, `ruff check`, `python scripts/catraca.py`, peso da 1ª tela ≤ 245.760 B.
- [x] 6. CI: o 1º ciclo (6018ba5e) ficou vermelho só em "painel Aventuras (4.1)". Era instabilidade do runner: o mesmo passo
  falhou na main pura 2c9c0c40 e passou no mesmo código depois. Fiz o merge da main d8d150bd → 7049f1d1: CI 16/16 (run 52182453983).

## Diário

PR: não deu para abrir daqui (`gh` sem login e a ferramenta do GitHub negada). Branch empurrada em `ssh`; título e corpo
prontos no fim deste documento.

### Defeito 1 — dado pequeno no vazio (causa achada, corrigido)

Prova jogada (`/home/hatch/tmp-295/sonda.mjs`, app real em modo falso, 3D por swiftshader, teste de Furtividade):
antes, no celular em pé o palco tem 396×698 (412×892) e 344×446 (360×640), mas a câmera enquadra a bandeja DEITADA
(largura 2·(4,65+1,2) para 1 dado) pela largura: o d20 sai com ~70 px no meio de um vazio. No desktop (1366×768) já
estava bom (bandeja deitada numa tela deitada).

Correção (`static/mesa/fisica.js`, `render3d.js`, `mesa.js`): com a tela da mesa em pé (aspecto < 1), a bandeja da
física fica estreita (meia largura 2 para 1 dado) e comprida na proporção da tela, e o lance corre de cima para baixo.
A câmera enquadra a bandeja da própria simulação (`sim.limites`) e a guarda enquanto os dados estão parados nela (a
volta ao cartão não perde o dado de vista). Tela deitada: a bandeja e o lance de sempre (nada muda no desktop, no
cartão da narração, na prévia da Loja). Recuo 2D: um dado só ganha o tamanho do anel do crítico
(`clamp(8.5rem, 40vmin, 15rem)`).
Depois: d20 com ~130 px (360) e ~140 px (412), cruza o palco inteiro e assenta no meio com o anel do crítico em volta.
Teste novo em `tests/js/mesa.test.mjs` (1 a 10 dados, 2 aspectos, 40 sementes: valor certo, dentro da mesa, parados).
Divergência a nomear: com a bandeja dependendo da tela, o mesmo lance (semente) sai com trajetória diferente em telas
diferentes (o valor é sempre o do servidor).

### Defeito 2 — voz trava os botões (investigação)

- Nenhum código desabilita botão por causa da voz: o `voz.js` só mostra/esconde a faixa "Narrador lendo". O que trava
  "Agir", chips e "Abrir a cena" é o `envioDeAcao.ocupado()` (acao.js), que dura o turno INTEIRO: o stream e os pedidos
  do fim do turno (`/api/personagens`, `/api/sagas`, `/api/campanhas`).
- Faixa à vista não cobre nada: 14/14 botões livres no celular; no desktop os mesmos 4 presos com e sem voz.
- Voz do servidor com atraso de 2,5 s (stub) e com o Kokoro DE VERDADE: o "Agir" solta junto com a voz desligada.
- Servidor não engasga com o Kokoro: GET comum 2–13 ms com 3 sínteses ao lado, com 4 CPUs e preso a 1 CPU
  (`taskset -c 0`). A síntese é lenta: 25–45 s para 3 frases em paralelo.
- **Causa (reproduzida):** os pedidos de voz nunca eram cancelados — o "Parar", o turno novo e a troca rascunho→final
  só pulavam o áudio. Cada síntese leva segundos e o navegador abre no máximo 6 conexões HTTP/1.1 por site: frases
  velhas + pré-busca ocupavam todas e o POST do turno novo (e os pedidos do fim do turno) esperavam na fila, com o
  "Agir", os chips e o "Abrir a cena" travados (`envioDeAcao.ocupado`). Os stubs do Playwright não mostram isso
  (pedido interceptado não pega conexão): a prova é com o Kokoro DE VERDADE (`/home/hatch/tmp-295/fila.mjs`, REAL=1,
  servidor preso a 1 CPU): voz desligada 0,4 s; **voz lendo uma cena que mudou do rascunho para o final: 38,0 s** com
  12 pedidos de voz no ar.
- **Correção (`static/voz.js`):** cada pedido ao `/api/voz/falar` leva um `AbortController`. A pré-busca mantém no ar
  só a janela (a frase da vez e as 3 seguintes, como era) e aborta o resto; `cancel()` (Parar, Pausar, turno novo,
  troca de texto) aborta tudo. Pedido abortado sai do cache (pedido de novo se voltar a valer). No servidor a síntese
  já em curso termina e fica no cache (a tarefa é `shield`), então nada se perde.
- Depois: **0,8 s** (voz desligada 0,4 s). Teste novo em `tests/js/voz.test.mjs` (falha no `voz.js` antigo, passa no
  novo): texto trocado aborta o velho e deixa só a janela (4 no ar); "Parar" deixa 0 no ar; frase abortada pode ser
  pedida de novo.
- Faixa "Narrador lendo": nenhum botão coberto (14/14 no celular; no desktop os 4 presos são os mesmos com e sem voz,
  fora do escopo).

### Provas e gates (27/12)

- Prints antes/depois: `/home/hatch/tmp-295/antes/`, `depois4/`, `final-baixa/` (3D), `final-2d*/` (recuo 2D).
  3D: d20 de ~70 px para ~130 px (360) e ~140 px (412); desktop igual. 2D (um dado): 116 px para 144/165/240 px.
- `node --test tests/js/*.test.mjs`: 493/493. `ruff check .`: ok. `python scripts/catraca.py`: ok ("3 itens
  melhoraram", não gravado: não são deste PR). Stylelint da casa no CSS tocado: 0 avisos (base 0).
- pytest focado + vizinhança (mesa, voz, peso, estáticos, CSP, HUD, ux1): 119 + 7 + 14 passaram.
- Peso da 1ª tela (gzip, minificado): **239.922 B** (base `d3ff9418`: 239.919 B; teto 245.760 B).
- Plano de Animação: nada de animação nova (a trajetória é da física; o toque pula como antes; movimento reduzido
  continua sem palco e sem 3D).
- Cache: `fisica.js`/`render3d.js` vão sem `?v=`, mas com `no-cache` + ETag: o celular não mistura arquivo velho e novo.

## PR (título e corpo prontos)

**Título:** Cartão 295: rolagem com o dado ampliado (sem vazio) e voz sem travar os botões

**Corpo:**

Checkpoint: `docs/fases/fase-cartao295-dados-voz.md`.

1. **Dado pequeno no vazio** — no celular em pé, a câmera enquadrava a bandeja deitada pela largura (d20 de ~70 px num
   palco de 396×698). Com a tela da mesa em pé, a bandeja da física fica estreita e comprida na proporção da tela e o
   lance corre de cima para baixo: d20 com ~130–140 px, cruzando o palco inteiro. Desktop e cartão: iguais. Recuo 2D:
   um dado só ganha o tamanho do anel do crítico.
2. **Voz travando os botões** — os pedidos de voz nunca eram cancelados e ocupavam as 6 conexões do navegador; o turno
   novo esperava na fila (38 s medidos com o Kokoro de verdade). Agora a pré-busca mantém só a janela no ar e o "Parar"
   / turno novo abortam o resto (0,8 s).

Divergências do plano:
- Com a bandeja dependendo da tela, o mesmo lance (semente) tem trajetória diferente em telas diferentes (o valor
  continua o do servidor).
- A causa da voz não era bloqueio de UI e sim fila de rede: a correção é no `voz.js`, não nos botões.

Gates: JS 493/493, ruff, catraca, pytest focado (140), peso 239.922 B (teto 245.760).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
