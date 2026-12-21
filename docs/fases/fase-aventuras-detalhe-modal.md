# Aventuras: o detalhe abre numa janela (modal), não mais no meio da lista

Origem: correção do Erick em produção (20/12, 18:56) sobre o #322. Tocar numa aventura abria o detalhe EXPANDIDO no meio
da lista, empurrando os cartões vizinhos. Agora o detalhe abre numa **janela separada por cima da lista**; a lista fica
atrás, intacta e na mesma rolagem. Só muda o contêiner: dados, rotas, recompensas, cadeado por rank, Abandonar e a abertura
sem flash não mudam.

Branch `caju/aventuras-detalhe-modal` (conta 3), a partir do conteúdo mergeado do #322.

## Diagnóstico: onde o detalhe inline vive hoje

Tudo em `static/aventuras.js`:

- `cartao(item, vista)` liga o toque na capa e o botão "Detalhes" a `alternar()`, que chama `abrirDetalhe(id | null)`
  (abre ou fecha). O botão leva `aria-controls="aventura-bloco"` e `aria-expanded`; o `<li>` do cartão aberto ganha
  `data-aberto` (moldura de ouro).
- `abrirDetalhe(id)` grava `aberto = id` e chama `desenhar()`, que **redesenha a lista inteira**: o `flatMap` de
  `desenhar()` põe, logo depois do cartão aberto, o `<li id="aventura-bloco" class="aventura-bloco">` montado por
  `detalhe(item, vista)` (objetivo, fatos, mapas, objetivos, `.prep-acao` com `#prep-iniciar`/`#prep-mesa`, linhas de
  partida, o que se sabe da saga). O CSS (`grid-auto-flow: row dense`, `grid-column: 1 / -1`) abre a linha inteira embaixo
  do cartão e empurra os vizinhos. Depois rola até o bloco (`scrollIntoView`).
- `aberto` entra na "foto" de `desenhar()` e na de `cartaoGuardado()`: abrir ou fechar refaz o desenho e o cartão.
- Quem abre: o toque no cartão; `abrirConteudo(id)` (exportado, chamado por `irParaAventuras(alvo)` no `app.js` e por
  `abrirGuilda()`); o mapa em tela cheia (`onAcao`) clica no `#prep-iniciar`. Quem fecha: tocar de novo, trocar de rank,
  de visão, de herói, ou buscar (`aberto = null`).

## Plano

1. **Janela própria**: um `<dialog id="aventura-janela" class="gravura perfil aventura-janela">` criado uma vez pelo
   `aventuras.js` e posto no fim de `#tela-aventuras` (dentro de `#lobby`, para o CSS `#lobby …` do detalhe, das linhas de
   mesa e do `#prep-iniciar` continuar valendo). Aberto com `showModal()`: camada de cima, fundo inerte, Esc nativo,
   papel `dialog` e `aria-modal="true"`; o `foco-modal.js` da casa já prende o Tab em qualquer `dialog:modal`.
2. **Cabeçalho** com a capa (a mesma pintura do cartão, sem selo de carta), o selo de rank, o nome (o `<h2>` que dá nome à
   janela) e o "×" da casa (`.fechar-x`). **Corpo** que rola sozinho: objetivo, fatos, requisitos/cadeado quando
   bloqueada, mapas com todos os objetivos, recompensa, linhas de partida (mesas e convites), o que se sabe da saga.
   **Rodapé** fixo com a ação principal (Iniciar / Jogar de novo / Continuar / Rever / Entrar na mesa…), "Abrir mesa" e o
   "Abandonar" quando em andamento.
3. **Abrir e fechar sem tocar na lista**: `aberto` sai das fotos de `desenhar()` e de `cartaoGuardado()`; abrir monta só o
   conteúdo da janela e chama `showModal()`; fechar (×, toque no fundo, Esc, botão voltar do celular) só fecha e devolve o
   foco ao "Detalhes" do cartão, com `preventScroll`. A rolagem da página é travada pela regra da casa
   (`html:has(dialog:modal) { overflow: hidden }`), que preserva a posição.
4. **Voltar do celular**: ao abrir, um `history.pushState` marcado; o `popstate` fecha a janela. Fechar por outro caminho
   consome a entrada (`history.back()`), para o voltar seguinte não ficar "morto".
5. **Ações que saem da tela** (Continuar, Iniciar, Entrar na mesa, Abrir mesa) fecham a janela antes de trocar de tela;
   e, por garantia, se `#tela-aventuras` sumir com a janela aberta, ela fecha (um modal aberto dentro de uma tela escondida
   deixaria o resto do app inerte).
6. **Dados que mudam com a janela aberta** (o `rpg:mesas` do grupo, o fim de um Abandonar): a lista atrás redesenha como
   sempre; a janela só remonta o corpo se o item dela mudou, e fecha se ele saiu da visão (ex.: Abandonar em Em andamento).
7. **Sai por completo**: o `<li class="aventura-bloco">`, o `data-aberto`, o `aria-expanded`, o `grid-auto-flow: dense` e o
   `scrollIntoView` até o bloco.
8. **Testes**: `checar-aventuras.mjs` cobra a janela (abre sobre a lista; nada entre os cartões; cartão não muda de altura;
   lista e rolagem intactas ao fechar por ×, fundo e Esc; foco volta ao cartão; foco preso; ações e Abandonar dentro;
   detalhe completo com mapa e objetivos; tamanho no celular e no desktop; nenhuma caixa dentro de caixa na janela),
   mantendo as outras garantias. Testes Python/JS que cobram o inline passam a cobrar a mesma garantia na janela.

### Rodapé fixo ou fim do conteúdo?

Rodapé fixo. No 360×640 o mapa sozinho passa da metade da altura: com o botão no fim do conteúdo, quem abre uma aventura
para jogar teria de rolar a janela inteira para achar o "Iniciar". Com o rodapé preso embaixo, a ação fica sempre na
zona do polegar, e a ordem pedida no #307 continua valendo na leitura (objetivo → mapa → objetivos → ação, de cima para
baixo). O rodapé é uma faixa com filete em cima, sem caixa (regra 10).

## Aceite

- [x] Tocar num cartão (capa ou "Detalhes") abre a janela por cima da lista; a lista fica atrás, mesma rolagem
- [x] Nenhum bloco/formulário entre os cartões; o cartão tocado não muda de altura nem empurra os vizinhos
- [x] Dentro da janela: capa, nome, rank, mapa(s) com todos os objetivos, recompensa, requisitos/cadeado, ação principal;
      Abandonar quando em andamento; linhas de partida e convites das mesas
- [x] Fechar por ×, fundo, Esc e voltar: a lista volta igual (mesmos nós, sem recarga) e na mesma rolagem
- [x] `role=dialog`, `aria-modal`, foco preso, Esc fecha, foco volta ao cartão que abriu
- [x] Celular (360×640, 412×892): janela quase em tela cheia; desktop 1366×768: centrada, largura de leitura; o corpo rola
      dentro da janela e a ação fica sempre à vista
- [x] Abrir e fechar não pedem nada ao servidor nem redesenham a lista
- [x] Mantidas: ranks no topo, sem rótulo de tipo, cadeado, cover, botões na paleta, sem flash, Histórico e Livro (#311)
- [x] `checar-aventuras` (3 tamanhos), `checar-ci`, testes JS e os Python focados verdes; `ruff check app` limpo;
      catraca exit 0; primeira tela ≤ 240 KB; paleta sem hex novo

## Adendo do Erick (20/12, 19:08): a janela nasce ANIMADA e COMPLETA

Princípio: nada de listagem que vai abrindo; a informação aparece com animação e tudo de uma vez.

- **Animação, na linguagem da mochila.** A mochila (folha de detalhe do item, `inv-folha` em `gravura.css`, e o painel do
  jogo `.coluna-painel` em `ux.css`) entra em **220 ms `ease-out`**, subindo, com o fundo sépia escurecendo e sombra de
  elevação. A janela usa a mesma duração e curva: `aventura-janela-entra` (de `opacity 0; translateY(1rem) scale(0.96)`
  para o lugar) e o `::backdrop` com `aventura-fundo-entra` (o escuro sobe de 0 ao tom de `dialog.perfil`), mais a sombra
  `0 1rem 2.5rem rgb(0 0 0 / 35%)` da `folha-baixo`. Não sobe de baixo como uma folha porque a janela é centrada (e no
  celular ocupa quase a tela): ela sobe de leve e cresce. Fechar continua seco (só a abertura foi pedida, e o foco volta
  na hora). `prefers-reduced-motion: reduce` → `animation: none` na janela e no fundo.
- **Tudo de uma vez.** A janela inteira anima como uma peça só (nada escalonado), e o conteúdo já está montado quando ela
  abre. Duas coisas ainda entravam depois ou atrás de clique:
  - "O que se sabe até agora" (sagas de atos) era um `<details>` fechado → virou seção aberta com `h3` e a lista.
  - O mapa da campanha baixava depois de a janela abrir ("Abrindo o mapa…" e o mapa entrando depois) → agora
    `abrirDetalhe` espera o mapa antes do `showModal` (até 2,5 s; depois disso abre e o mapa entra quando chegar). Pedido
    único por campanha (`buscarMapas`), e um toque em outro cartão/rank durante a espera vence (`abrindo`).
- **Achado na verificação:** reaberta, a janela nascia rolada onde a anterior ficou (o `scrollTop = 0` vinha antes do
  `showModal`, com o corpo sem desenho). Capa e objetivo ficavam escondidos em cima: contra o "tudo na cara". Corrigido
  em commit separado; o checador cobra o corpo no topo ao abrir.
- **Checador** (`checar-aventuras.mjs`, bloco "animada"): com `reducedMotion: no-preference`, missão (em andamento), saga
  e campanha (bloqueada para o herói): `animationName` da janela = `aventura-janela-entra` (0.22s) e do `::backdrop` =
  `aventura-fundo-entra`, animação rodando; capa, mapa (sem "Abrindo o mapa"), todos os objetivos, recompensa (quando o
  cartão a anuncia) ou requisitos, e a ação no rodapé visíveis ao abrir, sem `details` fechado, `aria-expanded=false` ou
  "ver mais", corpo no topo; foco no × no meio da animação, Esc fecha, foco volta ao cartão. Com `reduce`: nenhuma animação.

## Verificação (sessão de fechamento, 20/12)

Servidor local em modo falso (porta 8765, `RPG_LLM_FAKE=1`, banco `tmp-testes/rpg-ci-aventuras.sqlite`).

| Verificação | Antes do adendo (d02872c) | Depois (97d71ba) |
|---|---|---|
| `checar-aventuras.mjs` (360×640, 412×892, 1366×768) | 271 OK, 0 falha | 304 OK, 0 falha |
| `checar-ci.mjs` | Tudo certo (exit 0) | Tudo certo (exit 0) |
| `node --test tests/js/*.test.mjs` | 270/270 | 270/270 |
| Python focados (fase41, livro, saguão, grupo, peso do front, paleta, guilda) | 67 passed | — (ver abaixo) |
| Todos os `tests/*.py` que leem `aventuras.js` + focados | — | 309 passed |
| `ruff check app` | limpo | limpo |
| `scripts/catraca.py` | exit 0 (55 funções > 12; mypy 0) | exit 0, sem subir teto |

Parte 1 não achou falha causada pelo modal. Única quebra depois do adendo: `test_design_d1::test_preparacao_segue_o_cartao_a_vista`
lia o fonte procurando `const item = itemDaVista(id);`; agora é `let` relido depois da espera do mapa. O teste passou a
cobrar as duas leituras (mesma garantia, nada afrouxado). Obs.: a catraca precisa do `ruff` do venv no `PATH`.

## Checkpoint

- [x] Diagnóstico e plano (este documento)
- [x] Janela no `aventuras.js`, inline removido (o módulo sobe para `?v=3` no `app.js`, para o celular não ficar com o antigo em cache)
- [x] Checador de telas reescrito para a janela
- [x] Testes Python/JS ajustados
- [x] Rodada de verificação completa (tabela acima)
- [x] Adendo: janela animada (curva da mochila) e completa; checador cobra; janela reaberta no topo
- [ ] Push, PR e CI 16/16 (fica para o Caju; esta sessão não faz push)

## Desvios

- **Rodapé preso em vez de "rolar a janela inteira".** O adendo diz que, se o conteúdo passar da janela, rola a janela
  inteira. Ela rola num só lugar (o corpo), mas o cabeçalho (nome, ×) e o rodapé (Iniciar/Continuar…) ficam presos, pelo
  motivo do plano: no 360×640 o mapa sozinho passa da metade da tela e o botão de jogar sumiria. Não há rolagem aninhada
  nem seção escondida. Se o Erick quiser literalmente a janela toda rolando (botão no fim), basta tirar o `overflow` do
  corpo e pôr no `dialog`. **Ponto para o playtest.**
- **Espera do mapa da campanha.** Na primeira abertura de uma campanha a janela demora o tempo do `/mapas` (até 2,5 s)
  para nascer completa, sem indicador no cartão durante a espera. No local leva < 200 ms. **Ponto para o playtest em 4G.**
- `?v=3` do `aventuras.js` não subiu de novo: a branch ainda não foi publicada, o `v=3` já é novo para o celular.
- `docs/mapa-do-que-falta.md`: marcar `[x]` fica para quando o PR tiver número.

## Repreparo da faxina (21/12, conta 3)

A operação deste PR tinha sumido da fila de publicação; o vigia nunca mergearia. Repreparo contra a main em dois
tempos (2772e1a e depois 8db7995, com #341/#321/#349 mergeando durante o preparo):

- Conflitos do 1º merge: comentário de cabeçalho de `static/aventuras.js` (união: janela do modal + régua do portão
  do #328) e bloco "Iniciar na janela" de `scripts/ux/checar-aventuras.mjs` (mantido o da branch).
- A suíte de tela na árvore unida caiu 5×, e a mesma suíte na main limpa passou inteira — as 5 eram da combinação
  #327×#328, não do ambiente: (a) 3× "caminho da Guilda abre a Prova": a prova do #328 lia `li[data-aberto]`, que é
  o contrato do detalhe embutido; no desenho deste PR o estado mora na janela (o teste Python da própria frente
  cobra a AUSÊNCIA de `data-aberto`). A prova passou a ler `#aventura-janela[open]` (`dataset.conteudo`), mesma
  força, sem tocar no produto. (b) 2× no 412: com o portão, o caminho da Guilda abre o Farol e a semente já tem o
  Farol começado — o botão da janela é "Continuar" (diálogo de retomar), não "Iniciar"; o bloco foi adaptado e
  documentado no próprio script (criar do zero pela janela segue coberto pela Prova do veterano). O diálogo de
  retomar aberto era também a causa da 2ª falha (votos cobertos no `elementFromPoint`).
- Verificação final na árvore (bee0ede): 101 testes Python focados verdes (incl. `test_detalhe_abre_numa_janela_
  sobre_a_lista` e os do re-ranqueamento), ruff limpo, catraca exit 0, e `checar-aventuras.mjs` COMPLETO verde:
  321 OK / 0 falhas (360×640, 412×892, 1366×768). `ci.yml` idêntico ao da main; `?v=` iguais aos da main.
- Push via push-files e operação `merge-327-modal` registrada na fila; merge é do vigia, com CI verde no head novo.
