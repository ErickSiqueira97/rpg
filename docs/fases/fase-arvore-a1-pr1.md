# Árvore de Habilidades — Lote A1, PR1: dados + migração

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr1-dados-migracao`, base `main`
`2a14344`. Conta 3. Brief: `~/workspace/proactivity/arvore-habilidades-17-12/brief-lote-a1.md` (+ `fase-a-mapa-181.json`,
`economia-e-balanceamento.md`).

Escopo do PR (só isto): tabela de nós gerada do catálogo real, flag, migração pura com relatório e testes. **Nada é
chamado pelo jogo neste PR**: com a flag desligada (o padrão), o comportamento é o de hoje, byte a byte.

Arquivos: `app/arvore.py` (novo), `app/arvore_nos.json` (novo, gerado), `scripts/gerar_arvore.py` (novo),
`tests/test_arvore.py` (novo), este documento. Leitura (sem mudança): `app/techniques.py`, `app/tecnicas_m3.py`,
`app/catalog.py` (`VIAS`), `app/guilda.py` (`RANKS`, `estado`), `app/engine/sheet.py` (`circle_max`).

## Plano

1. [x] Doc da fase (este arquivo) — commit `00dfed5`.
2. [x] Gerador da tabela (`app/arvore.py::gerar_tabela` + `scripts/gerar_arvore.py`) e `app/arvore_nos.json` (209 nós,
   73 aberturas de galho, caminho mais longo: 4 passos; 61 KB, só servidor, fora da primeira tela) — `239fbac`.
3. [x] Flag `FEATURE_ARVORE` (`app/arvore.py::arvore_ligada`) — `239fbac`.
4. [x] Migração pura: pontos retroativos, herança + caminho, teto, suspensão, conversão em Runas, herói novo,
   relatório — `239fbac`, `6b27b32`.
5. [x] Testes do recorte do PR1 (brief §7) + regressão (técnicas/deck/hub) + `ruff check app` + `scripts/catraca.py` — `6b27b32`.
6. [x] Checkpoint final (placar, o que falta, divergências).

## Contagem do catálogo (reconferida na base `2a14344`)

- **209 técnicas** (o mapa de 17/12 tinha 181). **28 novas**, **nenhuma removida/renomeada**: o remapeamento não tem
  "técnica sem nó" hoje. Novas: `aura_pulso_acelerado`, `culinaria_fumaca_panela`, `engenho_descarga_linha`,
  `fe_guardas_lume`, `folego_passo_piscante`, `grimorio_areia_relogio`, `rancor_praga_rogada`, `sangue_servo_osso`,
  `trans_mato_cerrado` e 19 `magia_*` (lotes SRD M4: `circulo_cinza`, `colherada_roda`, `corpo_nevoa`, `desfazer_no`,
  `espiral_prende`, `fio_esperanca`, `forro_isolante`, `marca_armada`, `matilha_chamada`, `nevasca_curta`,
  `nuvem_raios`, `olho_distante`, `palavra_engolida`, `parede_vento`, `pavor_sangue`, `pedra_esconde`, `pes_agua`,
  `sol_bolso`, `sopro_volta`).
- No mapa de 17/12 o galho é **exatamente** o `modo` da técnica (conferido nas 181: 7 pares galho×modo, sem exceção). O
  gerador deriva o galho do `modo`, com os nomes da Fase A (Golpe, Devastação, Domínio, Guarda, Restauração, Ofício,
  Reflexo).

## Decisões fechadas do Erick (registradas, não reabrir)

- **Loadout: nenhum.** O deck como regra de preparação morre no lote; vale tudo que está aceso, o limitador é o PE.
  Neste PR o deck e o motor **não são tocados** — a troca do motor é o PR seguinte.
- **Dip entre Vias:** só depois do 1º Mestre da própria Via, e nunca mais fundo fora do que dentro. Registrado como
  constante em `app/arvore.py` (`REGRA_DIP`); a aplicação na ação de aprender é do PR seguinte.
- **Teto de herança = max(PR + 11, 14)** nós de herança (prevalece sobre o "+8" do brief); o excedente vira
  pergaminho. Nada some.
- **Herói novo:** Árvore apagada + os pontos do nível 1 para escolher (sem kit automático aceso).
  `arvore_nova()` → `nos: {}`; `saldo()` = 1 no nível 1.

## O que entrou

- `app/arvore.py` — tabela (`gerar_tabela`, `tabela`, `nos`, `caminho_ate`), flag (`arvore_ligada`), pontos
  (`pontos_totais`, `pontos_retroativos`, `saldo`, `teto_heranca`), estado (`tem_arvore`, `arvore_nova`, `suspensao`,
  `utilizaveis`) e migração (`migrar`, `migrar_se_ligada`). Constantes: `PORTAO_ATRIBUTO`, `SUBIDAS_DE_RANK`,
  `VALOR_PERGAMINHO`, `REGRA_DIP`, `LOADOUT = None`.
- Na ficha, um bloco só: `sheet["arvore"] = {versao, nos: {id: {origem}}, gastos, pergaminhosGuardados, historico}`.
  `origem` ∈ `heranca` | `caminho` | `ponto` (o último é do PR seguinte). Os pontos **ganhos** não são gravados: são
  sempre `nível + subidas de rank`, então os retroativos já nascem inteiros e o herói novo tem 1. Saldo = ganhos −
  `gastos`, nunca negativo.
- `app/arvore_nos.json` — gerado. **Todo lote que mexer no catálogo precisa rodar `python scripts/gerar_arvore.py`**:
  `tests/test_arvore.py::test_tabela_versionada_e_a_que_o_gerador_produz_agora` falha de propósito se esquecer.
- `migrar(sheet, satchel)` é pura (não muda a entrada; devolve `{sheet, satchel, relatorio}`), idempotente (ficha já
  migrada volta igual, `jaMigrada: true`) e não apaga campo antigo (`deck`, `tecnicasAprendidas`,
  `tecnicasDescobertas`, `tecnicasConcedidas` ficam). Relatório por personagem: `pontosRetroativos`, `teto`,
  `nosDeHeranca`, `heranca`, `caminho`, `suspensas` (com motivo), `pergaminhos` (destino de cada um), `semNo` e
  `runas`, `desconhecidas`, `utilizaveisAntes`, `utilizaveisDepois`, `perdidas`.
- **Ninguém chama nada disso ainda.** Com a flag desligada, `migrar_se_ligada` devolve os mesmos objetos. Sem o bloco
  `arvore` na ficha, `utilizaveis()` é o `aprendidas()` de hoje (teste de compatibilidade de save).

## Simulação (fichas sintéticas, as 9 Vias × níveis 5/10/15/20 × plena/meia/marcial)

Herança mais caminho fica entre 8 e 21 nós; o teto mais baixo nesses perfis é 17 (nível 5 rank D). **Nenhum perfil
realista bate no teto**: o excedente só aparece em fichas forçadas (teste com todos os pergaminhos de C1 no nível 1,
ou concedidas de todas as Vias no nível 20). Não usei o banco de produção (o brief pedia só contagens; fica para a
mesa conferir antes de ligar, com o relatório).

## Leituras neutras (pendências não-bloqueantes e lacunas do brief) — a mesa confere

1. **Pré-requisito com vários candidatos ou camada vazia.** O brief diz "nó anterior do mesmo galho na camada abaixo"
   (no singular). Regra do gerador: a camada de baixo **mais próxima que tiver nó** no galho; nela, o da trilha da Via
   (`fonte="via"`) antes do de pergaminho; empate, a ordem do catálogo. Sem nó abaixo = abertura do galho (73 nós).
   Não reaproveitei os pré-requisitos escritos à mão do mapa de 17/12 (o mapa mora fora do repo e o gerador tem de
   ser repetível só com o catálogo).
2. **Portão de atributo em Qualquer Via e Energia.** Esses troncos não têm atributo próprio: o nó grava
   `via_do_heroi` (Qualquer Via: o atributo da Via do herói) e `sem_via` (Energia: `atributo_sem_via`, como hoje).
3. **Camada que o nível libera = `circulo_maximo()` de hoje** (por reserva: plena/meia/pacto pelo nível, marcial no
   C1). §10.4 do brief segue aberta; não usei os tiers fixos 5/9/13/17.
4. **Herança não passa pelo portão de atributo.** Só a camada suspende. Se o portão de atributo valesse na herança,
   veterano com atributo baixo perderia técnica utilizável (fere a regra de ouro). O portão vale para aprender (PR
   seguinte).
5. **Caminho de herança acende, mas não vira técnica utilizável.** Os nós de caminho até uma herança ficam acesos
   (`origem: caminho`, grátis, abrem o pré-requisito), mas não entram em `utilizaveis()` — senão a migração daria
   técnica que o herói não tinha e o "mesmo conjunto utilizável" do brief §7 quebraria. Na simulação, 0 a 5 nós de
   caminho por herói. **Decisão para o PR seguinte/Erick:** caminho fica "aceso sem uso" ou o jogador pode gastar 1
   ponto para virar técnica? Mudar é uma linha (`USAVEIS`).
6. **Teto conta herança + caminho** (economia §5.2.3: "herança total = médios mapeados + caminho").
7. **Ordem de quem cabe no teto:** do círculo mais baixo para o mais alto; empate, a ordem do `aprendidas()` de hoje
   (trilha da Via, depois o aprendido no mundo, depois as concedidas). O brief diz "o jogador escolhe quais ficam" —
   isso é tela (PR seguinte); a função usa esta ordem como padrão.
8. **Destino do excedente:**
   - técnica de pergaminho → o item `Pergaminho: <nome>` vai para a mochila (`satchel["inventario"]`), o mesmo item
     que a Loja vende e que `estudar()` aceita;
   - técnica da trilha da Via → não existe item de pergaminho dela no catálogo (`app/items.py` só gera para
     `fonte="pergaminho"`, e `items.py` está fora deste PR): fica em `arvore.pergaminhosGuardados`. **Dependência:** o
     PR da ação de aprender precisa materializar esses pergaminhos (ou ler a lista);
   - técnica concedida (kit, recompensa, instrutor) → não gera pergaminho: continua utilizável pela fonte dela, como
     hoje (`destino: concedida`). Evita dar um pergaminho repetido de algo que o herói não perde.
9. **Técnica acima da camada.** O `aprendidas()` de hoje já filtra o círculo, então ela vem do que está guardado na
   ficha (`tecnicasAprendidas`, concedidas) e hoje **não** é utilizável. Nasce acesa (`heranca`) e suspensa; a
   suspensão é calculada na hora (`suspensao()`), então subir de nível des-suspende sozinho. Motivo: "Você já sabe,
   falta fôlego: destrava no nível N." Reserva que nunca alcança o círculo (marcial e C2+): "esta reserva não alcança
   este círculo". Técnica guardada de **outra Via** (sem ser concedida) não vira herança: hoje ela não vale, e a
   regra de dip é do PR seguinte; ela continua em `tecnicasAprendidas`.
10. **Técnica sem nó → Runas pelo valor do pergaminho do círculo = preço de hoje na Loja** (`app/shop.py`: C0–C1 =
    100, C2+ = 250; teste de paridade). Os preços novos da economia §3.4 (150/250/650/1.500) são recomendação, não o
    jogo de hoje. Com 100% de cobertura isso só acontece com tabela defasada. **As Runas não são creditadas pela
    função** (a carteira mora no banco, `app/carteira_store.py`): o relatório traz `runas` para quem aplicar creditar.
    Sem o respec parcial (lote próprio).
11. **Id desconhecido** (na ficha, mas fora do catálogo — o caso "Lança de Luz" do reteste): sem círculo não há
    valor de pergaminho para converter. Vai para `relatorio.desconhecidas` e fica na ficha; não inventei valor.
    **Pendência para a mesa** antes de ligar.
12. **Ponto na entrada da Guilda (§10.6):** não dá ponto no rank E (teto 25, como a economia §1.2). Herói sem rank
    conta como E.
13. **Respec (§10.8), provas e taxa de Mestre (§10.5), PE (§10.10–11):** fora; nada tocado.

## Divergências do brief / do pedido (nomear no corpo do PR)

- **Catálogo 209, não 181** (28 novas, nenhuma sumiu). A tabela nasce do catálogo, não do `fase-a-mapa-181.json`
  (o brief §3.1 pedia "do mapa atualizado"); os galhos batem 1:1 com o mapa, os pré-requisitos seguem a regra geral
  (leitura 1).
- **Dados em `app/arvore_nos.json`, não em `data/`**: `data/*` é ignorado pelo git (pasta do banco local) e só entra
  com exceção no `.gitignore`, que está fora da lista deste PR. `app/` vai inteiro para a imagem (`COPY app ./app`).
- **Flag sem campo no `Settings`.** O padrão do projeto é um campo em `app/config.py` (`feature_oficina` ←
  `FEATURE_OFICINA`), fora da lista deste PR. `arvore_ligada(settings)` já lê `settings.feature_arvore` quando
  existir e, sem ele, a variável `FEATURE_ARVORE` com a mesma regra de `_bool`. **Dependência:** o PR que ligar a
  Árvore nas rotas acrescenta `feature_arvore: bool = False` / `FEATURE_ARVORE` em `app/config.py`.
- **Ranking de Poder não foi tocado.** O Poder conta técnicas em `app/guilda.py::_pontos_ficha` pelo `aprendidas()`
  (o ranking em `app/rankings.py` só lê `avaliar`). Módulo fora deste PR. **Dependência explícita:** quando o PR
  seguinte fizer `aprendidas()` derivar da Árvore (via `arvore.utilizaveis`), a herança entra no Poder sozinha; os
  nós de `caminho` não contam (leitura 5) — se o Erick quiser contá-los, é em `_pontos_ficha`.
- **Catraca:** passa (código 0, 54 funções acima de 12, nenhuma nova). Ela avisa "1 item melhorou"
  (`app/engine/npcs.py::depois_da_acao`, que já está abaixo de 12 na main): não é deste PR e não gravei
  `docs/catraca.json` (fora da lista).
- `docs/mapa-do-que-falta.md` não tem item da Árvore: nada a marcar.

## Placar (21/12, base `2a14344`)

- `tests/test_arvore.py`: **36/36** verdes (gerador, cobertura 209/209, pré-requisitos, portões, flag, compatibilidade
  de save, pontos 15/A = 19 e 20/S = 25, herói novo, paridade do utilizável, teto nos dois lados do max, Wendel-like,
  Tizatto-like, suspensão e des-suspensão, sem Via/reserva, Energia, sem nó → Runas, preço da Loja, id desconhecido).
- Regressão de técnicas/deck/hub/poderes/guilda/rankings (23 arquivos): **280/280** verdes.
- Testes que varrem o repo (termos proibidos, SRD, segurança, fontes, peso do front, design, pausa): **46/46**.
- `ruff check app` (0.16.9): limpo. `python scripts/catraca.py`: código 0.
- `TMPDIR=~/workspace/orquestracao-claude/tmp-testes`, venv `~/workspace/orquestracao-claude/venv-verif`.

## O que falta (PRs seguintes do lote, fora deste)

- Ligar: campo `feature_arvore` no `Settings`; `aprendidas()` passar a usar `arvore.utilizaveis` com a flag ligada;
  motor sem deck (Loadout nenhum); ação de aprender (ponto → caminho → atributo permanente → camada → Mestre/dip);
  taxa de Mestre; tela da Árvore; materializar `pergaminhosGuardados`; creditar as Runas do relatório; rodar a
  migração com relatório conferido antes de abrir.
- Decidir: leitura 5 (caminho utilizável?) e leitura 11 (id desconhecido).

