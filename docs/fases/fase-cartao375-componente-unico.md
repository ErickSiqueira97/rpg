# Cartão 375: componente ÚNICO de missão (etapas 1–2)

Base: `main` `55a35887` (#771). Branch `caju/cartao375-componente-unico`. Sessão Sasa (perfil padrão); a Conta 3
continua deste checkpoint. Sem merge.

Brief: `~/workspace/orquestracao-claude/brief-componente-unico-missao.md` (decisão do Erick, 30/12 21:54; desenho
refinado 22:13: solo e sala = O MESMO componente, a sala só acrescenta a PRESENÇA dos jogadores).

Escopo desta sessão: etapa 1 (inventário) e etapa 2 (componente). Etapas 3 (roteamento total, apagar o caminho
antigo, prints nas 3 telas) e 4 (dados do catálogo contra o contrato) ficam para a próxima sessão.

## Checkpoint

- [x] Doc da fase (este arquivo).
- [x] Etapa 1: inventário dos caminhos em `docs/componente-missao-inventario.md` (solo×grupo primeiro).
- [x] Etapa 2: `static/missao-tela.js` (o componente) + `tests/js/missao-tela.test.mjs` (20 testes).
- [x] Gates: JS 607/607 (`node --test tests/js/*.test.mjs`), vizinhança Python 1177 ok (49 arquivos: CSP, peso do
  front, estáticos, anti-IA, 318, HUD, mesa, grupo, mapas, tela de jogo...), `ruff check` ok, `catraca.py` exit 0.
- [x] Push da branch + relatório `~/workspace/orquestracao-claude/sasa-375-resultado.md`.
- [ ] Etapa 3: roteamento total (sessão Sasa de 30/12, noite; a Conta 3 ficou sem cota) — andamento em "Etapa 3: onde está" abaixo.
  - [x] 3a. O componente monta a ÁRVORE DA MISSÃO-MODELO (ids do solo; prefixo `grupo-` na sala) — `ba42246c`.
  - [x] 3b. Componente cobre fim (texto, Voltar), bússola (só os feitos, D1), mapa embutido (gancho `eventos.mapa`),
    NPCs e lugar do painel, abas, Enter, herói da ficha, medidor da casa (`eventos.medidor`) e a presença inteira da sala
    (frente, pausa/retomar, sozinho, narrar, votação com a pergunta, sem turnos, encerrar para todos, lacre, vez).
  - [x] 3c. MESA roteada: `#grupo-mesa` monta o componente em `#grupo-partida` (`grupo.js`, `desenharPartida`); saiu a
    marcação antiga da partida do `index.html`, o `desenharHud`, a bandeja `desenharIdeias`/`ideiasDaCena`, a folha
    `desenharVotacao`, `marcosDaMesa`, `diarioDaMesa`, `pausaEAviso` e os listeners velhos — `9e997c49`.
  - [x] 3d. CSS: `#jogo` → `:is(#jogo, #grupo-partida)` e ids `#X` → `:is(#X, #grupo-X)` (mesma especificidade, script
    mecânico nos seletores); saiu o CSS da bandeja, da votação em folha, do objetivo/status/sozinho/limite antigos — `615f728c`.
  - [x] 3e. Prova no navegador: `scripts/ux/checar-375-componente.mjs` verde em 360×640, 412×892 e 1366×768 (árvore,
    estilo computado das peças comuns, as mesmas opções, Regra 10, nada vaza, sem erro de JS) — `b079fdc2`.
  - [x] 3f. SOLO roteado (sessão Sasa de 31/12, madrugada):
    - [x] 3f-1. `app.js` monta o componente em `#jogo` (`garantirTelaSolo`, import tardio de `missao-tela.js`, prefixo "")
      ao abrir a missão; saiu o bloco `#jogo .mesa` do `index.html` (a faixa da voz fica solta em `#jogo`, como já era
      compartilhada); as ligações de topo sobre nós da missão esperam a montagem (`aoMontarSolo`) — `db293712`.
    - [x] 3f-2. Cena (lugar com Runas, direção, PV/PE/XP, condições nomeadas) e opções (O que fazer agora, golpes, viagens,
      encerrar, rumo, mochila) do solo saem do componente (`eventosDoSolo`, `extrasDoSolo`); apagados `atualizarAtalhos`,
      `atualizarViagens`, `linhaDeDirecao` e `etiquetaHud` do `app.js`. O envio segue do `acao.js` (o componente não
      recebe `enviar` no solo, para não enviar duas vezes) — `3fc80b72`.
    - [x] 3f-3. Testes Python que fixavam a marcação antiga do `index.html` ou o código apagado (57 na rodada de 31/12
      06:30, em 35 arquivos; lista em "3f-3: falhas"): passar a ler a árvore do componente / o código novo, sem afrouxar.
      FEITO (`35073306`…`82fd1866`, `0899dccd`): os 172 arquivos de teste que leem `static/` passam (1.863 ok, 3 pulados,
      rodada de 31/12 após a retomada do OOM), nenhum afrouxado.
    - [x] 3f-4. Painel do solo dentro do componente — `04826c27`: NPCs (chip, Falar → `eventos.falar`), pistas (3 últimas
      + Ver todas → `eventos.verPistas`), objetivos da história (`abertos`), pergunta do gancho, Vida do painel, "Você
      está em", marcos com a regra da missão-modelo (desfecho `faltaDoMarco`, objetivo, dica, legado), mapa embutido
      (`eventos.mapa`/`eventos.semMapa`) e o espaço reservado sem mapa — nos dois modos. Saíram `preencherVitais`,
      `MARCOS_*`, `itemDaDica` e o desenho de NPCs/pistas/diário do `preencherPainel`. FICA no solo (por hook, módulos
      da casa): Mochila (`rpgInventario`), Árvore, Diário da Guilda, perguntas em aberto (fetch), Ficha; o fim mora no
      componente desde `0899dccd` (`fimDaMissao`: texto, ganhos, Recomeçar, status, cerimônia da Prova, gancho;
      a revelação animada entra por `eventos.revelar` = `revelarRecompensa` do `app.js`); saiu `atualizarFimMissao`.
  - [ ] 3g. Torre: FORA (decisão da mesa, 30/12): modo à parte, cartões 299/336.
- [ ] Etapa 4: dados do catálogo contra o contrato (cartão 358).

## O que o componente cobre (etapa 2)

`static/missao-tela.js`, ES module sem import absoluto (roda no Node dos testes), sem `window`, sem `#jogo`/`#grupo-mesa`:

- **Contrato:** `CONTRATO` (campos do `mundo_publico` que ele lê) e `conferirContrato` (espelho do cartão 359:
  objetivo, marcos, um final e ele por último, sem repetidos).
- **Modelo puro:** `modeloDaMissao({ mundo, presenca, desfecho, heroi, extras, xp, faltas, linhaDoTempo, ecos })`
  → cena (lugar, linha de direção 318, PV/PE/XP + condições, chips Ação·Bônus·Reação, alvo), opções (golpes na Cena
  em combate, "O que fazer agora" no painel fora dele; rascunho/mochila/encerrar/rumo/viagem/voto), missão (objetivo,
  marcos com pulado e "falta"), Diário (pergunta, pessoas, pistas, ecos, linha do tempo), ação (Agir ou Pronto).
- **Presença:** `PRESENCA` (lista fechada, cada item com a classe a/b do inventário) e `presencaDaSala(d)`, que
  traduz o GET `/api/grupos/{id}` só para essas chaves.
- **Marcação única:** `montarTelaMissao(host, { prefixo, sala })` + `desenharTelaMissao(raiz, modelo, eventos)`.
  Nós de presença nascem com `data-presenca`; o único nó comum que a presença toca é o rótulo do botão de envio
  (`data-rotulo-envio`: Agir × Marcar pronto, classe b). A barra 348/360 entra por `eventos.tecnicas(barra, campo)`
  (a `barraDeTecnicas` de `tela-jogo.js`).
- **Prova central (teste):** com o mesmo mundo, a árvore do solo e a da sala são idênticas depois de tirar os nós
  de presença, fora e dentro de combate; e um teste prova que a comparação não é vazia.

## Plano da etapa 3 (onde a Conta 3 continua)

1. CSS: criar `static/missao-tela.css` (ou levar ao `hud-missao.css`) trocando os seletores `#jogo …` e
   `#grupo-mesa …` das regras de tela de missão (inventário R2: gravura 195/48, ux 188/112, hud-missao 69/44) por
   `.missao-tela …`. Medir peso da 1ª tela (≤ 240 KB; o componente é baixado só quando a partida abre, como o
   `tela-jogo.js`).
2. Solo: `app.js` monta o componente em `#jogo .mesa` e troca `atualizarCena`/`atualizarAtalhos`/`hudSolo`/painel por
   `modeloDaMissao` + `desenharTelaMissao`; ligações (`envioDeAcao`, `rpgDesfecho`, `rpgPontos.ideiaRumo`,
   `rpgSombras.ideias`, `rpgChamado.ideiaRestaurar`, `rpgMapa`, `rpgInventario`, Árvore) entram por `eventos`/`extras`.
   O que ainda não está no componente e precisa entrar antes de apagar o caminho velho: bússola e "Até aqui" (C3),
   avisos acima do campo (C10: dado, caído, aviso), Bestiário (C11), mapa embutido no painel, NPCs/loja do painel,
   Poço (M3), fim com Recomeçar/gancho/revelação da recompensa (F1), "Ver todas" das pistas, Ficha no painel.
3. Sala: `grupo.js` passa a montar o mesmo componente com `sala: true` e `presencaDaSala(d)`; as ideias deixam de
   enviar (A3), ganham chips (C5) e barra (C8). Saguão (`#grupo-preparo`) fica fora.
4. Apagar o caminho antigo: marcação `#jogo`/`#grupo-mesa` de dentro da `.mesa`, `grupo-ferramentas.desenharIdeias`
   e `ideiasDaCena`, `atualizarAtalhos`, o CSS por id. Aceite: busca pelos layouts antigos = zero.
5. Torre: decisão da mesa/Erick (inventário, item 4 do fim).
6. Testes que fixam a marcação antiga (ids `#cena-objetivo`, `#grupo-atalhos`, `#tecnicas-cena`...) mudam de contrato
   junto — nomear cada um no corpo do PR (nunca afrouxar).
7. Prints nas 3 telas (360×640, 412×892, 1366×768): Krampus, uma comum e uma S, solo e grupo.

## Etapa 3: onde está (fonte da verdade)

**Feito:** a mesa inteira (campanha e missão em grupo, inclusive Krampus e as S em mesa) renderiza pelo componente.
O solo ainda usa a marcação do `index.html` + `app.js`, mas a árvore do componente É a do solo (o teste
"a árvore do componente é a da missão-modelo" confere id por id), e o CSS já serve os dois.

**Gates no último commit da mesa (b079fdc2):** JS 608/608; checador 3 telas verde; peso da 1ª tela 238,9/240 KB e tardio 9,94/10 KB.
**Gates em `3fc80b72` (solo roteado):** JS 609/609; checador 3 telas verde (solo e mesa); sonda do fluxo solo (abrir a
cena, ideia preenche, Agir envia uma vez, abas) sem erro de JS. Python: 70 testes de contrato de marcação a migrar (3f-3).

**Contratos de teste que mudaram (nenhum afrouxado; cada um passou a conferir o componente):**
- `tests/js/cartao323-rolagem-primeiro`: lê o modelo real que vai para a tela (`desenharPartida`).
- `tests/js/sugestao-um-clique` (grupo): **A3** — na mesa a ideia agora PREENCHE o campo (cartão 327), não envia.
- `tests/js/diario-mesa-vazio`, `prova-alvo-morto`, `onda4-mapa-arvore-mesa`: as mesmas regras sobre o componente.
- `tests/test_grupo.py::test_acao_longa…`: o campo agora tem `maxlength` 1.500 = o limite do servidor (a ação válida
  mais longa chega inteira; antes a mesa não tinha limite no campo).
- `test_grupo_limite_ia`, `test_mesa_espelho_topo`, `test_saguao`, `test_sala_espera`, `test_sala_fecha_pra_todos`,
  `test_discord_fora_da_partida`, `test_grupo::test_ficha_mochila…`: apontam para o componente.

**Divergências que ficam (nomeadas):** Poço (M3) só no solo, como hoje (decisão da mesa); "Sair da mesa" só no ⋯ do
HUD (regra que já existia); a ordem por assento no combate da mesa (b).

### Como rotear o solo (3f)
1. `app.js` (clássico) faz `import("/static/missao-tela.js?v=1")` ao abrir a missão (o componente NÃO pode ir para a 1ª
   tela: a folga é de ~1 KB) e monta em `#jogo` com `prefixo: ""` — os ids ficam iguais aos de hoje.
2. Os listeners de topo do `app.js` sobre nós da `.mesa` (`#missao-ficha`, `#missao-bussola`, `#missao-mapa-tela`,
   `#comecar`, `#fim-voltar`, `#fim-recomecar`, `#aviso-caido-abandonar`, `#dicas-*`, `#tutorial-*`, `#comprar`,
   `#painel-pistas-todas`, `#texto`/`#acao`, `#voz-faixa` move) passam para um `ligarTelaSolo()` chamado depois de montar,
   ou para os `eventos` do componente.
3. `atualizarCena`/`atualizarAtalhos`/`atualizarViagens` viram `modeloDaMissao` + `desenharTelaMissao` com
   `extras` (sombras, Restaurar do Poço, Pedir um rumo), `heroi` (`heroiDaFicha(fichaAtual.detalhamento)`), `xp`,
   `linhaDoTempo` e `eventos` (`enviar` = `envioDeAcao`, `viajar` = `irParaNoMapa`, `mapa`, `medidor` = `medidorHud`).
4. Apagar o bloco `#jogo .mesa` do `index.html` e as funções substituídas; os testes que leem esses ids no `index.html`
   passam a ler `static/missao-tela.js`.

## Notas

- `docs/mapa-do-que-falta.md` não tem item deste cartão; nada a marcar.

## 3f-3: falhas (rodada de 31/12 06:30, 182 arquivos de teste que leem o front)

Rodar: `pytest -q -n 3 --dist loadfile --basetemp=$HOME/tmp-sasa375/pt <arquivos>` (com `-n 8` a máquina de 8 GB fica
sem memória e trava; sem `--basetemp` o `/tmp` de 512 MB enche). Arquivos: aventura_tela (feito), cartao318 (6), ux1_jogo
(5), tela_jogo_desktop (4), cartao285 (3), vida_presa, textos_cara_de_ia, fase0_missao_farol, ajustes_lobby_responsivo (2
cada), e 1 em: ux5_visual, ux5_redundancias, ux5_layout, ux5_celular, novato_fluxo, mapas, lore_em_partes,
inventario_componente, hud_layout_erick, fim_missao_celular, fase2_inspiracao_oferta, fase1d_tecnicas_inspiracao,
fase1d_celular, design_d3, cota_um_pv, correcoes_teste_manual, conclusao_escolha_final, combate_celular_campo,
combate_alvo_unico, cidade, cartao328_leitura, cartao271_chips_gasto, bestiario2, ajustes_tutorial, ajustes_turno_v98,
ajustes_origem_admin_cd_marcos. Padrão da migração: `id="x"` do `index.html` → `id: id("x")` no `montarTelaMissao`;
código apagado do `app.js` → o equivalente em `static/missao-tela.js`.

## Retomada de 31/12 (~03:45, depois do OOM da sessão anterior)

- O diff não commitado (fim no componente) foi revisado, ligado ao solo e commitado em `0899dccd`
  (JS 614/614; testes da vizinhança do fim 86 ok).
- 3f-3 fechado: todos os testes Python que leem `static/` verdes (4 lotes `-n 3`).
- 3f-4 fechado: "Até aqui na missão" e o aviso do desfecho (`0d4144cf`) e o aviso de caído a 0 PV (`de400614`) saem do
  componente nos dois modos; saem do `app.js` o desenho do Até aqui, `atualizarAvisoDesfecho` e o desenho/listener do
  caído. "Abandonar missão" do aviso só aparece com `eventos.abandonar` (o solo); na sala a saída segue no ⋯ do HUD.
- Gates finais (head `de400614`): JS 616/616; os 172 arquivos Python que leem `static/` 1.863 ok, 3 pulados; `ruff check`
  ok; `catraca.py` exit 0; `checar-375-componente.mjs` verde em 360×640, 412×892 e 1366×768; busca pelas funções/marcação
  antigas da missão = zero (o `.mesa` que resta no `index.html` é o do duelo). Push feito (PR #775).

### Divergências que ficam (nomeadas, decisão consciente)
- **Combate** (`desenharCombate`): continua no `app.js`, mas é UM caminho só — a mesa o chama por
  `window.rpgDesenharCombate` (com a ordem da rodada dela). Levar para o componente puxaria animações (`rpgAnimar`),
  Sombras e o bloco de iniciativa; fica para um passo próprio se a mesa quiser.
- **Módulos da casa por hook, só no solo** (marcação no componente, conteúdo do módulo): Mochila (`rpgInventario`),
  Árvore, Diário da Guilda, perguntas em aberto, Ficha, Loja da missão (`#loja-contexto`), Bestiário (`bestiario.js`
  tardio), Poço (`hud.poco`, regra de hoje mantida).
- Torre: FORA (3g), sem toque.

## Merge da main (#773 e #774) — 31/12, resolução do conflito do PR #775

A main andou com o #773 (campanhas e eventos SOLO pelo motor de mesas + barra de técnicas unificada) e o #774
(verificador do contrato). Conflitos em 5 arquivos; os dois lados ficaram:

- `static/index.html`: fica o lado do componente (o formulário estático `#grupo-acao`, `#grupo-sozinho`, `#grupo-pausa`
  e `#grupo-fim` não existem mais: nascem do `montarTelaMissao`). O `#grupo-tecnicas-cena` do #773 já existe no
  componente (`id("tecnicas-cena")` com prefixo `grupo-`). Pins `?v=` da main aceitos (viram hash ao servir).
- `static/grupo.js`: fica `desenharPartida` (componente). O que o #773 fazia no formulário antigo foi para o componente:
  `presencaDaSala` ganha a chave fechada **`solo`** (entra na lista `PRESENCA`): sem lista de presença, sem "Faltam/Todos
  prontos", botão **Agir** enquanto não marcado e sem narração, **Encerrar partida** no lugar de "Encerrar para todos".
  No `grupo.js`: rótulo do `#grupo-encerrar`, título "Encerrar a partida?" na confirmação de quem sobrou, e digitar
  desmarca a técnica selecionada (`eventos.digitou`). O texto da confirmação do Encerrar (solo) veio da main sem conflito.
  Placeholder "O que você faz?" e a dica "Enter envia" já eram do componente nos dois modos.
- `static/grupo-ferramentas.js`: fica o lado do componente (`atualizar` só desenha a Mochila; as técnicas vêm de
  `tecnicas(d, barra, campo)` chamado pelo componente). Do #773: a **chave** que evita redesenhar a barra a cada
  atualização periódica (guarda a rolagem no celular) e o `ocupado` que também respeita o campo travado.
- `static/hud-missao.css`: ficam os seletores do componente (`:is(#jogo, #grupo-partida)`). Do #773 entra a quebra em
  linhas das técnicas no computador (`@media (min-width: 60rem)`). As regras do formulário antigo da mesa
  (`#grupo-mesa[data-em-jogo] #grupo-acao …`, `[data-solo]`, votação fixa) saem com ele; a da linha de PE com técnicas
  já existia no componente (linha `:is(#jogo, #grupo-partida):not(:has(…))`). A regra "esconder 'Sem ideias' quando há
  técnicas" não se aplica: no componente esse aviso mora no painel Missão, não na bandeja.
- `tests/test_sala_fecha_pra_todos.py`: fica o lado do componente + confere que a lista some também com `d.solo`.
- Teste novo: `tests/js/missao-tela.test.mjs` "#773: a partida solo pelo motor de mesas fala como o solo".

Commits: `5e973735` (merge) e `a678b3dc` (solo no componente).

Gates do merge: JS 617/617 (`node --test tests/js/*.test.mjs`); pytest fora do tmpfs (`-n 3`): 159 arquivos da
vizinhança tela/missão/mesa 1.860 ok + 1 corrigido, e os outros 108 que leem `static/` 1.265 ok + 1 corrigido — as duas
falhas eram testes que conferiam o texto exato de linhas que mudaram (`b("Encerrar para todos"…` e `faltam: aceitos…`);
passaram a conferir a linha nova, com a mesma cobertura. `ruff check` ok; `catraca.py` exit 0.

**Push pendente (31/12):** o proxy de saída desta sessão derruba o SSH (`Connection reset by 198.19.0.1 port 3128`) e o
HTTPS não tem credencial. A branch local está pronta; quem tiver saída roda, do worktree `wt-sasa-375rot`:
`git push ssh HEAD:caju/cartao375-componente-unico` (avanço rápido sobre `09a7b624`, sem force).

Depois, a main andou de novo (#777, #778, #779: voz/retrato/convite, nenhum arquivo do componente) e entrou sem conflito
em `74676ca4`. JS 624/624; os testes novos deles + os da mesa/sala 53 ok; `ruff` ok; `catraca` exit 0.

- 31/12 (CI do #775 no head b734a9d8): anti-IA (2 valores soltos na presença → tokens, `8b5afd59`) e paineis/Aventuras (checador lê o componente; segundo voto escondido na lista que rola → `max-height: none` com a votação aberta, `6e3b8238`) corrigidos; gates e causas em `sasa-375-ci-resultado.md`.
- 31/12 (2ª rodada, head 1f9813b6): paineis caiu em "sala por link" — o `#grupo-preparo` ficava sempre `hidden` (o componente alternava só o `.grupo-saguao`); a linha volta no `grupo.js` (`97419672`). Os 4 passos do paineis verdes local; gates em `sasa-375-ci2-resultado.md`.
