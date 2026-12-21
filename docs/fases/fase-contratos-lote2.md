# Contratos escritos — Lote 2 (rank D): desenho das mecânicas

> Frente da onda das missões (ordem do Erick, 20/12 21:27). Padrão:
> `~/workspace/proactivity/padrao-missoes-mecanica-20-12/padrao.md`.
> Desenho do coordenador (Caju) ANTES do código, a partir de
> `app/contratos.py` e dos modelos `livro-do-sal` (`app/missions.py`) e do
> Lote 1 (PR #335). A sessão implementa; desvio se declara no PR.

## Contrato 1 — `contrato-ninho-raso` (D, nv 3) — PONTOS + FURTIVIDADE (o ritmo)

**Mecânica declarada: investigação por pontos/pistas que ensina o RITMO da
rachadura + furtividade pra contornar a Matriarca; a Matriarca é ator
guarda (molde do Horto, Lote 1) cujo segredo é o ritmo do núcleo.**

Estado atual: marcos `[causaDoNinho (narrativo), matriarcaSuperada
(inimigo), destinoDoNucleo (final)]`, sem sistema. Os beats já escrevem as
rotas ("investigar os cristais, ouvir o ritmo da rachadura ou seguir os
bichos"; "vencida, contornada pelo teto de cristal ou acalmada com o mesmo
ritmo da rachadura") — hoje é narração; vira sistema:

- **Ator `matriarca`** (perfil guarda): percepção definida pela sessão
  dentro da faixa do nível 3; segredo: o núcleo pulsa num ritmo que ela
  protege; `inimigoId = matriarca_sal_torto`.
- **Pistas** alimentando `causaDoNinho` (3–5, métodos variados): examinar
  os cristais de sal (investigar), ouvir o ritmo da rachadura
  (observar/escutar), seguir os bichos de sal até a fonte (seguir/arredores
  — eles fogem da luz: o ambiente penumbra conversa com isso).
- **Consequências reais**:
  - com `causaDoNinho` (o ritmo aprendido), **acalmar** a Matriarca vira
    caminho mecânico de superação (o marco de inimigo aceita a superação
    negociada, como no livro-do-sal) — sem o ritmo, essa rota não existe;
  - **contornar pelo teto de cristal** é furtividade contra a percepção
    dela: passar despercebido muda o encontro (posição/ vantagem); ser
    percebido, ela defende o núcleo em alerta;
  - o confronto direto continua existindo pra quem não investiga.
- Ambiente atual (`luz penumbra, cobertura parcial`) já serve.

## Contrato 2 — `contrato-estrada-de-brasa` (D, nv 4) — ATORES/PISTAS + ALIADOS

**Mecânica declarada: investigação com ator e pistas (sistema de
`app/engine/npcs.py`) + aliado chamável (os carroceiros) como consequência
da descoberta.**

Estado atual: marcos `[motivoDoBando (narrativo), brasaoSuperado (inimigo),
destinoDoBando (final)]`, sem sistema. Os beats já escrevem as rotas
("interrogar um carroceiro, examinar os volumes abandonados ou seguir as
pegadas de cinza"; "vencido, convencido (o bando rouba livros para trocar
por comida) ou cercado com ajuda dos carroceiros") — hoje é narração; vira
sistema:

- **Ator `brasao`** (perfil a definir pela sessão — chefe de bando):
  identidade/segredo no motor: o bando rouba livros pra trocar por comida
  (passa fome); `inimigoId = brasao_varreira`; fuga pela estrada de cinza
  com rastro, se fizer sentido no motor.
- **Pistas** alimentando `motivoDoBando` (3–5): interrogar o carroceiro
  (conversar), examinar os volumes abandonados (investigar — só levam
  livros, deixam o resto), seguir as pegadas de cinza até o arquivo
  desabado (seguir/arredores).
- **Consequências reais**:
  - com `motivoDoBando` descoberto, **convencer** Brasão vira caminho
    mecânico (negociação com o que o motor sustenta) e **cercar com os
    carroceiros** vira aliado chamável no confronto (campo `aliado` do
    sistema de atores, molde do livro-do-sal) — sem descobrir o motivo, os
    carroceiros não se juntam e a negociação não tem matéria;
  - sem identificar, resta o confronto direto no arquivo.
- O desfecho (`destinoDoBando`) segue com as opções atuais.

## Fora de escopo (os dois contratos)

- id, título, rank, nível, `final_enemy`/`final_enemy_stats`, recompensas e
  tema intactos; beats só ganham os trechos que a mecânica exige.
- Duração de contrato curto mantida (10–14 turnos): aprofundar, não
  esticar.

---

# Implementação (conta 3): diagnóstico, mecânica final, aceite e checkpoints

## Diagnóstico (código lido em `caju/contratos-lote2`, base `fb3bfb7` + doc `d198b87`)

Os dois contratos são `MissionScript` em `app/contratos.py` com `markers` `[narrativo, inimigo, final]` e
`ambiente`, **sem** `atores`/`pontos`. Esta branch não tem o Lote 1 (#335): o padrão foi lido na branch
`caju/contratos-lote1` e repetido; os blocos tocados aqui (NINHO, ESTRADA) não cruzam os do Lote 1.

O que o motor já sustenta e foi usado sem mudança: ator com pistas (método, CD, peso),
`pistasParaIdentificar`/`marcoAoIdentificar`, `marco_bloqueado`, `sincronizar`, percepção passiva com luz
(penumbra −5), `surpresa`, `_cd_pista` (alerta +2), `reagir` por perfil, fuga com rastro, `pontos`.

Três lacunas do motor para o desenho (por isso há código de motor neste lote, genérico e dirigido por dado):

1. **Superação pelo segredo.** Hoje convencer o chefe é sempre "só o 20 natural" (`app/engine/chefe.py`,
   pedido do Erick 15/12). Isso vale igual com ou sem o segredo: "acalmar com o ritmo" e "convencer com o
   motivo" não seriam caminho mecânico, e "sem o segredo a rota não existe" não teria efeito.
2. **Aliado do herói chamável.** O campo `aliado` do ator (molde livro-do-sal) é o **comparsa do NPC**, que
   entra em `inimigos` contra o herói. Não serve para os carroceiros. O lado do herói é `world["aliados"]`
   (o mesmo do Eco Invocado), que age antes dos inimigos em `_allies_act`; não havia jeito de uma missão
   pôr alguém ali.
3. **Pista de testemunha.** A pista de conversa mora no ator em cena (o Brasão). Interrogar um carroceiro
   seria "conversar com o Brasão": a nota do perfil iria ao narrador, a suspeita do Brasão subiria e
   intimidar o carroceiro com prova viraria ameaça ao Brasão. (O Lote 1 esbarrou nisso com a Dalva e trocou
   o método; aqui o desenho pede o carroceiro, então o motor ganha o campo.)

## Peças novas do motor (declaradas; nenhum comportamento antigo muda sem o campo novo)

- `superacao` no ator (`{"pericias", "cd", "linha"}`): com o ator **revelado** (segredo descoberto), o teste
  social de uma dessas perícias contra o chefe, cara a cara ou negociando na luta, vale contra a CD
  declarada em vez de só o 20 natural. Sem o segredo, a regra universal do 20 natural segue intacta.
  Superado fora da luta continua "convencido" (−25% de XP, `app/progressao.py`); na luta, "negociado".
- `aliadoDoHeroi` no ator (`{"nome", "chamado" (regex), "ataque", "dado", "danoMod", "tipoDano",
  "rodadas", "chega", "recusa", "espera"}`): pedir ajuda a eles **na luta** e com o ator revelado põe o aliado
  em `world["aliados"]` e encurrala o chefe (sem fuga). Sem o segredo, eles recusam; fora da luta, esperam
  o sinal.
- `testemunha` na pista (`{"nome", "chave"}`): a pista de conversa só sai falando com a testemunha (a
  chave no texto), não suspeita o ator, não manda ao narrador a conversa do ator e não conta como ameaça.

## Divergências declaradas do desenho

- Desenho: "campo `aliado` do sistema de atores, molde do livro-do-sal". Esse campo é o comparsa do NPC
  (lado inimigo); os carroceiros usam o campo novo `aliadoDoHeroi` (lado do herói). Ver lacuna 2.
- Desenho: "sem o ritmo, essa rota não existe". A rota mecânica (CD) só existe com o segredo; a regra
  universal do 20 natural para qualquer chefe continua valendo (não é deste lote mexer nela).
- Código de motor num lote de conteúdo: três campos novos, genéricos, cobertos por teste próprio.

## Checkpoints

- [x] 0. Desenho lido; motor lido (npcs, chefe, combate_vivo, acao_testes, acao_inimigos, fontes); lacunas
  e desvios registrados acima.
- [x] 1. Motor: `superacao`, `aliadoDoHeroi`, `testemunha` + testes (commit `ab8bc5b`; testes no commit da Estrada,
  porque usam o contrato como cenário — ver "Resultado" abaixo).
- [~] 2. ~~Ninho Raso~~ — **TRANSFERIDO para a Sasa** (redivisão de 20/12 23:46). Nada do ninho entrou nesta branch:
  nem `app/contratos.py`, nem teste.
- [x] 3. Estrada de Brasa: ator, pistas (com testemunha), pontos, superação, aliado, beats + testes.
- [x] 4. Verificação: focados + vizinhança, `ruff check app`, catraca (resultados abaixo).
- [ ] 5. Push e PR — com o Caju.

---

## REDIVISÃO DA MESA (20/12 23:46) — nota do coordenador

Colisão de frente detectada pela mesa: o Lote A (horto, feira, ninho-raso)
foi passado pra Sasa às 22:42 (horto dela no PR #334; ninho-raso em
andamento com ela). Decisões:

- **contrato-ninho-raso SAI deste lote** — é da Sasa. O checkpoint 2 abaixo
  fica cancelado nesta branch; nada de conteúdo do ninho entra aqui.
- **Este lote 2 = peças de motor + contrato-estrada-de-brasa.** As três
  peças (`superacao`, `aliadoDoHeroi`, `testemunha`) continuam: a Estrada
  usa as três (convencer com o motivo, carroceiros aliados, depoimento do
  carroceiro como testemunha) e os rascunhos do Astra
  (`~/workspace/proactivity/reauditoria-chatgpt-20-12/missao2-rascunhos-contratos.md`,
  seção 01) confirmam o desenho.
- O PR #335 (lote 1) fica como está; a mesa compara os hortos (#334 × #335).
- Na sequência desta frente, um PR por contrato: masmorra-do-contrapeso e
  pedágio-da-vila-seca (rank C), pelos rascunhos do Astra (seções 02 e 03).
- Base final antes do push: main `0d877695` (a reconciliação é do Caju).

---

## Resultado (conta 3, após a redivisão)

### Peças do motor (commit `ab8bc5b`)

- `superacao` (ator) — `app/engine/chefe.py`: `superacao_pelo_segredo`, `intencao_contra`, `ajustar_negociacao(…,
  world)`. Com o ator revelado e a perícia declarada, o teste contra o chefe vale a CD (fora da luta: `cdSegredo` no
  intent, CD vinda de `npcs.contexto_do_teste`; na luta: a linha da negociação troca para a CD). `convenceu` aceita
  `peloSegredo`. Sem o campo ou sem o segredo, o 20 natural segue.
- `aliadoDoHeroi` (ator) — `npcs.chamar_aliado_do_heroi`, chamado no fim de `depois_da_acao`. Regex `chamado` no
  texto: sem o segredo → linha `recusa`; fora da luta → `espera`; na luta → aliado em `world["aliados"]` (age em
  `_allies_act`, com `icone`), ator `encurralado` (a reação `fugir` vira luta). Uma vez só.
- `testemunha` (pista) — `npcs._da_testemunha`, `fala_com_testemunha`. A pista de conversa só sai com a chave da
  testemunha no texto; o contexto leva `testemunha` e `_metodo_investigar` retorna antes da suspeita/conversa do
  ator; intimidar a testemunha não é ameaça ao ator; falar de novo com ela depois da pista não vira conversa com o
  ator; `chefe.tentativa` ignora a ação que fala com a testemunha, mesmo citando o chefe.
- **Apoio (declarado, pequeno):** `_nome_secreto` — nome real igual ao público não é termo secreto (o Brasão é
  conhecido pelo nome; o segredo é o motivo). Conferido: nenhum dos 99 atores existentes tem nome real igual ao
  público, então nada muda neles. E o campo opcional `revelacao` (linha 🧩 do ator), porque "Brasão é Brasão" não
  diz nada.

### Estrada de Brasa (`app/contratos.py`, `ESTRADA`)

- Ator `brasao` (perfil contrabandista, coragem 3, hostilidade 2, percepção 3), nome público = real; segredo: o bando
  passa fome e troca livros por comida (termo secreto `livros por comida`). Locais `carroca/estrada/cinza/arquivo`:
  o bando vigia a estrada (beat 2 ganhou o gancho), então ele está em cena desde a primeira carroça.
- Pistas (limiar 3; nenhuma sozinha prova): `depoimento` (conversar, CD 13, peso 2, **testemunha** o carroceiro),
  `volumes` (investigar, CD 12, peso 2), `pegadas` (arredores, CD 12, peso 1). Qualquer par fecha o motivo e o motor
  marca `motivoDoBando`. Três `pontos` no Diário, um por pista.
- `superacao`: Persuasão CD 14 com o motivo. `aliadoDoHeroi`: Carroceiros da estrada (🛞, ataque +4, d6+1
  contundente, 3 rodadas). Fuga: pelo campo de cinza até o arquivo, com rastro; o cerco tira a fuga.
- Beats: 2 ganha a vigia; 3 diz que o motivo é do motor e que o depoimento sozinho é suspeita; 4 perde o parêntese
  que entregava o segredo ao narrador e ganha as condições (motivo → convencer/cercar; sem motivo, confronto; fuga).
  id, título, rank, nível, inimigo, stats, marcos, duração e o beat do desfecho intactos.
- Vigia/distração separada (Astra): **não entrou** — o Brasão já é o vigia em cena (distrair/esgueirar valem contra
  ele pelo motor de sempre); um segundo ator forçaria o desenho.

### Testes — `tests/test_contratos_lote2.py` (24)

Identidade do contrato; segredo é o motivo (não vaza, nome não é segredo, roteiro não entrega antes do desfecho);
narrador não marca sem pistas (nem com teste vencido; a pista que entrega o motivo revela); testemunha (só suspeita, não alerta o Brasão, só com a chave, perguntar sobre o chefe
não é tentativa, ouvida de novo, intimidar não ameaça); acúmulo (duas evidências, rota sem conversa, pista repetida
não soma); superação (sem motivo só 20 natural, com motivo vale a CD, falhar a CD puxa a luta, só as perícias
declaradas, negociação na luta, sem o campo nada muda — livro-do-sal); aliado (recusa sem motivo, espera fora da
luta, entra e encurrala, pelo turno real, cerco tira a fuga e sem cerco ele foge com rastro, sem o campo nada muda).

### Verificação

- Focados: `tests/test_contratos_lote2.py` 24 passed.
- Vizinhança (38 arquivos: engine, npcs/furtividade, chefe cara a cara, combate, contratos/guilda, missões,
  catálogo, pontos, progressão, marco/objetivo/observar…): **3632 passed, 22 skipped, 1 failed** — a falha é só
  `test_carga.py::test_cem_jogadores_simultaneos`, ambiental (ver abaixo).
- `ruff check app` limpo; `python scripts/catraca.py` exit 0 (55 funções acima de 12, mypy no motor 0), teto
  (`docs/catraca.json`) intocado.

### Desvios e resíduos

- Testes das peças de motor estão no commit do conteúdo (usam a Estrada como cenário); as peças "sem o campo nada
  muda" usam o livro-do-sal.
- "Pergunto ao carroceiro…" é conversa sem risco no motor (sem teste); "interrogo" (o verbo do beat) rola o teste.
- O beat do desfecho (mantido) oferece "trabalho por comida" como opção — dica leve do motivo no fim do roteiro.
- **Testes antigos com cenário trocado (não enfraquecidos):** `tests/test_marco_acao_rapida.py` (3 testes) e
  `tests/test_objetivo_pela_pista.py` (helper `_estrada`) usavam a Estrada como exemplo de contrato **sem ator** para
  a regra genérica do marco narrativo comum. Com o Brasão, `motivoDoBando` passou a ser marco ligado à identidade
  (`marco_bloqueado` + a válvula de insistência de NPC com segredo, `app/story._insistencia_do_narrador`, a mesma do
  SAL, da Urna e da Feira). O cenário virou explicitamente "a Estrada sem ator" (`segredos.atores = []`); nenhuma
  asserção mudou. O comportamento novo da Estrada real tem teste próprio no lote 2.
- Pela mesma válvula, o narrador que insiste em `motivoDoBando` num segundo turno é aceito (revela o Brasão). É a
  regra geral de NPC com segredo do jogo, não deste lote; fica registrado para o Caju.
- `tests/test_carga.py::test_cem_jogadores_simultaneos` falha nesta máquina (p95 ≈ 48 s > 30 s) — **igual na base
  `43d50c0`** (p95 ≈ 52 s, conferido num worktree temporário): ambiental, não desta frente.
- `docs/mapa-do-que-falta.md` não tem item dos contratos escritos: nada a marcar.

### Commits

- `ab8bc5b` feat(motor): superacao, aliadoDoHeroi e testemunha para os contratos do lote 2
- `58a7ee8` feat(contratos): Estrada de Brasa com motivo, testemunha, superação e carroceiros
- `36ff649` test: regra do marco narrativo comum usa a Estrada sem ator
- `a2bce16` test(contratos): na Estrada com ator, o narrador não fecha o motivo; a pista que o entrega revela
- `684aad2` Merge `origin/main` (`0d87769`: #332 Farol, #326 importador, #329 modo único)

### Checkpoint — merge da main (2026-12-21)

- Sem conflito textual. Só `app/engine/resolve.py` foi mexido pelos dois lados e o git mesclou sozinho: hunks
  independentes (main: imports sem `implacavel`/`xp_da_missao` + `golpeiam_o_caido`; lote: `chefe.intencao_contra`).
  O lote não usa nenhum símbolo que o #329 removeu.
- Pós-merge: `test_contratos_lote2` + vizinhança (chefe, combate, npcs/furtividade, farol, modo único, vida presa,
  contratos, marco/pista) 338 verdes; suíte completa 3700 passed / 22 skipped, sem o `test_carga` (flake ambiental:
  p95 ≈ 58 s, igual à base). `ruff check app` limpo; catraca exit 0 (55 acima de 12, mypy 0), teto não mexido.
- Próximo passo: push e PR (com o Caju).
