# Moldes de rotina: o ACHADO ganha investigação

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/rotina-achado-investigacao`, base `main`
`fb3bfb7`. Conta 2, sob orquestração do Caju. Mandato do Erick (20/12/2026): o padrão raso de missão está extinto
(`padrao.md`). Esta frente redesenha **um** molde: o achado (30 instâncias: 5 lugares × 6 ranks).

Escopo: `app/rotina.py`, `tests/test_rotina_achado_mecanica.py`, este documento. Os outros 4 moldes não mudam.

## Diagnóstico: como o molde monta hoje

- `_modelos()` devolve tuplas `(id, título, objetivo, cenas, marcos, pendentes)`. `_montar(modelo, lugar, rank)`
  formata os textos com `campos` (os campos de texto do lugar + `inimigo`) e devolve um `MissionScript` com
  `final_enemy` nas faixas do nível do rank (`NIVEL_DO_RANK`).
- Achado: `pistaSeguida` (narrativo) → `guardiaoVencido` (inimigo) → `destinoDoRelicario` (final). O guardião
  (`LUGARES[*]["inimigos"]["achado"]`) é só o inimigo final. "Marcas, objetos largados e um morador desconfiado" é
  instrução de texto: nenhum sistema roda. É o padrão raso da auditoria (seção 4).
- O `MissionScript` já tem os campos do sistema de atores (`atores`, `ambiente`, `pontos`, `caca`...), mas nenhuma
  rotina os preenche.
- `mapa()` lê `modelo[5]` (pendentes): o 6º item da tupla precisa continuar no lugar.

## Desenho

### 1. O guardião vira ATOR (`app/engine/npcs.py`)

Modelo: o `homem_capa` do `livro-do-sal`. Por instância:

| Campo | Valor |
|---|---|
| `id` | `guardiao_relicario` |
| `perfil` | por lugar (abaixo) |
| `nomePublico` / `referencia` | a aparência do guardião (o nome dele é a identidade secreta) |
| `identidade` | quem ele é e por que está ali |
| `segredo` | onde o relicário caiu de verdade, por que ele o guarda e o que o faz ceder |
| `termos` | o termo que entrega a identidade (o `ocultar` troca pela aparência) |
| `locais` | a palavra-chave do sítio (o ator entra em cena quando o `local` narrado a contém) |
| `inimigoId` | o id do inimigo final da instância: `rotina_achado_<lugar>_<rank>` (o nome real vem dele) |
| `marcoAoIdentificar` | `pistaSeguida` (fica bloqueado até a identificação, como `ladraoIdentificado`) |
| `pistasParaIdentificar` | 3 |
| `pistas` | 4: observar (peso 1), investigar (peso 2), conversar (peso 1), seguir (peso 2) |
| `rotaFuga` / `destinoFuga` / `rastroFuga` | para os perfis que fogem |

Identificação: soma dos pesos 6 para 3 exigidos (folga de 3). Qualquer par com investigar ou seguir fecha; só observar
\+ conversar não fecham (2). O confronto continua: `guardiaoVencido` (inimigo) é o desfecho, e se o guardião cair,
render-se ou for superado antes, o `sincronizar` do motor o revela e marca `pistaSeguida` (o atalho custoso: sem as
pistas, o jogador chega ao confronto sem saber o que faz o guardião ceder).

Os 5 guardiões (textos no lugar, `LUGARES[*]["porModelo"]["achado"]`):

| Lugar | Nome real (inimigo) | Aparência (público) | Perfil | Sítio | Segredo, em uma linha |
|---|---|---|---|---|---|
| Véspera | Sentinela de Pedra Rachada | estátua rachada | guarda | pedreira abandonada | o relicário rolou para a fenda sob o bloco marcado; cede a quem recolocar a cunha no selo dos canteiros |
| Metrônomo | Autômato de Corda Partida | boneco de latão | contrabandista | sala do pêndulo parado | o relicário está no peito dele, no lugar da mola partida; cede a quem lhe der corda nova |
| Aquarela | Gárgula de Guache | figura de tinta | comerciante | mirante das tintas | o relicário foi pintado por cima na balaustrada; cede em troca de uma cor que ela não tem |
| Cinzário | Vigia de Carvão | vulto de carvão | guarda | portão queimado | o relicário está sob as tábuas da guarita; ele acha que o explorador era saqueador e cede à licença da Guilda |
| Avesso | Eco da Galeria Funda | voz sem dono | assassino | câmara dos ecos | o relicário está aberto no fundo da câmara, tocando a música que prende o eco; cede se a música calar |

Ambiente por lugar (`ambiente`): Véspera claro/parcial; Metrônomo penumbra/parcial; Aquarela claro/parcial;
Cinzário penumbra/parcial; Avesso escuro/parcial.

### 2. CD das pistas escala com o rank

Base (rank E, nível 1): a do `livro-do-sal`, observar 12 e as outras 13. O degrau soma o bônus de proficiência do
nível do rank menos 2, ou seja `(nivel - 1) // 4`:

| Rank | Nível | Degrau | Observar | Investigar / conversar / seguir |
|---|---|---|---|---|
| E | 1 | +0 | 12 | 13 |
| D | 3 | +0 | 12 | 13 |
| C | 6 | +1 | 13 | 14 |
| B | 9 | +2 | 14 | 15 |
| A | 13 | +3 | 15 | 16 |
| S | 18 | +4 | 16 | 17 |

O herói sobe de proficiência no mesmo passo, então a chance contra a pista fica parecida em todos os ranks (a
dificuldade cresce com parcimônia, nunca passa de 17 na base). Os ajustes do motor (`alerta` +2, mercadoria escondida
+5, teto 25) somam por cima, como em qualquer missão.

### 3. Encanamento genérico (os próximos moldes reusam)

- A tupla do molde ganha um **7º item opcional**: `extras`, um dict com campos do `MissionScript` (`atores`,
  `ambiente`, `pontos`, `caca`...). Os moldes sem ele continuam com 6 itens; `modelo[5]` (pendentes) não muda de lugar.
- Os textos por lugar de um molde moram em `LUGARES[*]["porModelo"][<id do molde>]` (dict, não entra nos `campos` de
  quem não o pede: só campos de texto do topo do lugar entram, como hoje). `_montar` acrescenta aos `campos` os textos
  de `porModelo[mid]` (quando existe) e `inimigoId`. Molde sem `porModelo` tem os mesmos campos de hoje (mais
  `inimigoId`, que nenhum texto antigo usa).
- `_resolver(extras, campos)`: percorre dict/lista/tupla e aplica `.format(**campos)` em toda string; número passa
  direto. Cada instância recebe cópia nova (nada compartilhado entre instâncias).
- `_escalar_cds(extras, nivel)`: soma o degrau do rank à `cd` de toda pista de ator. A CD escrita no molde é a do rank E.
- Os extras resolvidos entram no `MissionScript(..., **extras)`. Molde sem extras monta exatamente como antes (conferido
  por retrato antes/depois dos 201 roteiros fora do achado, e por teste).

### 4. Textos (beats/objetivo)

O objetivo e o beat do guardião dizem o caminho: investigar o guardião (observar, examinar, conversar, seguir) junta as
pistas; enfrentar de cara é o atalho caro. O beat 3 não nomeia mais o guardião (o nome é a identidade): usa a
aparência. Nada promete o que o motor não faz.

## Checkpoint

- [x] Leitura: `CLAUDE.local.md`, `padrao.md`, auditoria seção 4, `app/rotina.py`, `livro-do-sal`, `app/engine/npcs.py`.
- [x] Retrato dos roteiros fora do achado (antes).
- [x] Doc da fase com diagnóstico e desenho.
- [x] Encanamento genérico em `_montar` + dados dos 5 guardiões — commit `afa8edc`. (A sessão que o fez caiu num
  restart do runtime antes de marcar este passo; a conta 2 retomou em 21/12 e conferiu o estado herdado.)
- [x] Testes novos `tests/test_rotina_achado_mecanica.py` — commit `9d8d090`, 357 testes (a maioria parametrizada
  pelas 30 instâncias do achado e pelos 201 roteiros fora dele):
  - as 30 instâncias passam no `validar_roteiro`; pelo caminho de verdade (`initial_world`, que chama
    `npcs.preparar_atores`) cada uma nasce com 1 ator ligado ao inimigo final, nome público ≠ real, perfil do motor,
    marco `pistaSeguida` bloqueado, ambiente do lugar, textos resolvidos e o segredo no contexto do narrador;
  - pistas: 4, ids únicos, os 4 métodos, peso 1–2, CD = base + degrau da tabela acima (12–17);
  - identificação alcançável (soma ≥ exigido + 2) e nenhuma pista sozinha identifica;
  - textos públicos (título, objetivo, aparência, rastro, pistas) não vazam o nome secreto (`npcs.vazamentos`);
  - a chave do sítio está nos beats 2 e 3 e põe o ator em cena; guardiões e pistas diferentes por lugar;
  - instâncias não compartilham extras e o molde guarda a CD do rank E (montar de novo não acumula degrau);
  - outros moldes: sem atores/ambiente/pontos, mundo sem atores; `_montar` com 6 itens == com extras vazios ==
    `ROTINAS`;
  - **pela API**: `rotina-achado-vespera-e` com narrador roteirizado (só decide o teste e manda o `local`, como um
    modelo de verdade) e d20 fixo em 15: começa no Balcão com o ator fora de cena → "vou até a pedreira" põe o
    guardião em cena → examinar o selo libera a pista `vestigio` (peso 2) sem revelar → observar a estátua fecha o
    peso 3, revela a Sentinela, marca `pistaSeguida` e o `guardiaoVencido` segue pendente.
- [x] Regressão: `test_rotina_achado_mecanica` + `test_rotina` + vizinhança (npcs, pontos, missões, guilda, mapas,
  conclusão, desfecho; 21 arquivos) — **768 passed**. `ruff check app` limpo. `scripts/catraca.py` exit 0
  (complexidade 55 acima de 12, mypy 0; teto não subiu, nenhum arquivo de catraca mudou).

### Conferência do fluxo real (ponto levantado pelo coordenador)

`npcs.preparar_atores` guarda os atores em `world["segredos"]["atores"]` (lido por `npcs.atores(world)`), não em
`world["atores"]` — por isso o teste cru do coordenador não viu a chave. Não é furo: no início da missão pela API o
ator está lá, e o teste da API acima o leva da entrada até a identificação. O ator só entra em cena quando o `local`
narrado contém a chave do sítio (`pedreira`, `pendulo`, `mirante`, `portao`, `camara`), como o `armazem` do
livro-do-sal; o mapa da rotina não tem ponto com esse nome, então quem leva o herói até lá é o narrador, guiado pelos
beats 2 e 3 (que nomeiam o sítio — conferido por teste).

### Etapa 0 — CI vermelho do #333 (python 3.12 e 3.13), 21/12, conta 2

- [x] Suíte completa local com o comando do CI (`pytest -q -n auto --dist loadfile --cov=app`), HEAD `09248b0`:
  **2 failed, 3993 passed, 22 skipped** (resumo em `fase2-conta2/diag333-falhas.txt`).
  1. `tests/test_pista_nao_e_marco.py::test_barrar_o_texto_nao_tira_o_credito_do_motor` — `KeyError: 'marcos'`.
     Isolado: **falha na branch, passa na base limpa `fb3bfb7`** (37 passed). Causada por esta frente.
  2. `tests/test_carga.py::test_cem_jogadores_simultaneos` — 429 "ocupado" / latência acima do limite. Isolado:
     **falha igual na base limpa `fb3bfb7`** (assert de latência ~30 s na base, ~31 s na branch), com a máquina
     dividida com outra suíte. Teste de carga sensível ao ambiente, não é desta branch; sem correção aqui.
- [x] Causa raiz da falha 1: o teste (de `db81000`, relato do Wendel) usava o relicário como exemplo de "teste
  vencido fecha o marco narrativo". Na mecânica aprovada desta frente, `pistaSeguida` do relicário é o
  `marcoAoIdentificar` do guardião e fica bloqueado até o motor identificá-lo; um teste vencido genérico não o fecha
  mais. O código está certo; a premissa do teste ficou velha.
- [x] Correção (commit `95cbcf5`, só o teste, sem afrouxar): `test_barrar_o_texto_nao_tira_o_credito_do_motor`
  mantém as mesmas asserções (texto barrado + marco fechado pelo teste vencido) na **praga** da rotina, que tem o
  mesmo molde sem ator (`origemAchada`); e o novo `test_relicario_so_fecha_a_pista_pela_identificacao_do_guardiao`
  fixa o comportamento novo (teste vencido não fecha, texto continua barrado, `npcs.revelar` fecha). Conferido contra
  a base: o primeiro passa lá também (mesma força), o segundo falha lá (pega a mecânica nova).
- [x] Pós-correção: `test_pista_nao_e_marco` 38 passed; vizinhança (rotina, achado, npcs, missões, marcos, pistas,
  pontos, desfecho; 22 arquivos) **833 passed**; `ruff check app` limpo; `scripts/catraca.py` exit 0 (55 acima de 12,
  mypy 0, teto igual). Suíte completa de novo: **1 failed, 3995 passed, 22 skipped** — a única falha é o
  `test_carga` (latência, máquina dividida), que falha igual na base limpa.
- Próximo: a mesa sobe pelo conector e confere o CI; se o `test_carga` falhar lá também, é da main (pré-existente).

## Desvios

- `tests/test_pista_nao_e_marco.py` (teste existente) mudou de exemplo: o relicário deixou de ser marco narrativo
  comum nesta frente. Justificativa na Etapa 0 acima.

- Nenhuma correção de código foi necessária: os testes passaram contra a implementação herdada (`afa8edc`). A única
  falha da primeira rodada era do próprio teste novo (procurava `{` no JSON do ator, que sempre tem chaves), corrigida
  antes do commit para olhar só os valores de texto.
- `docs/mapa-do-que-falta.md` não tem item para os moldes de rotina com mecânica; nada foi marcado. Fica para o Caju
  decidir se a frente ganha item no PR.
- Risco aberto (não é bug desta frente, é o mesmo desenho do livro-do-sal): se o narrador nunca escrever o sítio no
  `local`, o guardião não entra em cena e a investigação não roda; o confronto e o `sincronizar` continuam fechando a
  missão. Um apelido do sítio no ponto `obj-pistaSeguida` do mapa da rotina tiraria essa dependência — fora do escopo
  aprovado, fica como sugestão.
