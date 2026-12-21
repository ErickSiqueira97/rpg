# Contrato rank C — Pedágio da Vila Seca: desenho da mecânica

> Frente da onda das missões, sequência pós-lote 2 (ordem da mesa, 20/12
> 23:46): um PR por contrato, pelos rascunhos do Astra
> (`~/workspace/proactivity/reauditoria-chatgpt-20-12/missao2-rascunhos-contratos.md`,
> seção 03). Desenho do coordenador (Caju) a partir de `app/contratos.py`
> (main `0d87769`) e dos sistemas atuais. A sessão implementa; desvio se
> declara no PR.

## `contrato-pedagio-da-vila-seca` (C, nv 6) — INVESTIGAÇÃO + INFILTRAÇÃO (testemunha comprometida)

**Mecânica declarada: investigação com ator e pistas (Rosália, a
testemunha comprometida) + marco novo `paiLocalizado` com infiltração no
casarão.**

Estado atual: marcos `[ferroRastreado (narrativo), braulioSuperado
(inimigo), destinoDoPedagio (final)]`, sem atores/pontos. Os beats já
escrevem tudo ("ler os recibos que ele assina ou descobrir por que
Rosália trabalha para ele às escondidas, com o pai preso no porão do
casarão"; "deixado sem capangas, se a vila parar de pagar") — hoje é
narração; vira sistema:

- **Ator `rosalia`**: identidade pública = escriturária da vila que
  acompanha o herói; segredo em duas camadas — (1) ela trabalha pro
  Bráulio às escondidas; (2) ela é COAGIDA: o pai está preso no porão do
  casarão. Pistas (3–5, métodos variados): os recibos que ela guarda
  (investigar), os mastins de ferro que abanam o rabo pra ela (observar),
  o destino das carroças de ferro (seguir/arredores), o comportamento
  dela ao falar do casarão (conversar/intuição).
- **Suspeita incompleta (a nuance do Astra, mecânica)**: as pistas têm
  que distinguir as camadas — peso parcial revela a COLABORAÇÃO (ela
  trabalha pra ele) e levanta a suspeita errada; a COERÇÃO (o pai preso)
  só se prova com a pista certa ou com o marco do porão. Como modelar
  com o que o motor tem (pesos/`pistasParaIdentificar`, pontos com
  `alimenta` distinto, estado da atriz) é decisão da sessão — mas o
  efeito tem que existir no estado, não só no texto: confrontar Rosália
  só com a colaboração ≠ confrontar sabendo da coerção.
- **Marco novo `paiLocalizado`** (entre `ferroRastreado` e
  `braulioSuperado`): achar o porão do casarão — acesso pelos fundos
  (furtividade contra a percepção dos guardas/mastins), interrogatório
  ou distração. Localizar o pai confirma a coerção e muda o tabuleiro:
  Rosália vira aliada de fato (informação/ajuda que o motor sustente:
  no mínimo o estado dela e o que ela entrega ao herói) e o confronto
  com Bráulio ganha a rota "desafiado diante da vila" / "sem capangas"
  com matéria mecânica (a vila para de pagar = consequência registrada
  no estado, não só narrada).
- **Bráulio** pode ganhar ator guarda no casarão se a infiltração pedir
  (percepção pro acesso pelos fundos); o confronto final segue
  `braulioSuperado` como está.
- O desfecho (`destinoDoPedagio`) segue com as opções atuais.

**Fora desta v1 (dependências futuras do Astra):** estado persistente
de refém/resgate, mobilização coletiva como sistema e consequências
econômicas persistentes pra vila — a v1 usa os sistemas de
ator/pista/furtividade que já existem, como o Astra recomenda ("maior
potencial usando principalmente sistemas já disponíveis").

## Fora de escopo
- id, título, rank, nível, `final_enemy`/`final_enemy_stats`,
  recompensas-base e tema intactos. Mudança estrutural declarada: o
  marco novo `paiLocalizado`.
- A peça `testemunha` é do PR #337 (ainda não está na main): NÃO
  duplicar. Se a modelagem da Rosália provar que precisa dela, declare
  a dependência no doc e modele com o que a main tem.
- Duração de contrato (12–15 turnos) mantida: aprofundar, não esticar.

---

# Implementação (conta 3) — diagnóstico, modelagem, aceite e checkpoints

## Diagnóstico (código lido em `caju/contratos-pedagio`, base main `0d87769`)

`PEDAGIO` em `app/contratos.py` tem `markers` `[ferroRastreado (narrativo), braulioSuperado (inimigo),
destinoDoPedagio (final)]`, `ambiente` claro/parcial e **nada mais**: sem `atores`, `pontos`, `marcos_extras`.
O beat 3 entrega de graça ao narrador o segredo inteiro ("por que Rosália trabalha para ele às escondidas, com
o pai preso no porão do casarão") e o beat 4 narra as rotas ("desafiado diante da vila", "sem capangas").

O que a main sustenta e será usado sem campo novo (`app/engine/npcs.py`): `atores` + `pistas` (método, CD,
peso) + `pistasParaIdentificar` + `marcoAoIdentificar` (o motor marca), `marco_bloqueado`, percepção passiva
contra `seguir`/`furtivo`/`distrair`, `_cd_pista` (+2 em alerta), `reagir` por perfil (civil foge com rota e
rastro; guarda sobe a alerta/hostil), `aliado` do ator (entra na luta quando ele fica hostil), `sincronizar`
(o inimigo ligado ao ator caiu → identidade revelada à força), `pontos` (`app/pontos.py`).

**O que a main NÃO tem e o desenho pede:** o segredo em duas camadas. Um ator tem UMA identidade e UM
`marcoAoIdentificar`; acusar com prova é sempre "ameaça" (civil foge). Não há como "confrontar sabendo da
coerção" dar resultado diferente de "confrontar só com a colaboração", nem ator que vire aliado por
informação, nem consequência registrada da vila parar de pagar.

Peças dos PRs abertos, conferidas para não duplicar:
- `#337 testemunha` = pista de conversa vinda de outra pessoa. Não serve: a pista aqui é da própria Rosália.
- `#337 aliadoDoHeroi` = quem entra na LUTA ao lado do herói, chamado no combate. Não serve: Rosália não luta;
  ela vira aliada por informação (o que ela entrega) e mobiliza a vila (consequência no estado).
- `#337 superacao` / `#340 travessia` / `#340 preparo`: não usados. A furtividade do porão usa o `seguir`
  da main (o seguir já é teste furtivo contra a passiva do ator e libera a pista dele).

Logo, **sem dependência** de #337/#340. Peça nova, pequena e genérica (dirigida por dado, sem o campo nada
muda): **`coacao` no ator** (seção abaixo).

## Mecânica implementada

### Camada 1 — a colaboração (ator `rosalia`, marco `ferroRastreado`)
- Ator `rosalia`, perfil `civil` (foge da ameaça, pede ajuda), `nomePublico` "Rosália, a escriturária",
  `nomeReal` "Rosália Tento, informante às escondidas". Acompanha o herói pela vila e pela cancela.
  Foge "pela ponte, para dentro do casarão de Bráulio" (rota e rastro do motor).
- Pistas (CDs do rascunho do Astra), `pistasParaIdentificar = 3`, `marcoAoIdentificar = ferroRastreado`:
  `recibos` (investigar, CD 14, peso 2), `mastins` (observar, CD 12, peso 1), `carrocas` (arredores/
  Sobrevivência, CD 14, peso 1), `silencio` (conversar/Intuição, CD 13, peso 1), `noite` (seguir, CD 15,
  peso 1 — **a pista certa da coerção**).
- O peso das pistas revela **a colaboração** ("as pistas se encaixam: Rosália é a informante") e marca
  `ferroRastreado` — a **suspeita incompleta**: o estado diz que ela trabalha pro Bráulio, não por quê.

### Camada 2 — a coerção (campo novo `coacao` no ator)
`coacao = {marco, pistas, avisa, entrega, aliada, vila}`. **Coerção sabida** = o `marco` (`paiLocalizado`)
marcado OU uma das `pistas` dela (`noite`) revelada. O motor decide:
- **Confrontar só com a colaboração** (acusar/intimidar Rosália com prova, coerção NÃO sabida): a regra de
  sempre — ameaça, ela foge pela ponte para o casarão (rota + rastro), e o campo `avisa` põe o capataz do
  casarão **em alerta** (suspeita 6: percepção +5, investigar +2 de CD). A rota da pista `noite` se perde.
- **Confrontar sabendo da coerção** (falar, acusar ou intimidar Rosália, coerção sabida): ela não foge;
  vira **aliada** (`aliada`, estado normal, sem suspeita), confessa (o motor a revela e marca
  `ferroRastreado` se faltava) e **entrega** a pista `troca` do capataz (a hora em que os mastins comem nos
  fundos), que conta peso para o porão.
- **Achar o porão** (`paiLocalizado`) prova a coerção sozinho: Rosália vira aliada mesmo que tenha fugido
  (ela estava no casarão; volta para o lado do herói).
- **A vila para de pagar** (`vila`): aliada + `paiLocalizado` → `world["vilaParouDePagar"] = True` e o
  capataz perde o `aliado` (os capangas de Bráulio); se os capangas já estavam na luta, largam a cancela
  (`superado`, fora do combate).
- Aliada, Rosália não reage mais a violência nem a acusações (está do lado do herói).
- O narrador recebe a camada certa: com a colaboração descoberta e a coerção não, a nota diz que a coerção
  segue SEGREDO; aliada, diz o que ela faz; com a vila parada, que Bráulio está sem capangas.

### Marco novo `paiLocalizado` (ator `capataz`)
- Ator `capataz`, perfil `guarda` (hostilidade 4: sozinho no casarão, suspeita alta vira luta),
  `percepcao` 3 (com os mastins: passiva 13, 18 procurando), `nomePublico` "Capataz de chapéu de couro",
  `nomeReal` "o carcereiro do porão do casarão", `locais` casarão/fundos/porão/cozinha.
  `aliado` = `inimigoId` = "Capangas de Bráulio" (entram na luta quando ele fica hostil).
- Pistas, `pistasParaIdentificar = 3`, `marcoAoIdentificar = paiLocalizado`:
  `porao` (seguir, CD 14, peso 3 — **acesso pelos fundos sem ser visto**, sozinho localiza),
  `grade` (investigar, CD 15, peso 2), `bebida` (conversar/Persuasão — interrogatório —, CD 14, peso 2),
  `chave` (observar, CD 13, peso 1), `troca` (arredores, CD 13, peso 1 — a que Rosália aliada entrega).
- **Furtividade × percebido**: despercebido, seguir o capataz acha o porão de uma vez; `distrair` baixa a
  passiva dele em 5. Percebido, a suspeita sobe, ele vai conferir o barulho e fica alerta (seguir CD 18,
  investigar +2); hostil, chama os capangas para a luta. Vencer os capangas acha o porão à força
  (`sincronizar`).
- **O que muda no Bráulio**: atacar Bráulio com o capataz em cena faz o capataz ficar hostil e chamar os
  capangas para a luta do chefe; com a vila parada, ninguém vem (e quem estava sai). Ficha do chefe intacta.

### O resto
- Beats 2–4 reescritos sem entregar o segredo ao narrador (a investigação é do motor). Mapa ganha o nó
  `obj-paiLocalizado` (porão do casarão). `pontos` declarados (5 da Rosália, 4 do capataz).
- O desfecho (`destinoDoPedagio`) segue com as opções atuais do beat 5.

## Desvios e mudanças fora do contrato (declarados)
- Motor: campo novo `coacao` em `app/engine/npcs.py` (sem o campo, nenhum comportamento muda).
- `tests/test_contrato_pedagio.py` (teste de outro arquivo): os tipos de marco passam a
  `[narrativo, narrativo, inimigo, final]` e o mapa a 4 objetivos — consequência direta do marco novo
  declarado; nenhuma conferência retirada.
- `tests/test_guilda_contratos.py::test_contratos_passam_no_validador_e_tem_mapa`: `== 3` objetivos virou
  "um objetivo por marco, na ordem" (mais estrito). É a MESMA asserção que o #340 (Contrapeso) pôs ali; só o
  comentário difere → conflito trivial no merge do segundo PR (ficar com qualquer um dos dois comentários).
- "Desafiado diante da vila" segue narrado; a matéria mecânica da rota é "sem capangas"
  (`vilaParouDePagar`). Estado de refém/resgate, mobilização coletiva como sistema e economia persistente
  da vila ficam fora (dependências futuras do Astra).

## Aceite
1. Pistas da Rosália acumulam por peso até 3; só então o **motor** marca `ferroRastreado`; o narrador não
   marca antes (`marco_bloqueado`). Pista repetida não soma.
2. Suspeita incompleta: com a colaboração revelada e sem a coerção, acusar Rosália → ela foge para o casarão
   e o capataz fica alerta; com a coerção sabida (pista `noite`), acusar/conversar → aliada, entrega `troca`.
3. Porão: seguir o capataz despercebido marca `paiLocalizado` pelo motor; percebido → alerta (CD sobe),
   hostil chama os capangas; distrair baixa a passiva; interrogatório/investigação também chegam lá.
4. Pai localizado → Rosália aliada (mesmo fugida) e, aliada, a vila para de pagar: o capataz fica sem
   capangas; atacar Bráulio sem a vila parada traz os capangas, com a vila parada não.
5. Segredos fora do mundo público; id, título, rank, nível, chefe/ficha, recompensas e tema intactos.
6. `ruff check app` limpo; `scripts/catraca.py` exit 0 sem subir teto; novos + vizinhança verdes.

## Checkpoints
- [x] 0. Leitura (local.md, padrão, desenho, rascunho do Astra §03, npcs/missions, #335/#337/#340) e doc.
- [x] 1. Motor: campo `coacao` em `npcs.py` — commit `761d291` (ruff limpo, catraca 55, teto intocado).
- [x] 2. Contrato: atores, pistas, pontos, beats, mapa + ajustes declarados em `test_contrato_pedagio.py` e
  `test_guilda_contratos.py` (um objetivo por marco, na ordem — a mesma asserção do #340) — vizinhança
  imediata 177 passed.
- [x] 3. Testes `tests/test_contratos_pedagio.py` (20) — commit `4fd0486`. No mesmo commit, Rosália passa
  do perfil `civil` ao `contrabandista` (desvio abaixo).
- [x] 4. Verificação (conta 3, 21/12):
  - `tests/test_contratos_pedagio.py`: **20 passed**.
  - Vizinhança (42 arquivos: todos os que citam `app.contratos`/`npcs`/`PEDAGIO`, `test_guilda_*` com a
    jornada E→S, `test_contrato_pedagio` ponta a ponta, `test_missoes_*`, `test_conclusao_missoes`,
    `test_bestiario*`, `test_playtest_1512`, `test_progressao`, `test_rotina*`, `test_fase2_frente_b`,
    `test_mapa*`, `test_npcs_furtividade`, `test_pontos_de_interesse`): **893 passed**, `-n 8`.
  - `ruff check app`: limpo. `scripts/catraca.py`: exit 0 (55 funções acima de 12, mypy 0), teto intocado.
  - Suíte completa: fica com o CI. `docs/mapa-do-que-falta.md` não tem item deste retrofit (o contrato já
    está `[x]` no #242); nada a marcar.
- [x] 4b. CI vermelho no PR #347 (snapshot da base antiga `0d87769`, antes do #334–#337): `git merge
  origin/main` (`54be14e`) — commit `a7d1133`. Conflito único no docstring de `app/engine/npcs.py`, os dois
  blocos mantidos (campos do Lote 2 + `coacao`); `contratos.py` mesclou sozinho (Horto, Feira, Ninho, Estrada
  e Pedágio presentes). Verificação (conta 3, 21/12): focados (9 arquivos: Pedágio ×2, guilda, lotes 1/2,
  Horto, Ninho, chefe cara a cara, furtividade) **162 passed**; vizinhança (36 arquivos: sagas, grupo,
  conclusão/escolha final, rotina, pistas, desfecho, bug13/14) **742 passed**; `ruff check app` limpo;
  catraca exit 0 (55 acima de 12, mypy 0).
- [ ] 5. Push e PR — com o Caju.

### Desvios da implementação (além dos já declarados)
- **Perfil da Rosália = `contrabandista`** (o desenho não fixava; o plano acima dizia `civil`). O `civil` em
  evasivo sorteia entre fugir e pedir ajuda, e a fuga para o casarão é a consequência declarada do confronto
  sem a coerção. O contrabandista desconversa com meias-verdades (é o que ela faz) e, acusado, só foge.
  `percepcao` 1 (passiva 11): seguir Rosália vale a CD da pista (15).
- **Sabendo da coerção, a virada não depende da rolagem**: falar com ela (com teste ou sem, sucesso ou
  falha) já basta — a alavanca é a prova, não o carisma.
- **Atacar diante da Rosália** (não aliada) também a faz fugir para o casarão e avisar o capataz (é a regra
  de violência da main para quem está em cena); o aviso não é só da acusação.
- Ação social que cita "Bráulio"/"Pedágio" é tentativa de convencer o chefe (regra do #227 na main): acusar
  Rosália citando o nome dele puxa a luta com o Bráulio. Comportamento da main, não alterado.

### Como se joga (resumo)
1. Na vila, com Rosália: recibos (Investigação 14), mastins (Percepção 12), rastro das carroças
   (Sobrevivência 14), conversa sobre o casarão (Intuição 13). Peso 3 → o motor revela a colaboração e marca
   `ferroRastreado`. A suspeita é incompleta: o jogador sabe O QUE ela faz, não POR QUÊ.
2. A escolha do confronto: acusá-la só com isso → ela foge pela ponte e o casarão fica alerta (passiva do
   capataz 18, Investigação 17). Seguir Rosália à noite sem ser visto (CD 15) → a grade e a voz do pai: a
   coerção. Aí, falar com ela → aliada, confessa e entrega a hora em que os fundos ficam sem vigia.
3. No casarão: seguir o capataz sem ser visto (CD 14) acha o porão sozinho; distrair (−5), interrogar
   (Persuasão 14, peso 2), observar a chave (13) e examinar a grade (Investigação 15) somam. Percebido, ele
   fica alerta; hostil, chama os capangas (vencê-los acha o porão à força).
4. Porão achado → `paiLocalizado` → Rosália aliada (mesmo fugida) → a vila para de pagar: Bráulio luta sem
   capangas. Sem isso, atacar Bráulio com o capataz em cena traz os capangas para a luta.
