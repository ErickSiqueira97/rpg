# Reaplicação do Lote M4 das magias do SRD 5.2.1 (origem: PR #283)

Documento da fase e fonte da verdade da frente. Quem continuar lê este arquivo e segue do checkpoint.

- **Branch:** `caju/srd-m4-reaplicacao`, criada da main `d0783e46` (#276).
- **A branch precisa de update posterior pelo Caju:** a main anda durante este trabalho (trem de merges). Nada aqui
  tenta acompanhar a main; push, PR e update são do Caju.

## Contexto

O PR #283 (36 arquivos, +1697/−70) leva as 39 magias de círculo 3 para o jogo: 9 técnicas na trilha do nível 5,
19 pergaminhos (4 só de cena), 3 magias ligadas a técnicas existentes e 5 juntadas a técnicas parecidas, mais a
Azagaia do Relâmpago. O conteúdo é íntegro; parou só pela base antiga (`5f14c302`).

**Base real do drift:** `5f14c302` já contém a Fase 2 (#287). O que a main ganhou depois dela são 8 commits
(#298 a #306 e #276), e só três arquivos do lote mudaram nesse intervalo: `acao_fontes.py` (cena de fuga),
`sheet.py` (teto do ASI) e `grupo_comum.py` (mesa de 8, `fugaHeroi`/`caca` em `VITAIS`, auxílio `fuga_ajuda`).

**Fonte dos desvios:** o texto do Doc aprovado do lote não está no repositório nem nos arquivos desta tarefa. Os
vereditos usam a descrição dos 7 desvios no prompt e em `resolve-prs/analise.md`, o SRD 5.2.1, os lotes M1 a M3 já
mergeados e as regras do motor.

## Plano por arquivo

| Área | Arquivos | Como |
| --- | --- | --- |
| Técnicas e motor novo | `app/tecnicas_m4.py`, `app/engine/magias_m4.py`, `app/techniques.py` | aplica limpo |
| Condições, reação e concentração | `condicoes.py`, `reacoes.py`, `concentracao.py` | aplica limpo |
| Ganchos do motor | `acao_*.py`, `magias_srd.py`, `magias_m3.py`, `maestria.py`, `fontes.py`, `itens_golpe.py`, `sheet.py`, `narrator.py` | aplica limpo; conferir `acao_fontes.py` e `sheet.py` |
| Grupo | `app/grupo_comum.py` | conflito em `VITAIS`: à mão, mantendo `fugaHeroi` e `caca` |
| Itens | `items.py`, `itens_srd_armas.py`, `equipment.py` | aplica limpo |
| Manifesto e front | `manifesto_tecnicas.py`, `manifesto.json`, `static/app.js`, `static/tecnicas.js` | aplica limpo; peso e paleta |
| Testes | `test_srd52_magias_m4.py` e os 4 ajustados | aplica limpo |
| Docs | `srd52-comparacao.md`, `mapa-do-que-falta.md`, `TODO-arte-tecnicas.md` | aplica limpo |

## Os 7 desvios do Doc do Lote M4

| # | Desvio | Veredito | Justificativa |
| --- | --- | --- | --- |
| 1 | Guardas do Lume, Nuvem de Raios e Parede de Vento somam o modificador ao dano | **Mantido** | Regra da casa nos lotes mergeados: área com salvaguarda soma o mod (Facho Pálido e Brasa Rolante no M3, Bola de Brasa); só a área sem salvaguarda fica com `fixo: 0` (Chão de Espinhos). As três têm salvaguarda. As descrições já dizem "+ mod". |
| 2 | Pulso Acelerado só dá defesa, e o +2 de CA fica no teto do bônus temporário | **Mantido** | O turno do motor é uma ação por rodada; a ação extra do *Haste* dobraria o dano por 10 rodadas. O teto de +2 vale para Halo de Guarda, Casca de Cerne e Laço de Guarda: furá-lo só aqui quebraria a regra. |
| 3 | Servo de Osso não pede concentração | **Mantido** | É a regra do SRD: *Animate Dead* não tem concentração. O limite é outro: 1 vez por missão, só com inimigo derrubado, e acaba com a luta. |
| 4 | Palavra Engolida só corta a ação especial de quem usa técnicas; essas ações contam como mágicas | **Mantido** | *Counterspell* só corta magia, não sopro nem mordida. Contar como mágica a condição posta por quem usa técnicas é coerente com a anti-magia e faz o Desfazer o Nó e o Corte que Desfaz valerem. Tem um ponto parado, abaixo. |
| 5 | No grupo, Forro Isolante, Desfazer o Nó e Sopro de Volta chegam como auxílio; ali o Forro não pede concentração | **Mantido, com uma correção** | O auxílio é o único caminho do motor para mexer em outro herói (igual à Roda de Cura e ao Laço de Guarda). A concentração na mesa é um campo do mundo comum, não de cada herói, e não consegue sustentar um efeito no aliado. Correção: no #283, lançar o Forro no grupo derrubava a concentração que você já tinha, sem começar outra; agora não mexe nela. |
| 6 | Quando a concentração acaba, os estados da frente não saem dos aliados | **Mantido** | Precedente escrito do M2: na Bênção do Lume "os aliados guardam a bênção mesmo se a concentração cair". O efeito no aliado tem prazo próprio (10 rodadas). Corrigir pede concentração por herói, que muda também M1 a M3 (ponto parado). A tabela da comparação passa a dizer isso. |
| 7 | Fio de Esperança só maximiza curas de técnica e de auxílio | **Corrigido** | *Beacon of Hope* vale para qualquer cura. Passa a valer também para poção, item com uso, Segundo Fôlego e Retomar Fôlego. Fica fora o descanso curto, que dura mais que as 10 rodadas, e o dreno, que não rola dado de cura. |

## Pontos parados para decisão do Caju

1. **Palavra Engolida não tem alvo nos dados de hoje.** Nenhum inimigo de `data/` tem `usaTecnicas`. O #276, que entrou
   depois do lote, trouxe 5 conjuradores com magia como ação especial (Fanático, Druida, Sacerdote, Mago e Arquimago),
   mas sem a marca, e `app/cacada.py::CAMPOS_DE_LUTA` nem leva o campo para a luta. Marcar esses 5 também liga o
   Corte que Desfaz (+1d6) e as reações contra técnicas neles, ou seja, muda o bestiário que acabou de entrar.
2. **A concentração na campanha em grupo é uma só para a mesa** (vem de antes do lote): `concentracao` não está em
   `VITAIS`, então na vez do próximo herói a concentração de estado próprio some e o efeito fica sem custo. Pôr o campo
   em `VITAIS` permitiria corrigir os desvios 5 e 6, mas muda M1 a M3 e pede migração das mesas em jogo.

## Checkpoint

- [x] Leitura, baseline (ruff limpo, catraca exit 0, balanceamento exit 0) e vereditos
- [x] Técnicas e motor novo
- [x] Condições, reação e concentração
- [x] Ganchos do motor e grupo
- [x] Item
- [x] Manifesto e front
- [x] Testes do lote
- [x] Correções (desvios 5 e 7, `condicaoMagica` no grupo)
- [x] Docs do lote
- [x] Verificações finais (abaixo; conferência e fechamento pelo Caju após a sessão cair por SIGTERM)

## Fechamento (conferência do Caju, 20/12)

Commits da branch (da base `d0783e46`): `66e8186` documento da fase · `9d36a38` condições e reação ·
`f935ee1` técnicas e módulo do motor · `91c59b5` ganchos e concentração · `4e8e8f1` grupo ·
`21ca9f3` Azagaia do Relâmpago · `a301408` manifesto · `47f9451` testes · `625b161` docs ·
`04164c0` correções dos desvios. Diff total: 39 arquivos, +1898/−81 (4 novos, 35 modificados, 0 apagados).

Verificações refeitas na conferência:

- **Focados** (M4 + magias + M2/M3 ajustados + peso + paleta): 124 verdes.
- **Suíte completa:** 3491 verdes, 22 pulados, 1 falha — `test_carga.py::test_cem_jogadores_simultaneos`
  estourou o p95 (54,7s > 30s) com 100/100 requisições ok. Rodado isolado, o mesmo teste **passa na
  branch (30,6s) e na base `d0783e46` (34,2s)**: é contenção da VM durante a suíte (trem de merges +
  despacho da conta 2 em paralelo), não regressão do lote.
- **Cobertura:** 91% (portão ≥ 90%).
- **JS:** 258/258. **Ruff:** limpo. **Catraca:** exit 0, sem tocar `docs/catraca.json` (1 item melhorou).
- **Balanceamento:** exit 0, nenhuma classe/raça fora da faixa nem piora.
- **Peso da primeira tela e paleta:** dentro dos tetos (nos focados acima).

Pendências que NÃO são deste PR: os 2 pontos parados acima (alvos da Palavra Engolida; concentração por
herói no grupo) e o update desta branch quando o trem de merges #307–#314 pousar.

## Retomada 2 (21/12, conta 3) — checkpoint vivo

Head do PR `7039d250` + main `3356093` → merge `de4cd1c` (feito pela sessão anterior, antes do restart da VM).
O diagnóstico pausado de 20/12 não chegou a ser gravado neste documento; foi refeito do zero abaixo.
Python local 3.12 (`venv-verif`; a VM não tem 3.13, o CI roda 3.13).

- [x] (a) `usaTecnicas` nos 5 conjuradores do #276 — `96b81a5`. A marca nasce em
  `scripts/srd52_bestiario_textos.json` (gerador regravou `data/bestiario.json`) e vai à luta por
  `cacada.CAMPOS_DE_LUTA` e `story.CAMPOS_FICHA_CHEFE`. `app/rotina.py` não mudou. Teste:
  `test_os_5_conjuradores_da_cacada_usam_tecnicas_e_a_palavra_engolida_os_corta`.
- [x] (b) concentração por herói na mesa — `84d09a3`. `concentracao`/`_danoConcentracao` em `VITAIS`
  (`SO_DO_HEROI`), migração das mesas antigas no `_visao`/`_devolver`, dono nas zonas e aliados do mundo comum.
  `tests/test_concentracao_mesa.py`: 6 verdes; 5 falham sem a correção (o 6º é o controle do solo).
  Isso resolve o ponto parado 2. Os desvios 5 e 6 ficam como estão (fora do escopo desta retomada).
- [x] Diagnóstico do CI vermelho sobre `de4cd1c` (abaixo)
- [x] Verificação final e registro na fila de publicação (`merge-318-srd-m4`)

### Diagnóstico, falha a falha

Sem acesso de leitura ao CI nesta sessão (gh sem autenticação), o diagnóstico foi feito pela vizinhança local.

| Teste | Onde | Resultado | Classificação e prova |
| --- | --- | --- | --- |
| 126 arquivos de vizinhança (SRD, magias, grupo/mesa, técnicas, bestiário, combate, motor, itens, fontes, condições, narrador, UX5, criação, regressão) | `de4cd1c` | **1450 verdes, 2 pulados, 0 falhas** (19m29s, -n 2) | nenhuma falha da branch: o merge com a main `3356093` resolveu o que deixava o CI vermelho no head antigo `7039d250` |
| Mais 36 arquivos (peso do front, paleta, módulos divididos, balanceamento, raças, inventário, loja, habilidades, rotina, guilda, story, api, novato, duelo, progressão…) | head com (a) e (b) | **1032 verdes, 0 falhas** | nada a corrigir |
| JS (`node --test tests/js/*.test.mjs`) | head | **276/276** | nada a corrigir |
| `test_carga.py::test_cem_jogadores_simultaneos` | head e base limpa `3356093` (worktree temporário, já removido) | falha nos dois; na base, 1ª rodada "19 jogadores falharam" (igual ao head), 2ª rodada 100/100 ok com p95 53,2s > 30s | **ambiental** (contenção: load average da VM entre 5 e 13, com outra suíte rodando). Falha igual na base limpa, não é regressão da branch. Não houve janela de VM ociosa para um verde isolado nesta sessão; o fechamento de 20/12 tem o verde isolado (30,6s na branch, 34,2s na base). |

Nenhum bug da branch encontrado, nenhuma falha pré-existente de main fora o `test_carga`, que é ambiental. Nada da main
foi corrigido aqui.

### Placares finais (head local)

- Focados M1–M4 + magias + condições + grupo + módulos + `test_concentracao_mesa.py`: **202 verdes**.
- `ruff check .`: limpo. `scripts/catraca.py`: **exit 0** (55 funções acima de 12, mypy do motor 0 erros),
  `docs/catraca.json` intacto. Gerador do bestiário `--conferir`: 111 criaturas em dia.
- **Diferença de ambiente:** Python 3.12 (`venv-verif`; a VM não tem 3.13, o CI roda 3.13) e Node 24 (o CI usa 22).

### O que ficou de fora

- Desvios 5 e 6 do Doc do lote (Forro no grupo sem concentração; estados nos aliados que ficam quando a
  concentração cai): agora dá para corrigi-los, porque a concentração é por herói, mas isso muda regra de M1 a M3 e
  pede um gate do Erick. Ficaram como estão.
- `ordemAceita` (Palavra Mansa) e `danoContinuo` (Chapa em Brasa) ficam no mundo comum sem dono: com dois heróis
  sustentando a mesma técnica ao mesmo tempo, o último sobrescreve. É raro, vem de antes e ficou registrado aqui.
- `app/grupo_rodada.py` (usar item na mesa) chama `_visao` sem pôr `heroiChave`: a visão herda a do último que agiu.
  O uso de item não passa pela concentração, então não afeta (b). Ficou registrado aqui, sem mudança.

## Retomada 3 (21/12, conta 3) — repreparo contra a main `54be14e5`

- Merge de `origin/main` (`54be14e5`, #346 no topo) sobre `ea86170`: **zero conflitos** — o #346
  tocou só `app/desfecho.py`, `app/grupo_narracao.py`, `app/marco_acao.py`, `app/story.py`,
  `app/story_progresso.py` + doc/teste novos, sem sobreposição com as peças do lote.
- Peças do lote conferidas intactas pós-merge: os 5 conjuradores com `usaTecnicas: true` em
  `data/bestiario.json` (Arquimago Renegado, Druida Renegado, Fanático da Seita, Mago Renegado,
  Sacerdote Corrompido) e a concentração por herói (`heroiChave` em `app/engine/concentracao.py`).
- Verificação local (Python 3.12, `venv-verif`): focados `test_srd52_magias_m4.py` +
  `test_concentracao_mesa.py` + `test_conclusao_escolha_final.py` = **69 verdes**; vizinhança
  (desfecho, conclusão, marco, grupo, bestiário lote 3, morte de saga, furtividade, pista/marco,
  auditoria de regressão, trava de rank, bugs v97) = **380 verdes**. Total **449, 0 falhas**.
  `ruff check app`: limpo. `scripts/catraca.py`: **exit 0** (mypy do motor 0 erros).
  Suíte completa fica pro CI fresco do head novo, como manda a casa.
- Republicação via push-files do conector e op `merge-318-srd-m4` atualizada na fila com o head
  novo; merge só com CI verde no head relido na hora. Pós-merge: fechar o #283 apontando pro #318.

## Retomada 4 (21/12, conta 3) — repreparo nº 2 do dia, contra a main `f46340b1`

- `origin/main` relida: `f46340b1` (#328 Portão no topo; antes #347 `b147239c` e #346 `54be14e5`), sem
  avanço além disso. Merge sobre `6f725c7`: **zero conflitos** (o #328/#347 tocaram aventuras, portão,
  contratos — sem sobreposição com o lote).
- Conferência pós-merge por grep/JSON: os 5 conjuradores com `usaTecnicas: true` (Arquimago, Druida e
  Mago Renegados, Fanático da Seita, Sacerdote Corrompido); `heroiChave` presente e usado em
  `app/engine/concentracao.py` (`_dono`); `git diff origin/main -- static/aventuras.js
  scripts/ux/checar-aventuras.mjs app/aventuras.py` **vazio** (conteúdo do #328 íntegro).
- Verificação local (`venv-verif`): focados = **69 verdes**; vizinhança (mesma lista da retomada 3:
  desfecho, conclusão, marco, grupo, bestiário lote 3, morte de saga, furtividade, pista/marco,
  regressão, trava de rank, v97 — mais `test_portao_jogador_novo.py` e `test_contratos_pedagio.py`
  que chegaram com a main, 37 testes) = **450 verdes**. Total **519, 0 falhas**. `ruff check app`
  limpo; `scripts/catraca.py` **exit 0** (mypy do motor 0 erros).
- Republicação via push-files na branch remota `caju/srd-m4-reaplicacao`; op `merge-318-srd-m4` da fila
  atualizada. Merge só com CI verde no head novo; depois fechar o #283 apontando pro #318.
