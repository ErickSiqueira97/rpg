# Contratos escritos — Lote 1 (rank E): desenho das mecânicas

> Frente da onda das missões (ordem do Erick, 20/12 21:27). Padrão:
> `~/workspace/proactivity/padrao-missoes-mecanica-20-12/padrao.md`.
> Desenho do coordenador (Caju) ANTES do código, a partir do código atual de
> `app/contratos.py` e do modelo `livro-do-sal` em `app/missions.py`.
> A sessão implementa; desvio deste desenho se declara no corpo do PR.

## Contrato 1 — `contrato-feira-horas-vagas` (E, nv 2) — ATORES/PISTAS

**Mecânica declarada: investigação com ator e pistas (sistema de
`app/engine/npcs.py`, modelo `livro-do-sal`).**

Estado atual: marcos `[destinatarioCerto (narrativo), ladraoSuperado
(inimigo), destinoDoRelogio (final)]`, sem `atores`/`pontos`. O beat 3 já
escreve a investigação ("duas pessoas dizem ser o destinatário... Descobrir
quem mente pede conversa, observação do lacre ou seguir um deles") — hoje é
só narração; vira sistema:

- **Ator `homem_luvas`**: nomePublico "Homem de luvas cinza"; identidade
  secreta: é o próprio Ladrão de Minutos disfarçado de destinatário
  (conhece o lacre porque vigiou a oficina de Teodoro); `inimigoId =
  ladrao_minutos`; segredo: o lacre que ele descreve tem um detalhe errado
  (ele viu o relógio de longe, nunca o lacre de perto); rota de fuga pela
  multidão da feira, com rastro; estado desconfiado/alerta conforme a
  suspeita sobe (campos do motor).
- **Pontos de pista** alimentando `destinatarioCerto` (3–5 pistas, métodos e
  CDs variados, no formato dos `pontos` do livro-do-sal):
  - examinar o **lacre** do relógio (investigar): a marca verdadeira de
    Teodoro, que o impostor descreve errado;
  - conversar com **Lina Corda** (conversar): prova de família que só a
    neta sabe (apelido/detalhe da oficina);
  - observar/seguir o **homem de luvas** (observar/seguir): ele olha demais
    pras saídas da feira e pro apito no bolso.
- **Consequência real da identificação**: com `destinatarioCerto` marcado, o
  confronto muda — o herói pode desmascará-lo diante dos feirantes (o beat 4
  já prevê esse desfecho) ou enfrentá-lo já sabendo quem é; sem identificar,
  o caminho é o confronto direto quando ele tenta tomar a encomenda. O
  desfecho (`destinoDoRelogio`) segue com as opções atuais.
- Ambiente atual já serve (`luz claro, cobertura parcial, ruido alto` — o
  ruído alto da feira conversa com seguir/observar na multidão).

## Contrato 2 — `contrato-horto-borrado` (E, nv 2) — FURTIVIDADE + PONTOS

**Mecânica declarada: furtividade (ambiente/estado furtivo do motor) +
pontos de investigação sobre a bica.**

Estado atual: marcos `[bicaAchada (narrativo), lebreSuperada (inimigo),
destinoDoNinho (final)]`, sem sistema. O beat 4 já escreve as rotas
("vencida, afugentada com água limpa ou atraída para longe com cor
fresca") — hoje é narração; vira estado:

- **Pontos de pista** alimentando `bicaAchada`: seguir as pegadas de tinta
  (arredores/investigar), examinar os canteiros roídos em faixa
  (investigar), conversar com Dalva Gamboge (conversar — ela sabe onde o
  cano passa). Achar a bica por pista destrava as rotas preparadas.
- **Furtividade até a bica**: o ambiente já tem `cobertura parcial`; os
  coelhos-de-tinta funcionam como vigias narrados pelo motor de furtividade
  — chegar à bica sem ser percebido destrava afugentar a Lebre com água
  limpa ou atraí-la com cor fresca (rotas do beat 4) como caminhos
  mecânicos (estado furtivo na chegada muda o encontro); percebido no
  caminho, o encontro é o confronto direto.
- O desfecho (`destinoDoNinho`) segue com as opções atuais.

Se a sessão provar no código que a furtividade não se aplica a esse
encontro sem forçar o motor, a alternativa declarada é **só pontos de
investigação com consequência** (identificar a rachadura por pista muda o
encontro: herói preparado fecha a bica antes/combate em vantagem) — nunca
voltar ao narrativo puro. A escolha final e o motivo vão neste doc e no PR.

## Fora de escopo (os dois contratos)

- id, título, rank, nível, `final_enemy`/`final_enemy_stats`, recompensas e
  tema intactos; beats só ganham os trechos que a mecânica exige.
- Duração de contrato curto mantida (8–12 turnos): a mecânica aprofunda os
  marcos que já existem, não adiciona ato novo.

---

# Implementação (conta 3) — diagnóstico, mecânica final, aceite e checkpoints

## Diagnóstico (código lido em `caju/contratos-lote1`, a partir de `fb3bfb7`)

Os dois contratos são `MissionScript` em `app/contratos.py` com `markers` `[narrativo, inimigo, final]`,
`ambiente` declarado e **nada mais**: sem `atores`, sem `pontos`, sem `marcos_extras`. O marco narrativo
(`destinatarioCerto` / `bicaAchada`) é marcado pelo narrador com qualquer teste vencido no turno; a
investigação dos beats 3–4 é texto. O que o motor sustenta hoje e foi usado (sem campo novo):

| Peça do motor | Onde | O que faz |
|---|---|---|
| `atores` + `pistas` (método, CD, peso) + `pistasParaIdentificar` + `marcoAoIdentificar` | `app/engine/npcs.py` | Teste com método casado libera a pista; peso acumulado revela a identidade e o **motor** marca o marco. |
| `marco_bloqueado` | `npcs.py` | O narrador não marca o marco ligado à identidade antes da revelação. |
| `sincronizar` | `npcs.py` | Chefe ligado ao ator caiu/rendeu: identidade revelada "à força" (só pelo confronto). |
| `percepcao_passiva` + `ambiente` + `furtivo` | `npcs.py` | Furtividade/seguir contra a percepção passiva do ator (luz, ruído, distância, distração, insistência). |
| `surpresa` | `npcs.py` | Escondido e não percebido: 1º ataque com vantagem (alvo surpreso); visto/alerta: nada. |
| `_cd_pista` | `npcs.py` | Ator em alerta protege a área: investigar/arredores +2 de CD. |
| `reagir` + perfil | `npcs.py` | Suspeita sobe → desconfiado/alerta/hostil (guarda) ou evasivo→fuga com rastro (contrabandista). |
| Acusar com prova | `_reacao_do_ator` | Acusação só vira ameaça se o herói já tem pista do ator. |
| `pontos` | `app/pontos.py` | Rótulos sem spoiler, rotas equivalentes e o rumo grátis quando trava. |
| Chefe cara a cara | `app/engine/chefe.py` | O chefe não se pula; passar escondido **não** vence o chefe; convencer só com 20 natural. |

Não existe no `MissionScript` campo de declaração de mecânica (o portão do importador é outra frente):
a declaração fica neste doc e na própria estrutura (`atores`/`pistas`/`pontos`), que o motor usa.

## Contrato 1 — Feira das Horas Vagas: ATORES/PISTAS (implementado)

- **Ator `homem_luvas`** (perfil `contrabandista`: finge normalidade, esconde, foge quando ameaçado),
  `nomePublico` "Homem de luvas cinza", `inimigoId = ladrao_minutos`, `locais` `barraca`/`feira`.
  Segredo: viu o relógio de longe na oficina, nunca o lacre de perto. Rota de fuga "pela multidão da
  feira, rumo ao Viaduto das Engrenagens" (`destinoFuga` = o nó do chefe no mapa), com rastro.
- **5 pistas**, `pistasParaIdentificar = 3`, `marcoAoIdentificar = destinatarioCerto`:
  `lacre` (investigar, CD 13, peso 2), `apelido` (conversar, CD 12, peso 1: Lina × homem de luvas),
  `saidas` (observar, CD 12, peso 1), `vigia` (arredores, CD 12, peso 1), `apito` (seguir, CD 13, peso 2).
- **4 pontos** declarados (lacre, a conversa frente a frente, o homem de luvas — observar ou seguir —, a
  barraca onde ele esperava), com rotas equivalentes `lacre`↔`apito`.
- **Como a identificação muda o confronto (motor, não texto):**
  - sem identificar, `destinatarioCerto` fica bloqueado para o narrador; o único jeito de avançar é o
    confronto direto (atacá-lo às cegas — ele vira hostil — e só a queda dele o revela);
  - com pista na mão, **desmascarar diante dos feirantes** (acusar) é ameaça concreta: ele foge pela
    multidão e deixa rastro até o Viaduto, onde fica encurralado;
  - identificado **seguindo-o escondido** (pista `apito`), o herói segue sem ser notado e o ataque sai
    com surpresa (vantagem, alvo surpreso).
- Ruído alto da feira (−2 na percepção passiva) ajuda a seguir/observar na multidão.

## Contrato 2 — Horto Borrado: FURTIVIDADE + PONTOS (implementado, sem a alternativa)

A furtividade **coube sem forçar o motor**: a Lebre é um ator vigia com percepção passiva, e o estado
furtivo na chegada muda o encontro pelas regras que já existem (`surpresa`, `_cd_pista`, `reagir`).

- **Ator `lebre`** (perfil `guarda`: investiga barulho, protege a área, ataca quando hostil),
  `nomePublico` "Coelha grande manchada", `percepcao` 3 (orelhas de lebre: passiva 13 no claro),
  `inimigoId = lebre_borrao`, `locais` `horto` (os coelhos vigiam o horto inteiro).
  Identidade: é a Lebre Borrão, que guarda a bica; segredo: a bica sai do cano rachado sob o canteiro velho.
- **4 pistas**, `pistasParaIdentificar = 3`, `marcoAoIdentificar = bicaAchada`:
  `pegadas` (arredores, CD 12, peso 1), `faixas` (investigar, CD 12, peso 1), `poca` (observar, CD 13,
  peso 1), `bica` (seguir, CD 13, peso 2 — segui-la sem ser vista até a bica).
- **3 pontos** declarados (pegadas, canteiros roídos, a coelha grande — observar ou seguir), com o rumo
  vindo de Dalva Gamboge.
- **Como a furtividade muda o encontro (motor):**
  - chegar à bica escondido (seguir/esgueirar com sucesso): ela não percebe nada e o 1º ataque sai com
    surpresa; **atraí-la com cor fresca** é o `distrair` do motor (−5 na percepção dela por 2 turnos);
  - percebido no caminho: a suspeita sobe, ela fica alerta (investigar/arredores +2 de CD, protege a
    bica) e, hostil, parte para o ataque — o confronto direto, sem vantagem.

### Divergência declarada (Horto)

O desenho pedia a pista "conversar com Dalva". No motor, a pista `conversar` mora no ator em cena (a
Lebre) e a nota de conversa do perfil faria o narrador "conversar" com a coelha. Dalva entra como
**origem do rumo** (`dica` dos pontos) e nos beats; a pista de método social foi trocada por `observar`
(a coelha bebendo da poça). Nenhum campo novo foi inventado.

### Testes de jornada (correção do plano: o harness NÃO mudou)

A sessão anterior previu aqui mudar `tests/test_guilda_jornada.py` (`NarradorDeContrato`/`_fala`), porque
o narrador roteirizado marca o marco de identificação direto e o jogador só "convence quem está aqui".
**Não foi preciso, e o arquivo não foi tocado.** O jornada e o ponta a ponta (que joga `CONTRATOS[0]` = Horto)
passam como estão. Diagnóstico instrumentado (script descartável, fora do commit):

- o `marco_bloqueado` recusa o marco do narrador como deve (`validate_narrator_patch`);
- quem libera é a válvula anti-loop do motor, que já existia (`_insistencia_do_narrador`, `app/story.py`):
  o narrador marcou `bicaAchada` na abertura (contagem 1) e de novo no turno 1 (contagem 2 =
  `INSISTENCIAS_PARA_ACEITAR`); o motor aceita e revela o ator (`revelarAtor`). Mesma coisa na Feira com
  `destinatarioCerto`.

Ou seja: o jornada continua cobrindo o balanceamento E→S, mas **não exercita** a mecânica nova; quem
a cobre é `tests/test_contratos_lote1.py`. Fica registrado para o Caju (fora do lote, motor): contra um
narrador que insiste, a trava do marco de identidade vale só uma recusa, e a abertura conta como
insistência. É desenho declarado do motor (relato do Wendel), vale para todos os atores do jogo
(livro-do-sal, grupos C6/C10 etc.) e não foi alterado aqui.

## Aceite

1. Feira: pistas acumulam por peso até 3; só então `destinatarioCerto` marca (pelo motor); o narrador não
   o marca antes. Sem identificar, atacar puxa o confronto e a queda revela. Acusar com pista o faz fugir
   com rastro para o Viaduto. Seguir escondido identifica e dá surpresa no ataque.
2. Horto: pistas acumulam até 3 e o motor marca `bicaAchada`. Chegar escondido dá surpresa no ataque à
   Lebre; ser percebido a deixa alerta/hostil (CD +2, ataque sem vantagem). Distrair com cor fresca baixa
   a percepção dela.
3. id, título, rank, nível, inimigo final e ficha, marcos, ambiente e recompensas intactos; contrato curto.
4. `ruff check app` limpo; catraca exit 0; focados + vizinhança verdes.

## Checkpoints

- [x] 0. Desenho do coordenador lido; motor lido (npcs, chefe, pontos, story, desfecho); doc completo.
- [x] 1. Feira: atores/pistas/pontos + beats; testes novos — commit `8a31641`
  (estado intermediário verificado isolado: 9 testes da Feira verdes, ruff limpo).
- [x] 2. Horto: ator vigia/pistas/pontos + beats; testes novos — commit `ac43019`.
- [x] 3. Verificação final (conta 3, 21/12). Harness de jornada **não** precisou mudar (ver seção acima).
  - `tests/test_contratos_lote1.py`: **16 passed** (1 de identidade parametrizado ×2, 8 da Feira, 6 do Horto).
  - Vizinhança (29 arquivos: `test_guilda_*`, `test_contrato_pedagio`, `test_conclusao_missoes`,
    `test_missoes_*`, `test_npcs_furtividade`, `test_pontos_de_interesse`, `test_bestiario`,
    `test_mapeamento_referencias`, `test_objetivo_pela_pista`, `test_marco_acao_rapida`,
    `test_fim_de_missao_desfecho`, `test_playtest_1512`, `test_progressao`, `test_rotina` e os demais que
    citam `app.contratos`): **534 passed** em 4m48s, `-n 8`.
  - `ruff check app`: limpo. `scripts/catraca.py`: exit 0 (55 funções acima de 12, mypy 0), teto intocado.
  - Suíte completa: fica com o CI.
- [ ] 4. Push e PR — com o Caju.

### Testes novos (`tests/test_contratos_lote1.py`)

| Teste | O que prova |
|---|---|
| `test_contrato_mantem_identidade_e_declara_a_mecanica[FEIRA/HORTO]` | rank/nível/marcos/chefe/duração intactos, `validar_roteiro` limpo, pistas com métodos distintos, todo ponto aponta pista existente e toda pista tem ponto |
| `test_feira_homem_de_luvas_esconde_o_ladrao` | chefe com nome público e inativo; ator só em cena na feira; segredo fora do mundo público |
| `test_feira_narrador_nao_marca_o_destinatario_sem_as_pistas` | `marco_bloqueado` recusa o marco do narrador |
| `test_feira_pistas_acumulam_ate_desmascarar` | lacre (peso 2) não basta; + apelido revela, renomeia o chefe e o **motor** marca |
| `test_feira_uma_pista_leve_nao_basta` | observar sozinho não identifica |
| `test_feira_sem_identificar_so_o_confronto_direto_avanca` | acusar sem prova não assusta; ataque sem vantagem; só a queda revela |
| `test_feira_desmascarado_diante_dos_feirantes_foge_para_o_viaduto` | acusar com prova → evasivo, foge com rastro; no Viaduto, encurralado, luta |
| `test_feira_seguir_escondido_identifica_e_da_a_surpresa` | seguir escondido revela (apito) e o 1º ataque sai com vantagem |
| `test_feira_seguir_usa_a_percepcao_dele_com_o_barulho_da_feira` | ruído alto −2 na passiva; CD de seguir é a da pista |
| `test_horto_coelha_vigia_o_horto_desde_a_entrada` | em cena desde o portão; passiva 13, 18 em alerta |
| `test_horto_narrador_nao_acha_a_bica_sem_as_pistas` | `marco_bloqueado` recusa `bicaAchada` |
| `test_horto_pistas_acumulam_ate_achar_a_bica` | pegadas + faixas + poça → motor marca e todos os pontos ficam achados |
| `test_horto_chegar_a_bica_escondido_da_a_surpresa` | seguir escondido acha a bica e dá ataque surpresa |
| `test_horto_percebido_no_caminho_ela_fica_alerta_e_ataca_sem_vantagem` | falha furtiva → vai conferir o barulho, encontra, alerta (+2 CD), hostil ataca, sem surpresa |
| `test_horto_atrair_com_cor_fresca_distrai_a_vigia` | enganação = `distrair`: −5 na passiva |

---

## Decisão da mesa (20/12, executada em 21/12)

A mesa comparou os dois Hortos (este PR × PR #334 da Sasa) e decidiu:
**fica o desenho da Sasa** (ninhada como ator vigia + Lebre como
aliada/chefe separada, 5 pistas, estados de chegada, correção das opções
do destinoDoNinho). O retrofit do `contrato-horto-borrado` foi REMOVIDO
deste PR (bloco do HORTO em `app/contratos.py` revertido ao estado da
main; testes do Horto fora de `tests/test_contratos_lote1.py`). **Este PR
segue só com a Feira das Horas Vagas** (atores/pistas), aprovada no
desenho e intacta. Branch atualizada contra a main `0d87769` no mesmo
passo (merge `9943af4`).
