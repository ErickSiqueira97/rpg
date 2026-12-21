# Moldes de rotina: o RECADO ganha furtividade

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/rotina-recado-furtividade`, base local
`fb3bfb7` (a main atual é `0d877695`; `app/rotina.py` é idêntico nas duas). Conta 2, sob orquestração do Caju.
Mandato do Erick (20/12/2026): o padrão raso de missão está extinto (`padrao.md`). Esta frente redesenha **um**
molde: o recado (30 instâncias: 5 lugares × 6 ranks).

Escopo: `app/rotina.py`, `tests/test_rotina_recado_mecanica.py`, este documento. Os outros moldes não mudam.

## Checkpoint

- [x] Passo 1: diagnóstico e desenho (este documento), campos conferidos no motor.
- [x] Passo 2: encanamento de extras no `_montar` (mesmo formato do PR do achado, #333). Commit `dc3c3fc`.
- [x] Passo 3: o recado com ator perseguidor + ambiente por lugar + beats de furtividade. Commit `dc3c3fc`.
- [x] Passo 4: testes novos (`tests/test_rotina_recado_mecanica.py`, 238 casos). Commit `319660d`.
- [x] Passo 5: vizinhança (`test_rotina`, `test_npcs_furtividade`, missões, pistas, mapas, guilda, desfecho: 259
  verdes); `ruff check app` limpo; `scripts/catraca.py` exit 0 (55 funções acima de 12, mypy 0), sem subir teto.
- [x] Passo 6: suíte inteira (`-n 8`): 3874 passed, 22 skipped. Duas falhas sob carga, ambas verdes isoladas e fora
  do escopo: `test_carga::test_cem_jogadores_simultaneos` (mede tempo; 1 passed sozinho em 30 s) e
  `test_painel_provedores::test_botao_testar_provedores_mostra_ok_e_erro_sem_a_chave` (tela; 5 passed sozinho).
  O diff só toca `app/rotina.py`, este doc e o teste novo. **Fase pronta para revisão do Caju.**

## Testes novos (o que conferem)

- As 30 instâncias passam no `validar_roteiro`; `npcs.preparar_atores` aceita os 30 specs (direto e via
  `initial_world`); ambiente só com as chaves e valores que o motor lê.
- Percepção passiva por lugar no rank E (13/9/12/10/12) + degrau do rank; +5 quando alerta; notas do ambiente.
- No motor: esgueirar-se usa a percepção passiva como CD (desvantagem só na Aquarela); seguir quem segue usa a maior
  entre ela e a pista e mostra o refúgio; despercebido → surpresa categoria 1 (vantagem, alvo surpreso); percebido
  duas vezes → caçador hostil em emboscada (inimigo ativo, surpresa 4) ou fugitivo pela rota, com rastro, e de volta
  à cena só no destino da fuga, encurralado.
- Outros moldes: sem o 7º item montam idênticos ao `_montar` da base; nenhum ganha o perseguidor nem textos do
  recado; caçadas sem atores/ambiente; mapa do recado igual.

## Diagnóstico: como o molde monta hoje

- `_modelos()` devolve tuplas `(id, título, objetivo, cenas, marcos, pendentes)`; `_montar` formata os textos com os
  campos de texto do lugar + `inimigo` e põe o inimigo final nas faixas do nível do rank.
- Recado: `destinatarioAchado` (narrativo) → `perseguidorVencido` (inimigo) → `destinoDoRecado` (final). O
  perseguidor (`LUGARES[*]["inimigos"]["recado"]`) é só o inimigo final; "despistar" é uma palavra no beat 3. Nenhum
  sistema roda: padrão raso (auditoria, seção 4).
- O `MissionScript` já tem `atores` e `ambiente`; `story.initial_world` já os leva ao mundo (`world["ambiente"]`,
  `npcs.preparar_atores`). Nenhuma rotina os preenche.
- O encanamento genérico de extras existe nos PRs irmãos (#333 achado, #339 praga, caçada), **não** nesta base.
  Recriado aqui no mesmo formato do achado (ver Passo 2); a mesa resolve a convergência no merge em comboio.

## O que o motor já faz (conferido em `app/engine/npcs.py`)

- `ambiente(world)`: chaves `luz` (`claro`/`penumbra`/`nevoa`/`escuro`), `cobertura` (`nenhuma`/`parcial`/`densa`,
  esta vira três quartos em `tatica`), `ruido` (`normal`/`alto`), `terreno` (`normal`/`dificil`). Chave fora dessas é
  descartada.
- `percepcao_passiva(ator, world)` = 10 + `percepcao` (do perfil; o ator pode sobrescrever `percepcao`, `coragem`,
  `hostilidade`, `descricao`), −5 em penumbra/névoa/escuro, −2 com ruído alto, −2 com `distancia == "longe"`, −5
  distraído, +2 desconfiado, +5 alerta/hostil/investigando, + insistência (até +3).
- `contexto_do_teste`: esgueirar-se, seguir ou distrair o ator em cena → a CD é a percepção passiva dele (seguir: a
  maior entre ela e a CD da pista `seguir`). Luz `claro` + cobertura `nenhuma` + herói não escondido → desvantagem.
- `_metodo_furtivo`: sucesso esconde o herói e zera o que o ator percebe; parcial/falha/desastre sobem `suspeita`
  e o que ele percebe (`ruido` → `movimento` → `presenca`). `_novo_estado`: suspeita 3 desconfiado, 6 alerta,
  8 evasivo (ou hostil com hostilidade ≥ 4); ameaça concreta → hostil (coragem/hostilidade ≥ 4) ou evasivo.
- Reações por perfil: `contrabandista` foge quando evasivo (`rotaFuga`, `destinoFuga` vira os novos `locais`,
  `rastroFuga` entra nas pistas do mundo, inimigo fica inativo até o herói chegar lá); `assassino` observa em
  silêncio, muda de posição e, hostil, faz `emboscada` (inimigo ativo; primeiro ataque com vantagem se o herói não
  está escondido).
- `surpresa()`: herói escondido + ator `percebe == "nada"` + `normal` → categoria 1 (vantagem e alvo surpreso);
  ator alerta/hostil → categoria 4 (nada). É o "confronto em desvantagem para ele".
- `em_cena`: o ator entra em cena quando o `local` narrado contém uma das chaves de `locais`.
- Pistas do ator (`metodo` observar/arredores/seguir, `cd`, `peso`, `texto`) + `pistasParaIdentificar` revelam o
  nome real (que vem do inimigo ligado por `inimigoId`).

## Desenho

### 1. O perseguidor vira ATOR vigilante

Por instância (`id` `perseguidor_recado`), campos todos lidos pelo motor:

| Campo | Valor |
|---|---|
| `perfil` | `assassino` (caçador: embosca) ou `contrabandista` (foge com rota e rastro), por lugar |
| `descricao` | o comportamento do caçador no lugar (sobrescreve a do perfil; vai ao narrador) |
| `percepcao` | modificador base do lugar + degrau do rank (abaixo) |
| `distancia` | `longe` na Aquarela (vigia do alto da ladeira, −2); `perto` nos outros |
| `nomePublico` / `referencia` | a aparência (o nome do lugar é a identidade secreta) |
| `identidade` / `segredo` | quem é e por que quer o recado (o segredo alimenta a escolha final: ler ou não) |
| `termos` | o termo que entrega a identidade (o `ocultar` troca pela aparência) |
| `locais` | `[trecho, refúgio]`: onde o herói procura o destinatário e onde ele está agora |
| `inimigoId` | `rotina_recado_<lugar>_<rank>` (o inimigo final; o nome real vem dele) |
| `rotaFuga` / `destinoFuga` / `rastroFuga` | rota, destino e rastro da fuga |
| `pistasParaIdentificar` | 3 |
| `pistas` | observar (peso 1, CD 12), arredores (peso 1, CD 12), seguir (peso 2, CD 13) + degrau |

Sem `marcoAoIdentificar`: identificar o perseguidor não é o objetivo (o destinatário é); os 3 marcos do recado ficam
como estão. A pista de `seguir` é o caminho furtivo até o destinatário: o perseguidor também o caça, e segui-lo sem
ser visto mostra onde ele se escondeu.

### 2. Os 5 perseguidores e o ambiente de cada lugar

| Lugar | Nome real | Aparência | Perfil | Perc. base | Luz | Cobertura | Ruído | Terreno | PP no rank E (normal) |
|---|---|---|---|---|---|---|---|---|---|
| Véspera | Cobrador de Capuz Cinza | homem de capuz cinza | contrabandista (foge) | +3 | claro | parcial | normal | normal | 13 |
| Metrônomo | Relojoeiro Renegado | vulto de avental de couro | assassino (embosca) | +6 | penumbra | densa | alto | difícil | 9 (16 −5 −2) |
| Aquarela | Pintor sem Rosto | figura de chapéu de palha | assassino (embosca) | +4, longe | claro | **nenhuma** | normal | normal | 12 (14 −2), e o herói não escondido rola com desvantagem |
| Cinzário | Arquivista Chamuscado | vulto de luvas queimadas | contrabandista (foge) | +5 | penumbra | densa | normal | difícil | 10 (15 −5) |
| Avesso | Sombra que Sobe | silhueta comprida demais | assassino (embosca) | +7 | escuro | parcial | normal | normal | 12 (17 −5) |

Leitura: a estrada aberta de Véspera é a média; nas engrenagens o barulho e a penumbra cobrem o herói, mas o caçador
afiado sobe a +5 quando alerta; as ladeiras da Aquarela não têm onde se esconder (desvantagem) e o pintor vigia de
longe; a fumaça e os escombros de Cinzário escondem bem; nas galerias do Avesso a escuridão é a casa da Sombra.

Trechos e refúgios (chaves de `locais`, citadas nos beats):

| Lugar | Trecho (procura) | Refúgio do destinatário | Rota de fuga → destino |
|---|---|---|---|
| Véspera | a feira da estrada velha (`feira`) | o moinho do córrego (`moinho`) | pelo milharal → `celeiro` |
| Metrônomo | a passarela dos ponteiros (`passarela`) | a torre do carrilhão (`carrilhao`) | pelos eixos do relógio → `eixos` |
| Aquarela | o largo dos cavaletes (`cavalete`) | a casa azul do alto da ladeira (`casa azul`) | pelos telhados → `telhados` |
| Cinzário | o arquivo desabado (`arquivo`) | a capela de cinza (`capela`) | pelas estantes caídas → `cripta` |
| Avesso | a escada torta (`escada torta`) | o poço invertido (`poco`) | parede acima → `teto` |

Rota de fuga nos caçadores (`assassino`): declarada, mas o perfil não tem a reação `fugir` (ele `despista` e
embosca), então o motor não a usa. Fica para o caso de o perfil mudar; ver Desvios.

### 3. Degrau do rank

Mesmo degrau do achado: `(nivel - 1) // 4` → E +0, D +0, C +1, B +2, A +3, S +4. Soma na CD das pistas **e** na
`percepcao` do perseguidor (o herói sobe de proficiência no mesmo passo).

### 4. Beats e objetivo

Objetivo: "Levar um recado lacrado da Guilda {por}, despistar quem vem na cola dele, achar o destinatário e decidir o
destino do recado." Beat 1 ganha o aviso de que há olhos em quem sai com lacre; beat 2 nomeia o trecho e o refúgio;
beat 3 é a furtividade como caminho (esgueirar-se, usar a cobertura, distrair, seguir quem segue; ser percebido sobe
o estado; despercebido, o confronto é em vantagem para o herói — ou a fuga dele, com rastro); beat 4 (destino do
recado) igual. Marcos e pendentes do mapa iguais.

### 5. Encanamento (mesmo formato do achado)

- 7º item opcional da tupla do molde: `extras` (dict de campos do `MissionScript`), com `{campos}` resolvidos por
  `_resolver`; `LUGARES[*]["porModelo"][id]` traz os textos só daquele molde; `{inimigoId}` liga o ator.
- `_extras` sobe a CD das pistas pelo degrau (igual ao achado) e, **aditivo**, a `percepcao` do ator quando ele a
  declara (o achado não declara: nada muda para ele).
- Molde sem extras monta exatamente como antes.

## Desvios

- O texto do wrapper pedia que "os outros moldes seguem sem ambiente/atores novos": o teste confere isso para os moldes
  sem o 7º item (nesta base: praga, escolta, achado) comparando com o `_montar` da base, e para todos que nenhum
  ganha o perseguidor. Assim ele continua válido quando o achado/praga/caçada (com extras próprios) entrarem no comboio.
- Contrabandista em Véspera e Cinzário: a reação visível `esconder_mercadoria` do motor diz "cobre parte da carga com
  uma lona"; por isso a ficção dá carga a eles (a mula do cobrador, os caixotes de papel do arquivista). O motor não
  foi tocado.

- Encanamento recriado nesta base (não existe aqui); idêntico ao do achado, mais a linha aditiva da `percepcao`.
- Os 3 caçadores (`assassino`) declaram rota/destino/rastro de fuga, que o motor só usa na reação `fugir` (que o
  perfil não tem). Exigência do wrapper (spec com rota em todo lugar); inerte para eles.
