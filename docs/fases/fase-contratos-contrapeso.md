# Contrato rank C — Masmorra do Contrapeso: desenho da mecânica

> Frente da onda das missões, sequência pós-lote 2 (ordem da mesa, 20/12
> 23:46): um PR por contrato, pelos rascunhos do Astra
> (`~/workspace/proactivity/reauditoria-chatgpt-20-12/missao2-rascunhos-contratos.md`,
> seção 02). Desenho do coordenador (Caju) a partir de `app/contratos.py`
> (main `0d87769`) e dos sistemas atuais. A sessão implementa; desvio se
> declara no PR.

## `contrato-masmorra-contrapeso` (C, nv 6) — INVESTIGAÇÃO + FURTIVIDADE (masmorra mecânica)

**Mecânica declarada: investigação com ator e pistas (o relojoeiro
desaparecido) + furtividade contra a patrulha do Autômato, com marco novo
`galeriaAtravessada`.**

Estado atual: marcos `[ritmoEntendido (narrativo), automatoSuperado
(inimigo), destinoDoPendulo (final)]`, ambiente penumbra/cobertura
parcial/ruído alto, sem atores/pontos. Os beats já escrevem as rotas
("medir o vai e vem, ler as marcas dos antigos relojoeiros ou seguir o som
do contrapeso"; "vencido, travado com uma peça na engrenagem certa ou
enganado com o ritmo falso") — hoje é narração; vira sistema:

- **Ator `relojoeiro`** (o relojoeiro desaparecido que mantinha a
  masmorra): investigável — pistas nas marcas de manutenção dele, no
  diário/registro da torre e no mecanismo do pêndulo. As pistas (3–5,
  métodos variados: investigar as marcas, observar o vai e vem, seguir o
  som do contrapeso) somam peso e marcam **`ritmoEntendido`** pelo motor.
  O que ele sabe (o ritmo e a engrenagem certa) é o segredo que a
  investigação revela.
- **Ator `automato`** (guardião, perfil guarda): `inimigoId =
  automato_contrapeso`, percepção declarada na faixa do nível 6; patrulha
  a galeria do pêndulo.
- **Marco novo `galeriaAtravessada`** (entre `ritmoEntendido` e
  `automatoSuperado`): atravessar a galeria enquanto o Autômato patrulha
  é **furtividade** contra a percepção passiva dele — o ambiente já ajuda
  (ruído alto −2 na percepção, penumbra idem, como o motor já calcula).
  Passar despercebido = posição preparada pro confronto (surpresa/
  distração disponíveis); ser percebido = o Autômato vem em alerta.
- **Consequência do ritmo**: com `ritmoEntendido`, "travar com uma peça
  na engrenagem certa" e "enganar com o ritmo falso" viram preparação
  real do encontro (o herói age com a informação: distração/preparação
  que o motor de furtividade/combate já sustenta); sem o ritmo, a galeria
  é tentativa-e-erro narrada pelo motor de furtividade puro e o confronto
  é direto.
- O desfecho (`destinoDoPendulo`) segue com as opções atuais.

**Fora desta v1 (dependências futuras, registradas pelo Astra e
confirmadas aqui):** relógio de perigos ambientais (ciclos do pêndulo
como timer), armadilhas persistentes e vitória por sabotagem pura — o
motor não sustenta nenhum dos três hoje; a v1 usa exploração +
furtividade, como o próprio Astra recomenda.

## Fora de escopo
- id, título, rank, nível, `final_enemy`/`final_enemy_stats`,
  recompensas-base e tema intactos. O marco novo entra no meio da cadeia
  (declaração explícita de mudança de estrutura).
- Não depender das peças do PR #337 (`superacao` etc.): este PR usa só
  sistemas já na main. Se a implementação provar que precisa de alguma,
  pare e declare em vez de duplicar a peça.
- Duração de contrato (12–15 turnos) mantida: aprofundar, não esticar.

---

# Implementação (conta 3) — diagnóstico, plano, aceite e checkpoints

> Branch `caju/contratos-contrapeso` (a partir da main `0d87769`). O desenho acima é do Caju e fica
> intacto; daqui pra baixo é a sessão que implementa. Desvio se declara aqui e no PR.

## Diagnóstico (main `0d87769`)

- `CONTRAPESO` (`app/contratos.py`) tem só roteiro, chefe e ambiente (penumbra, cobertura parcial,
  ruído alto). Sem `atores`, sem `pontos`: `ritmoEntendido` é marco narrativo comum, que o narrador
  fecha com qualquer teste vencido. O Autômato não tem ator, então a furtividade cai no caminho
  `_sem_atores` (esconder-se só dá vantagem no próximo ataque; ninguém percebe nada).
- O motor já tem tudo para a investigação (`app/engine/npcs.py`: pistas com peso,
  `marcoAoIdentificar`, `marco_bloqueado`) e para a furtividade contra um ator (percepção passiva com
  penumbra −5 e ruído −2, graus, distração, surpresa).
- **Falta no motor** (nada disso existe na main nem no #337):
  1. marco ligado a uma **travessia** furtiva contra um ator (só o motor marca; o resultado muda o
     estado do ator);
  2. **preparo condicionado a um segredo**: distrair ou travar o ator só funciona com um marco já
     cumprido (o ritmo);
  3. a regra do chefe cara a cara (`app/engine/chefe.py`) toma qualquer teste social que cite o chefe
     como tentativa de convencê-lo (só 20 natural; falhar puxa a luta). "Enganar o Autômato com o
     ritmo falso" (Enganação) cairia nela em vez de ser a distração do desenho.
- A escolha consequente do contrato (`app/escolhas_dados.py`) já fala de "um relojoeiro antigo preso
  numa sala que gira" que ensina a contar o vai e vem. Hoje é só texto em `pistas` (sem peso): quem o
  solta ouve o ritmo e o motor continua dizendo que o ritmo não foi entendido.

## Plano (o que entra)

1. **Dados do contrato** (`app/contratos.py`, `data/mapas/...json`):
   - marco novo `galeriaAtravessada` ("Galeria do pêndulo atravessada", narrativo) entre
     `ritmoEntendido` e `automatoSuperado`; objetivo novo no mapa (subtítulo "Galeria do pêndulo");
   - ator `relojoeiro` (civil, "Relojoeiro desaparecido"; preso nas salas que giram): 5 pistas,
     métodos todos diferentes, `pistasParaIdentificar` 4, `marcoAoIdentificar: ritmoEntendido`;
   - ator `automato` (guarda, `inimigoId: automato_contrapeso`, percepção +6 declarada), com
     `travessia` (marco `galeriaAtravessada`) e `preparo` (exige `ritmoEntendido`: distrair e travar);
   - pontos de interesse (um por pista + o da galeria) e beats reescritos para o que o motor faz.
2. **Motor, campos opcionais e genéricos do ator** (`app/engine/npcs.py`):
   - `travessia: {marco}` — esgueirar-se/seguir contra o ator marca o marco pelo motor, em qualquer
     grau. Sucesso/crítico = despercebido (surpresa categoria 1); parcial = passou com ruído
     (vantagem, sem surpresa); falha/desastre = percebido, o ator fica em alerta. Atacar o ator (ou
     ele cair/ser superado) também atravessa, à força. Antes disso o marco é do motor
     (`marco_bloqueado`).
   - `preparo: {exige, distrair, travar}` — sem o marco `exige`, a distração não pega (o barulho fora
     do compasso não engana a máquina) e travar a engrenagem não acha a peça certa; com ele, distrair é
     a distração de sempre e travar (teste com CD própria) aplica `impedido` ao inimigo ligado
     (condição já registrada: preso no lugar, quem ataca tem vantagem).
3. **Chefe** (`app/engine/chefe.py`): distrair o chefe cujo ator declara `preparo.distrair` não é
   tentativa de convencê-lo (não cai no 20 natural). Recorte estreito: outros contratos não mudam.
4. **Escolha** (`app/escolhas.py` + dados): efeito novo `pistaDoAtor` — soltar o relojoeiro entrega a
   pista dele com peso (as batidas), em vez de texto solto.
5. **Testes** `tests/test_contratos_contrapeso.py` no padrão dos lotes.

## Como se joga (v1)

1. **Salas que giram** — o relojoeiro sumiu e deixou o ritmo nas marcas. Pistas (CD 12–14): examinar
   as marcas de manutenção (Investigação, peso 2), medir o vai e vem (Percepção, peso 1), as pegadas
   de graxa em volta da base (Sobrevivência/arredores, peso 1), seguir o som do contrapeso (peso 2) e
   conversar com o relojoeiro preso (ou soltá-lo na escolha: peso 1). Peso 4 = **ritmoEntendido**
   pelo motor. Uma olhada só nunca basta; o narrador não fecha o marco.
2. **Galeria do pêndulo** — o Autômato patrulha. Furtividade contra a percepção passiva dele
   (16 −5 penumbra −2 ruído = 9; em alerta, 14). Com o ritmo: "bater o ritmo falso" distrai (−5 por 2
   turnos) e travar a roda de escape (CD 14) deixa o Autômato **impedido** 2 rodadas. Sem o ritmo,
   nada disso pega: é furtividade pura. Atravessar marca **galeriaAtravessada**; despercebido dá o
   ataque surpresa, percebido traz o Autômato em alerta. Atravessar **às claras** (sem se esconder: "passo
   pela galeria", pedir passagem) também atravessa, sem teste de esconder: o Autômato vê (percebida, alerta,
   sem surpresa). Com ele distraído pelo ritmo falso, passar às claras é despercebido.
3. **Autômato** (55 PV, CA 15, inalterado) e **destino do pêndulo** como hoje.

## Aceite

- [x] identidade intacta (id, título, rank C, nível 6, `final_enemy`/stats, recompensas, span 12–15);
      `validar_roteiro` limpo; marcos na ordem com `galeriaAtravessada` no meio; mapa com o objetivo novo
- [x] narrador não marca `ritmoEntendido` nem `galeriaAtravessada`
- [x] pistas acumulam até o ritmo (peso 4); uma pista leve não basta; pista repetida não soma
- [x] galeria despercebida (marco + surpresa/vantagem) × percebida (marco + alerta, sem vantagem)
- [x] sem ritmo: distrair e travar não pegam; com ritmo: distrair baixa a percepção e travar impede
- [x] atacar direto atravessa à força (o marco não trava a missão); furtividade não vence o chefe
- [x] escolha "soltar" entrega a pista com peso; segredo não vaza em `mundo_publico`
- [x] vizinhança verde; `ruff check app` limpo; `scripts/catraca.py` exit 0 sem subir teto

## Checkpoints

- [x] 1. Leitura (padrão, desenho, rascunho do Astra seção 02, livro-do-sal, lotes 1 e 2) e
      diagnóstico/plano neste doc.
- [x] 2. Motor: `travessia` e `preparo` do ator (`app/engine/npcs.py`), distração preparada fora da regra do
      20 natural (`app/engine/chefe.py`), `pistaDoAtor` na escolha (`app/escolhas.py`), falta do marco da
      travessia (`app/story_progresso.py`) — commit `69c92d3`.
- [x] 3. Dados: atores, pontos, marco `galeriaAtravessada`, beats e mapa — commit `51e6b0e` (com os ajustes
      declarados em 2 testes de outros arquivos, abaixo).
- [x] 4. `tests/test_contratos_contrapeso.py` (20 testes) e dicas dos pontos na frase que pede teste — commit
      `1447d96`.
- [x] 5. Verificação: novo + vizinhança (npcs/furtividade, pontos, guilda/contratos, chefe cara a cara, frente B
      da escolha, mapas, bug13, conclusão, pedágio, missões geradas/topo, catálogo, carrossel) **256 passed**;
      `ruff check app` limpo; `scripts/catraca.py` exit 0 (54 acima de 12, mypy 0; `depois_da_acao` caiu — não
      gravei o ganho, fica para o Caju decidir com o #337 na fila). Suíte completa não rodou local.
- [x] 6. **Fechamento do CI vermelho (21/12, conta 3).** Suíte de diagnóstico local: 2 failed / 3695 passed.
      - **Heads:** o remoto `d9013ca` é o squash dos 6 commits locais (`d2de601..86e0f3b`, árvore idêntica,
        `git diff` vazio). Os 6 ficaram preservados em `backup/contrapeso-local-86e0f3b` (local); a branch
        foi alinhada a `d9013ca` para o push seguir fast-forward, sem force.
      - **Falha 1 — `test_guilda_jornada::test_jornada_de_e_ate_s_pela_api`, bug real.** Causa raiz:
        `galeriaAtravessada` é só do motor (`marco_bloqueado` barra o narrador), mas o motor só o marcava por
        Furtividade/seguir contra o Autômato ou atacando-o. Quem só passava pela galeria ou pedia passagem
        nunca cumpria o passo, e a insistência do narrador (`app/story.py::_insistencia_do_narrador`) só
        destrava marco de NPC com segredo: trava sem saída. Prova (motor direto, 40 sementes cada, com o
        ritmo e na galeria): "atravesso a galeria do pêndulo", "passo pela galeria até o fundo" e a fala do
        jogador genérico → `galeriaAtravessada` False em 40/40, em qualquer grau. Pela API, o jogador genérico
        ficou 29 turnos em "Convenço…: galeria do pêndulo atravessada" (o `ritmoEntendido` dele veio pela
        insistência, regra antiga e legítima). Era o ponto que este doc tinha registrado como aceitável.
      - **Correção** (`613957c`): travessia às claras em `app/engine/npcs.py` (`_travessia_as_claras`): verbo de
        travessia com o guarda em cena ou o lugar dele citado → marca como `percebida` (guarda localiza,
        suspeita ≥ 6, reage; sem surpresa). Distraído pelo ritmo falso → `despercebida`. Furtividade e ataque
        como antes. `falta_do_marco` cita o caminho às claras. +6 testes no arquivo do contrato (26 no total);
        nenhuma asserção afrouxada. Depois: 40/40 marcam; pela API o genérico conclui em 22 turnos.
      - **Verificação:** `test_contratos_contrapeso.py` 26 passed; vizinhança (23 arquivos: npcs/furtividade,
        guilda ×6, pedágio, bug13, pista×marco, marcos, conclusão, farol, frente B, narrador, sagas, Wendel,
        C8, poderes, herdeiros) **460 passed**; `test_guilda_jornada.py` **3 passed** (730 s, VM carregada);
        `ruff check .` limpo; catraca exit 0 sem violação (54 acima de 12, mypy 0; 1 ganho não gravado).
      - **Falha 2 — `test_carga::test_cem_jogadores_simultaneos`, ambiental.** Isolado (sem suíte minha em volta)
        também falhou, mas a VM de 4 CPUs estava com load 3–9 por suítes de outras sessões, que não são minhas
        e não parei. Placar isolado: p95 51.018 ms (p50 50.926, max 51.055), 100 ok / 0 falhas. Prova de que não
        é a branch: a base `0d87769` (worktree temporária, já removida), alternada com a branch sob a mesma
        carga, **também falha**: base p95 73.111 ms × branch 70.533 / 58.328 ms. p50≈max vem do desenho do
        teste (100 jogadores num só event loop via `asyncio.gather` + `ASGITransport`: todos terminam juntos;
        a latência mede o CPU livre da máquina). Sem mudança de código por ele.
      - **CI:** as 4 falhas Python do PR são o mesmo job em 2 eventos (push + pull_request) × 2 versões
        (3.12/3.13), não um teste por versão; os logs pedem login (o `gh` não está autenticado nesta conta).
        A VM só tem 3.12: o 3.13 fica para o CI novo depois do push.
- [x] 7. **Repreparo contra a main `b147239` (#346 + #347)** — merge de `origin/main` sobre `dc48afa` (árvore =
      `a62674f7`). Sem push (a mesa publica).
      - **Conflitos (3 arquivos, união dos dois lados em todos):**
        - `app/engine/chefe.py` (`tentativa`): a branch tinha `distracao_preparada`, a main (#337) `fala_com_testemunha`;
          ficaram as duas saídas antecipadas.
        - `app/engine/npcs.py` — docstring: os campos `travessia`/`preparo` (Contrapeso) + `superacao`/
          `aliadoDoHeroi`/`testemunha` (Lote 2) + `coacao` (#347). `contexto_do_teste`: `cdSegredo` (superação do
          chefe, decidida antes em `chefe.py`) primeiro, depois `_contexto_de_travar`. `termos_secretos`: o
          `_nome_secreto` da main e o filtro da branch (termo igual ao nome público não é segredo) juntos.
        - `tests/test_guilda_contratos.py`: só o comentário (cita Contrapeso e Pedágio com 4 marcos).
      - **Auto-merge conferido por grep:** `_travessia_as_claras` definido e chamado em `depois_da_acao` (ao lado de
        `chamar_aliado_do_heroi` e `coacao_no_mundo`); `coacao`/`_coacao_na_cena` presentes; `CONTRAPESO` e `PEDAGIO`
        em `CONTRATOS`; `app/story_progresso.py` = main (#346, `decisao_final_explicita`/`sem_viagem`) + a linha de
        `travessia` em `falta_do_marco`.
      - **Placares:** focados (contrapeso, lote1, lote2, pedágio ×2, horto, ninho, guilda, conclusão escolha final)
        **177 passed**; vizinhança (npcs_furtividade, story, bug13, chefe cara a cara, conclusão missões) **70 passed**;
        `ruff check app` limpo; catraca exit 0 (54 acima de 12, mypy 0; 1 ganho não gravado). Suíte completa fica
        para o CI; a Falha 2 (carga) segue ambiental, não rodada aqui.
- [x] 8. **Repreparo nº 2 contra a main `f46340b` (#328, Portão do jogador novo)** — `origin/main` não andou além
      de `f46340b`. Merge sobre `599cbe7`. O PR remoto (`096343c0`, árvore igual à local, paternidade diferente
      por causa do push-files) dava conflito no GitHub em `chefe.py`/`npcs.py`/`test_guilda_contratos.py`
      (base antiga `0d87769`); localmente a branch já carrega os merges anteriores e o merge foi **limpo, sem
      conflito**. O #328 só trouxe arquivos que a branch não toca (`app/guilda.py`, `static/aventuras.js`,
      `app/rotina.py` etc. — todos iguais à main após o merge).
      - **Conferência por grep:** `_travessia_as_claras` definido e chamado em `depois_da_acao`; `coacao`/
        `_coacao_na_cena` presentes; `tentativa()` com `distracao_preparada` e `fala_com_testemunha` em sequência;
        `CONTRAPESO` e `PEDAGIO` em `CONTRATOS`; diff de `app/story_progresso.py` contra a main = só as 2 linhas da
        `travessia` em `falta_do_marco`; diff de `app/guilda.py`, `static/aventuras.js`, `app/rotina.py` contra a
        main vazio. Diff total da branch contra a main: os mesmos 11 arquivos de sempre.
      - **Placares:** focados (mesmo conjunto do checkpoint 7) **177 passed**; vizinhança (os 5 do checkpoint 7 +
        `test_engine`) **93 passed**; fronteira (`test_fase2_frente_b`, `test_portao_jogador_novo`) **29 passed**;
        `ruff check app` limpo; catraca exit 0 (54 acima de 12, mypy 0; 1 ganho não gravado). Falha 2 (carga)
        ambiental, não rodada aqui.
      - **Push (push-files):** passou → head remoto `cddc883` (pai `096343c0`), `git diff` contra o local `ec510a0`
        vazio (árvore igual).
      - **BLOQUEIO estrutural — o PR segue dirty:** `merge-tree` do head remoto × `origin/main` ainda conflita nos
        mesmos 3 arquivos (`chefe.py`, `npcs.py`, `test_guilda_contratos.py`). Causa: o push-files grava um commit
        com **um só pai** (o head remoto anterior), então a merge-base no GitHub continua `0d87769`, e contra ela os
        dois lados mudaram as mesmas linhas de formas diferentes (a branch tem a união; a main, só o lado dela).
        Republicar a árvore pelo push-files não resolve nunca. A história local faz merge limpo (`ec510a0` tem a
        main `f46340b` como pai; `merge-tree` exit 0, merge-base `f46340b`). Saídas (decisão da mesa/Erick):
        (a) `git push --force-with-lease=caju/contratos-contrapeso:<head remoto> origin HEAD:caju/contratos-contrapeso`
        da história local, com credencial git (árvore idêntica, só a paternidade muda); (b) resolver os 3 conflitos
        no editor de conflitos do GitHub (união dos dois lados, como no checkpoint 7). O `update_pull_request_branch`
        não serve: ele calcula o mesmo merge e cai no mesmo conflito.

## Desvios e mudanças fora do contrato (declarados)

1. **Motor** (`app/engine/npcs.py`): campos novos e opcionais `travessia` e `preparo`; o despacho dos métodos
   saiu de `depois_da_acao` para `_aplicar_metodo` (só refatoração, a complexidade caiu); `marco_bloqueado`
   cobre o marco da travessia; `sincronizar`/`depois_do_ataque` atravessam à força; `termos_secretos` ignora
   nome real igual ao público (sem isso, dizer "Autômato do Contrapeso" na narração contava como vazamento e
   pedia reescrita a cada turno). Nenhuma missão da main tem ator com nome real igual ao público.
2. **Chefe** (`app/engine/chefe.py::tentativa`): distrair o chefe cujo ator declara `preparo.distrair` não é
   tentativa de convencer (senão "engano o Autômato com o ritmo falso" caía no 20 natural e puxava a luta).
   Recorte estreito: só esse ator; os outros contratos não mudam. **Conflito textual provável com o #337**
   (mexe nas mesmas linhas de `tentativa`, por causa da testemunha) — trivial de resolver.
3. **Escolha** (`app/escolhas.py`, `app/escolhas_dados.py`): efeito novo `pistaDoAtor`. "Soltar o relojoeiro"
   agora entrega a pista `batidas` do ator, com peso (antes era texto solto, e o motor seguia dizendo que o
   ritmo não fora entendido). Mesmo texto da pista, mesmo custo (2 PV).
4. **Testes de outros arquivos** (nenhum afrouxado):
   - `tests/test_guilda_contratos.py`: "3 objetivos no mapa" virou "um objetivo por marco, na ordem dos
     marcos, no mínimo 3" (o Contrapeso tem 4). Ficou mais forte: confere também a ordem.
   - `tests/test_fase2_frente_b.py`: o conjunto de efeitos aceitos ganhou `pistaDoAtor`, e o teste passou a
     exigir que a pista citada exista no ator da própria missão.
5. **Percepção do Autômato**: +6 (passiva 16). O desenho fala em "penumbra idem" ao ruído (−2), mas o motor dá
   −5 na meia-luz; com +6 a galeria fica em CD 9 (14 em alerta, 4 distraído). Com +3 do perfil guarda seria
   CD 6, trivial para rank C.
6. **Ordem dos atores**: o Autômato vem primeiro. `em_cena` é "grudento" (quem já esteve nas salas leva o
   relojoeiro em cena para a galeria); assim, na galeria, a ação sem nome é com o Autômato. Coberto por teste.

7. **Travessia às claras** (fechamento, `613957c`): o desenho previa só "furtividade ou confronto direto"
   para a galeria. Passar sem se esconder agora também atravessa, como `percebida` (o guarda vem em alerta),
   porque sem isso o marco só do motor travava a missão. Vale para qualquer ator com `travessia` (hoje só o
   Autômato).

## Pontos para o Caju

- **Linha da revelação do ritmo**: sem o campo `revelacao` do #337 (não usei), a linha do motor é "🧩 As pistas
  se encaixam: Relojoeiro desaparecido é Mestre Abílio Balancim." + marco "Ritmo da masmorra entendido". Quando
  o #337 entrar, vale um `revelacao` no relojoeiro dizendo o ritmo (uma linha de dado).
- **Ação trivial** (pré-existente, `app/engine/testes.py`): "sigo o som do contrapeso" ou "pergunto ao
  relojoeiro" sozinhos são dispensados como ação comum (sem teste, sem pista). As dicas dos pontos já levam à
  frase que rola ("escutando", "convencer"); o narrador/rumo também. Vale olhar no playtest se a IA pede
  Percepção para "sigo o som" (dispensa) ou Furtividade (rola).
- ~~"Atravessar a galeria" sem dizer silêncio/escondido não marca nada~~ — **era a trava que derrubou a
  jornada no CI; corrigida no fechamento** (checkpoint 6). O "falta:" do painel agora diz "passar por
  Autômato do Contrapeso (Furtividade; às claras, ele vem em alerta; ou à força)".
- Fora da v1, como no desenho: relógio de perigos (ciclos do pêndulo), armadilhas persistentes e vitória por
  sabotagem pura. Travar dá `impedido` 2 rodadas (vantagem para quem ataca), não vence o chefe.
- `tests/test_guilda_contratos.py` tem `import json` sem uso (pré-existente na main; o CI só roda ruff em
  `app`). Não mexi.
- `docs/mapa-do-que-falta.md` não tem item para o retrofit de mecânica dos contratos; nada a marcar.
