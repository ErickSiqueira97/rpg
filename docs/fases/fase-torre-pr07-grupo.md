# Torre Infinita — PR 07: subida em grupo (entrada e escala)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr07-grupo`, empilhada no head do PR 06
(`9a73db4`: a pilha 01–06, a Torre solo completa). Passo 7 do checklist do Astra (Missão 9), complexidade alta. Sem
interface e sem rota pública (PR 11). Sem push e sem PR: a publicação é da mesa.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`, 21/12/2026, 22:39), "Modo grupo": abrir mesa na Torre reaproveitando
  a maquinaria de mesas (saguão, assentos, anfitrião) e a escala que já existe (`app/mesa_escala.py`); (a) vida sem
  reset **por herói**; (b) o chefe **não reescala pra baixo**; (e) 2 a 8 heróis, "o chefe acompanha o número de
  jogadores", escala a **dificuldade**, não o ataque.
- Lote piloto, "No grupo": o chefe escala pela mesa (vida do chefe e capangas, `app/mesa_escala.py`).
- Checklist do Astra, item 7: "convites/assentos 2–8, escala aplicada uma única vez e registrada, modalidade Grupo
  preservada". Riscos **R08** (reescala após queda), R02 (marco Solo×Grupo), R03 (poção), R13 (farm das missões),
  R14 (catálogo muda), R16 (escoltas indevidas).
- Peças prontas: `torre_subidas` modalidade grupo + `mesa_id` + `escala_json` gravada uma vez (`AND escala_json IS
  NULL`) e a trava "um herói, uma subida ativa" no banco (PR 02); o guardião congelado e o mundo da luta sem roteiro
  (PR 03); a continuidade de PV/PE/consumíveis e o que atravessa (PR 04); o alcance de marcos por herói (PR 05).

## Plano

1. **Módulo novo `app/torre_grupo.py`** (o nome que o checklist dá). A Torre **consome** a maquinaria das mesas e
   não muda nada nela:
   - lê a mesa das tabelas da maquinaria (`grupos`/`grupo_membros`): mesa em `lobby`, membros `aceito` com herói,
     na ordem dos assentos, o anfitrião sentado;
   - reusa as peças puras da mesa: `_visao`/`_devolver` (o mundo comum + os números de cada herói),
     `entregar_auxilios`, `mesa_escala` (a tabela) e `mover_escolta`, e o `_invocar` da narração (o reforço do
     invocador), sem LLM.
2. **Entrada** (`abrir_subida_grupo`): todos entram com a ficha real e o retrato de consumíveis de cada um (a regra do
   PR 04, por participante; a construção do participante sai do solo para uma função só, `participante_da_ficha`).
   A escala é a linha da tabela da casa para o número de heróis da entrada (`escala_da_mesa`) e é gravada **na
   mesma transação** da abertura (`torre_abrir_subida(..., escala=)`): não há janela de subida de grupo sem escala.
3. **Escala congelada** (R08): `abrir_andar` aplica ao guardião os números do `escala_json` (vida × fator, CA +, dano
   +, capangas a mais), nunca os de quem está de pé agora. O `n` do mundo da mesa é o da entrada, como o
   `mundo["grupo"]["n"]` fixo do ato nas mesas.
4. **Combate em grupo** (`rodada`): uma rodada da mesa resolve a ação de cada herói de pé, **na ordem dos assentos**
   (a "iniciativa" das mesas: o motor não rola iniciativa com `heroiChave`), cada um com a própria ficha, o próprio
   PV/PE e os próprios consumíveis, contra o guardião comum. Depois de todos: escolta e reforço, como o
   `_motor_da_mesa`. Sem roteiro, sem conclusão de missão (R13), fuga e descanso por texto recusados (como no solo).
5. **Turnos** (decisão aberta nº 5): ver "Leituras".
6. **Vitória do andar**: a mesa inteira avança; PV/PE/consumíveis/ficha/estado que atravessa de cada um seguem como
   terminaram (a continuidade do PR 04, por participante), gravados na mesma transação da subida.
7. **Ganchos, sem antecipar regra**: herói a 0 PV fica com a **queda pendente individual** (não age mais; a mesa
   segue); todos a 0 PV = derrota do andar. Aplicar a queda é do PR 08. Descanso (votação) é do PR 09 e ranking de
   grupo do PR 10.
8. **Testes** (`tests/test_torre_grupo.py`, SQLite e PG): entrada 2–8 grava participantes e escala uma vez; a escala é
   a da tabela e não muda quando alguém sai de `ativo` (saída simulada pelo estado); vitória preserva os recursos de
   cada um; R13 em grupo; a trava cruzada solo × grupo.

## Leituras (com a fonte)

1. **A mesa é lida, não marcada.** `ler_mesa` lê `grupos`/`grupo_membros` (mesa em `lobby`, membros `aceito` com
   herói, por assento, anfitrião sentado; convite pendente não sobe). A Torre não escreve nada na mesa: ela segue no
   saguão, igual (provado: a foto das tabelas fora da Torre, mesa inclusive, não muda). Fonte: brief ("a maquinaria
   de mesas é a dona das mesas; a Torre não inventa outra"; "compor por fora").
2. **A escala gravada é a linha da tabela** (`escala_da_mesa(n)`: fator de vida do chefe, CA +, dano +, capangas a
   mais, fator de vida do capanga, teto de reforços) e é **aplicada com os números gravados**, não com a tabela viva:
   mudar `mesa_escala` depois não muda a subida em curso (testado). Fonte: R08 + desenho (b) "o chefe não reescala
   pra baixo".
3. **Capangas da escala entram; escoltas do roteiro, não.** O lote piloto diz "vida do chefe e capangas"
   (`app/mesa_escala.py`). O modelo é o `CAPANGA_PADRAO` da tabela (o guardião da Torre não vem com a missão dele, e o
   R16 do PR 01 segue: nunca escolta nem inimigo de frente do roteiro). Os capangas entram ao lado do guardião e fogem
   quando ele cai (`mover_escolta`).
4. **"Escala a dificuldade, não o ataque"**: o bônus de ataque do guardião não muda (testado). A tabela da casa
   também sobe o **dano** do chefe (`DANO_CHEFE`, 0 a +4) e a **CA** (0 a +2); o Astra leu isso como dentro da régua
   ("bônus de ataque 0 em toda a tabela — atende"). Fica nomeado para a mesa.
5. **Iniciativa = ordem dos assentos**, como nas mesas: com `heroiChave` o motor não rola iniciativa
   (`acao_inimigos._iniciativa_suportada`). Cada herói age com a visão comum + os números dele
   (`grupo_comum._visao`/`_devolver`), e o inimigo responde a quem agiu.
6. **A luta do andar começa na abertura** (o guardião abre `ativo`, o mesmo que o `_start_fight` do motor faria no
   1º golpe). Sem isso, com capangas na sala, "ataco o guardião" sem o nome dele não acha alvo.
7. **Turnos (decisão aberta nº 5, PROVISÓRIO):** `TURNOS_EM_GRUPO = "rodada"`: uma rodada da mesa em que alguém agiu
   = 1 turno de combate da subida. Leitura do store: `torre_subidas.turnos` é um contador da subida, e no solo o
   turno de combate é a rodada. As duas contagens ficam no combate e na trilha (`rodadas`, `acoes`); `"acoes"` é a
   alternativa, numa constante (testada).
8. **O guardião cai no meio da rodada**: quem ainda não agiu não age nem gasta (a luta acabou).
9. **Reforço do invocador**: no grupo ele é chamado (`NarracaoDaMesa._invocar`, com o `n` da entrada e o modelo
   congelado no guardião), como nas mesas. No solo continua sem chamar (divergência do PR 03, intacta).
10. **O que é de cada herói**: os `VITAIS` da mesa **e** as marcas que atravessam o andar (PR 04) que a mesa deixaria
    no mundo comum (`retomarFolegoUsado`, `surtoUsado`, `recuperacaoArcana`...). Na Torre elas são de cada um.
11. **Auxílios entre aliados** (Palavra de Rumo, Amparo...) só entre quem está de pé: resgatar herói caído durante
    a subida está "pra depois" no lote piloto.
12. **R07 em grupo**: fuga e descanso por texto recusados (rodada inteira, nada gravado); a Restauração do Poço já é
    barrada pela maquinaria das mesas (`chamado.bloqueio`: "Na campanha em grupo, o Poço não responde") e há teste.

## Ganchos (nomeados, sem antecipar regra)

- **Queda individual (PR 08):** herói a 0 PV entra em `combate.caidos` (`quedas_pendentes`), com trilha
  `queda_pendente`. Ele segue `ativo` com 0 PV, não age mais, e a mesa segue. Todos a 0 PV = derrota do andar
  (`quedaPendente`). `abrir_andar` recusa o próximo andar enquanto houver queda pendente.
- **Marcos com queda pendente:** na vitória, o alcance (`torre_marcos.alcancar`) espera a queda ser aplicada; senão
  quem caiu NESTE andar, ainda `ativo`, ganharia o marco dele. **Atenção, PR 08:** `torre_sair_participante` grava
  `andar_saida = andar_atual`; depois da vitória esse andar já é N+1 e `alcance_do_heroi` daria o marco N a quem caiu
  no N. A saída de quem caiu precisa gravar o andar da queda.
- **Topo em grupo:** vencer o 20 em grupo não conclui (`torre_saida.concluir` recusa grupo): a subida fica no
  intervalo com o andar 21, e `abrir_andar` recusa. Conclusão e recorde da mesa: PRs 08/10.
- **Descanso por votação (PR 09):** `torre_motor.descansar` recusa a subida de grupo (testado).
- **Entrada pela interface (PR 11):** a mesa da Torre (aventura própria no saguão), travar o `iniciar` de uma mesa
  com subida ativa, e o fechamento da sala parada (`SALA_INATIVA_SEGUNDOS`): a subida não depende da mesa depois da
  entrada (os participantes estão na store), mas a sala pode fechar sozinha no saguão.

## Andamento

- [x] Doc da fase (este arquivo).
- [x] Store: `escala` na abertura e `recursos` de vários participantes na mesma transação (`901f7dd`).
- [x] `app/torre_grupo.py`: entrada, escala, abertura do andar, rodada, vitória e ganchos (`901f7dd`).
- [x] Testes (SQLite + PG): `tests/test_torre_grupo.py`, 33 verdes, 0 pulados (`9dafd8b`, `265f79c`).
- [x] Vizinhança (Torre ×7, mesas, Krampus), `ruff`, catraca (placares abaixo).
- [x] RESUMO e checkpoint final. **Frente concluída.**

## Verificação

Ambiente: `../venv-verif/bin` e PostgreSQL 16 descartável (pgserver, UTF8) em `RPG_TEST_POSTGRES_URL`.

- `tests/test_torre_grupo.py`: **33 verdes, 0 pulados** (16 casos × SQLite e PG + o R13 no SQLite).
- **Mutação:** escalar pelos que estão de pé (e não pela entrada) derruba 1 teste; gravar só os recursos do 1º
  assento derruba 1 (o teste foi reforçado para isso, `265f79c`); abrir sem gravar a escala derruba 13.
- Torre ×7 (`catalogo`, `store`, `motor`, `continuidade`, `marcos`, `saida`, `grupo`): **175 verdes** (114 SQLite +
  61 PG), 0 pulados. Na 1ª rodada o servidor PG local caiu no meio (`Connection refused`, ambiente); a metade PG foi
  refeita inteira com o servidor de pé: 61 verdes.
- Mesas e Krampus (`grupo`, `grupo_c10`, `grupo_krampus`, `mesa_servico`, `concentracao_mesa`, `fase1d_marcos_grupo`,
  `grupo_provas`, `krampus_sem_spoiler`, `evento_krampus_aberto`, `mesa_unica`, `muitas_mesas`): **108 verdes**.
- `ruff check .`: limpo. `python scripts/catraca.py`: **exit 0** (54 acima de 12, nenhuma nova; mypy do motor 0).
- A suíte completa não foi rodada: o veredito completo é o CI.
