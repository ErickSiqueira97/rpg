# Cartão 314 — a perícia nasce da abordagem declarada

Frente da Conta 2, branch `caju/cartao314-pericia-abordagem`, base `ssh/main` 8dc95f70 (29/12). Bloqueador de
lançamento do playtest geral do Quati (D4): a conversão de perícia ignora a abordagem do jogador.

## Diagnóstico (passo 1, feito)

A conversão fica em `app/engine/intencao.py::teste_da_acao` (chamada por `corrigir`, dentro de
`acao_fontes._sanity_intent`). Ela só conhece duas famílias de ação, **busca** (Investigação/Percepção) e
**conversa** (Persuasão/Intimidação/Enganação/Atuação). A perícia do árbitro só era questionada se fosse dessas
famílias e o texto não as declarasse. Resultado, com o mesmo obstáculo (o portão da muralha) e o árbitro dando
uma perícia qualquer:

| abordagem declarada | árbitro diz | rolava |
|---|---|---|
| "examino com cuidado as dobradiças do portão" | Atletismo / Furtividade / Acrobacia | a do árbitro |
| "escalo o muro ao lado do portão", "forço o portão com o ombro" | Investigação / Persuasão / Furtividade | a do árbitro |
| "convenço o guarda a abrir o portão" | Atletismo / Furtividade / Acrobacia | a do árbitro |
| "me esgueiro pelas sombras até o portão" | qualquer uma | a do árbitro |

Causa: esforço físico (escalar, forçar, arrombar, saltar) e passar sem ser visto (esgueirar-se) não eram
famílias, então nem a perícia do árbitro era conferida contra elas, nem a abordagem virava perícia. E
"me esgueiro" não estava nas palavras de furtividade.

## Plano

- [x] P1 — PR #726 em draft com este documento (8cc5cf26).
- [x] P2 — famílias novas **corpo** (Atletismo/Acrobacia: escalar, trepar, forçar, arrombar, empurrar, erguer,
  saltar, pular) e **furtiva** (Furtividade) em `FAMILIA_DA_PERICIA`/`familias_do_texto`; `teste_da_acao`, depois
  da busca/conversa e do deslocar sem perigo (regra do 213), converte para Atletismo ou Furtividade com
  `corrigido: teste_da_acao_declarada`. "Me esgueiro" entrou em `STEALTH_WORDS`, que passou para `intencao.py` (o
  `acao_fontes` reexporta). Ataque (cartão 315) fica de fora: `acao_declarada` e `sem_ataque` não mudaram.
- [x] P3 — `tests/test_cartao314_pericia_abordagem.py` (119): matriz portão × 4 abordagens (10 frases) × 7 árbitros,
  troca sempre com motivo registrado; as 4 abordagens com o mesmo árbitro dão 4 perícias distintas; atributo,
  salvaguarda e perícia vazia viram a da abordagem; contra-provas (mesma família fica, Sobrevivência/Crenças/
  salvaguarda de Vigor sem abordagem ficam, deslocar sem perigo sem teste, "força" substantivo não é abordagem).
  Com o `app/` da base 8dc95f70: **66 de 119 falham**; com a correção, 119/119.
- [x] P4 — prova jogada (`resolve_action` e API pela chamada única, árbitro que pede Investigação para tudo, mesmo
  portão do Farol): o motor rola Investigação, Atletismo, Persuasão e Furtividade, uma por abordagem.
- [x] P4b — 315 preservado (67265e41): corpo/furtiva não contam como "outra ação" no `ataque_declarado`; "salto e
  golpeio o Goblin" segue ataque. Só busca/conversa barram o golpe.
- [x] P5 — gates (30/12, sessão de continuação). A vizinhança do motor achou **11 regressões contra a main**
  (`test_narrador_testes` ×2, `test_ajustes_origem_admin_cd_marcos`, `test_habilidades_poderes`,
  `test_marco_so_com_sucesso`, `test_contratos_contrapeso` ×6; os mesmos 91 testes passam na main). Causa: com
  Atletismo/Acrobacia/Furtividade em `FAMILIA_DA_PERICIA`, a perícia do árbitro caía sempre que o texto não usava o
  vocabulário exato do 314 ("subo no caixote", "fujo pela janela", "atravesso em silêncio, nas sombras") e o
  deslocar-sem-perigo zerava o teste. Correção (4dc030fd): essas três famílias são **abertas** — só caem diante de
  outra abordagem dita no texto. O teste da branch `test_deslocar_sem_perigo_segue_sem_teste` exigia o comportamento
  quebrado (Atletismo em "me afasto do portão" → sem teste); passou a usar Investigação (a perícia torta do 280) e
  ganhou a contra-prova `test_corpo_e_furtiva_do_arbitro_ficam_sem_outra_abordagem` (5 casos, falham sem a correção).
  Resultado: 314 129/129; vizinhança (117 arquivos) 3152/3152; `ruff check .` e `catraca.py` verdes.

## Divergência do plano

- O comportamento "Atletismo do árbitro + deslocar sem perigo = sem teste" saiu: contradizia contratos mergeados.
  Fora dele, a matriz do portão (4 abordagens × 7 árbitros) segue igual.

## Limites nomeados

- Dentro de uma família vale o árbitro (Atletismo × Acrobacia, Investigação × Percepção), como no 280.
- Perícia do árbitro sem família (Medicina, Sobrevivência, Intuição, Prestidigitação...) fica: é refinamento.
- Texto com duas abordagens segue a regra da casa: se a do árbitro está entre elas, vale a dele.
