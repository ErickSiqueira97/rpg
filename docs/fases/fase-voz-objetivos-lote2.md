# Fase — Voz dos Objetivos, Lote 2

Ordem do Erick repassada pelo Caju (25/12), continuação do Lote 1 (`docs/fases/fase-voz-objetivos-lote1.md`).
Branch `caju/voz-objetivos-lote2`, criada do head do Lote 1 (`3104ed09`), que ainda não mergeou na main.
A base é o Lote 1, não a main. A mesa publica (sem push nem PR daqui).

## Escopo

- As 10 `saga_*` de conteúdo que sobraram do Lote 1 (seção 5 do relatório dele): `saga_lanternas`, `saga_areal`,
  `saga_colmeia`, `saga_descida`, `saga_ferrugem`, `saga_legiao`, `saga_queda`, `saga_urdume`, `saga_herdeiros`,
  `saga_seiva`. São 60 atos (6 por saga).
- `saga_base.py` conferido pelo inventário por campo: é infraestrutura (classe `Saga`, sem roteiro), 0 molde.
  Fica fora. As outras 5 `saga_*` já estão no Lote 1. Fora deste lote: `missoes_c10`, `missoes_c6`, `missions`,
  `grupo_*` (Lote 3) e `sagas.py` (trava F2c).
- Muda só texto: o `objective` de cada ato e os beats do meio com molde ("o protagonista", "(NPC com segredo)",
  "fica a cargo do motor"). Troca pelo AST (`voz-objetivos-tmp/aplicar.py` + `trocas_<modulo>.py`).
- Regras novas deste lote: (1) nenhuma família de fecho repetida nos objetivos (proibido "a escolha é sua" e
  primos); (2) objetivo em 2–3 frases, mira de ~200 caracteres, exceção registrada aqui.

## Travas (não mexer)

Beat final (`desfecho.opcoes_do_roteiro`), rótulos de marco (`desfecho._objeto_do_rotulo`, `validar_historias`,
`mapas.objetivo_do_marco`), campo `abertura`, Bíblia (`LORE`), ids/marcos/marcas/atores/pistas/gatilhos/recompensas
e `app/sagas.py`. A impressão digital (`voz-objetivos-tmp/impressao.py` com `VOZ_MODS` dos 10 módulos +
`saga_base`, conferida por `conferir-lote2.sh`) prova que só objetivo e beats do meio mudaram.

## Inventário antes (por campo, `inventario2.py`)

Em todas as 10 sagas: o objetivo tem "decida o destino" em 6 de 6 atos e "Descubra… e decida" em 5 de 6;
os beats do meio têm "(NPC com segredo)" 5 vezes por saga.

| Módulo | objetivo: decida o destino | objetivo: Descubra… e decida | meio: o protagonista | meio: (NPC com segredo) | meio: fica a cargo do motor |
|---|---|---|---|---|---|
| `saga_lanternas.py` | 6 | 5 | 5 | 5 | 0 |
| `saga_areal.py` | 6 | 5 | 4 | 5 | 0 |
| `saga_colmeia.py` | 5 | 5 | 3 | 5 | 1 |
| `saga_descida.py` | 6 | 5 | 3 | 5 | 0 |
| `saga_ferrugem.py` | 6 | 5 | 3 | 5 | 0 |
| `saga_legiao.py` | 6 | 5 | 2 | 5 | 0 |
| `saga_queda.py` | 6 | 5 | 2 | 5 | 0 |
| `saga_urdume.py` | 6 | 5 | 2 | 5 | 0 |
| `saga_herdeiros.py` | 6 | 5 | 1 | 5 | 0 |
| `saga_seiva.py` | 6 | 5 | 1 | 5 | 0 |
| **Lote** | **59** | **50** | **26** | **50** | **1** |

Vale antes (objetivos + todos os beats do meio dos 60 atos): 27 erros, 76 avisos.
Artefatos: `voz-objetivos-tmp/textos-lote2-antes.json`, `impressao-lote2-antes.json`,
`inventario-lote2-antes.json`, `vale-lote2-antes/`.

## Checkpoint

- [x] Inventário por campo, textos e impressão digital antes (309 objetos; conferência de controle IGUAL).
- [x] `saga_lanternas.py` — 6 objetivos + 10 beats do meio (o protagonista 5→0 no meio; NPC com segredo 5→0)
- [x] `saga_areal.py` — 6 objetivos + 8 beats do meio (o protagonista 4→0; NPC com segredo 5→0)
- [x] `saga_colmeia.py` — 6 objetivos + 7 beats do meio (o protagonista 3→0; NPC com segredo 5→0; fica a cargo do motor 1→0)
- [x] `saga_descida.py` — 6 objetivos + 8 beats do meio (o protagonista 3→0; NPC com segredo 5→0)
- [x] `saga_ferrugem.py` — 6 objetivos + 8 beats do meio (o protagonista 3→0; NPC com segredo 5→0)
- [x] `saga_legiao.py` — 6 objetivos + 8 beats do meio (o protagonista 2→0; NPC com segredo 5→0; 1 beat sem molde reescrito pelo falso positivo do Vale "ia acabar" → "acabaria")
- [x] `saga_queda.py` — 6 objetivos + 7 beats do meio (o protagonista 2→0; NPC com segredo 5→0)
- [x] `saga_urdume.py` — 6 objetivos + 7 beats do meio (o protagonista 2→0; NPC com segredo 5→0)
- [x] `saga_herdeiros.py` — 6 objetivos + 7 beats do meio (o protagonista 1→0; NPC com segredo 5→0; 1 beat sem molde reescrito pelo falso positivo do Vale "ia esfriar" → "esfriaria")
- [x] `saga_seiva.py` — 6 objetivos + 6 beats do meio (o protagonista 1→0; NPC com segredo 5→0)
- [x] Releitura dos 60 fechos do lote (regra nova 1): 8 fechos primos reescritos antes de fechar (fixup no commit de
  cada módulo, sem commit solto): dois "… antes que/de …" (`areal-ato-5`, `queda-ato-2`), dois prazos pela lua
  (`urdume-ato-5` × `ferrugem-ato-6`), dois "… e escute …" (`legiao-ato-4` × `colmeia-ato-1`), dois "olhe…"
  (`descida-ato-2` × `areal-ato-1`), "Passe…" repetido (`descida-ato-5` × `colmeia-ato-1`), duas antíteses com
  ponto e vírgula (`seiva-ato-6` × `lanternas-ato-2`), dois "viu e não conta" (`seiva-ato-4` × `herdeiros-ato-1`).
- [x] Verificação final (grep, Vale, ruff, catraca, pytest vizinhança, impressão digital) — seção abaixo.

## O que mudou

Um commit por módulo, só o literal de texto (`objective` e beats do meio), trocado pelo AST com
`voz-objetivos-tmp/aplicar.py` + `trocas_<modulo>.py`: **60 objetivos e 76 beats do meio** (74 com molde + 2 sem
molde, reescritos pelo falso positivo do Vale "ia" + infinitivo, como no Lote 1). Beat final, `abertura`, marcos,
Bíblia, ids, atores, pistas, gatilhos e recompensas ficaram byte a byte iguais (impressão digital IGUAL depois de
cada módulo e no fim).

Critério de voz: o objetivo abre pela cena (quem, onde, o que está errado), tem uma ação concreta do jogador e fecha
de um jeito da própria cena. Nenhum fecho é da família "a escolha é sua". O que sobra são fechos de imagem ("A Boca
tem a fome de cem anos"), de conflito ("A cabeça dela cura uma geração de doentes e mata o bosque inteiro"), de
pergunta ("Para quem é esse chá?"), de gesto ("Ela nunca tira as luvas"), de prazo ("Quando a lua clarear, já vai
ser tarde") e de ação curta ("Bata na porta da casa nove"). O "(NPC com segredo)" virou gesto que o narrador pode
mostrar, tirado do `segredo` do próprio ator e conferido na Bíblia, sem entregar o segredo. Exemplos: a guia aperta
o bolso, o fundidor apalpa o avental onde guarda papéis, a sargento dobra a folha do alvo em quatro, o forneiro não
larga a vassoura. Nos beats do meio, "o protagonista" virou "você". Onde o "sozinho" marcava o gênero do herói, a
frase ficou neutra ("Você entra sem companhia").

## Contagem antes → depois

Por campo (`inventario2.py`, a régua que vale), nos 10 módulos:

| Módulo | obj.: decida o destino | obj.: Descubra… e decida | meio: o protagonista | meio: (NPC com segredo) | meio: fica a cargo do motor |
|---|---|---|---|---|---|
| `saga_lanternas.py` | 6 → 0 | 5 → 0 | 5 → 0 | 5 → 0 | 0 → 0 |
| `saga_areal.py` | 6 → 0 | 5 → 0 | 4 → 0 | 5 → 0 | 0 → 0 |
| `saga_colmeia.py` | 5 → 0 | 5 → 0 | 3 → 0 | 5 → 0 | 1 → 0 |
| `saga_descida.py` | 6 → 0 | 5 → 0 | 3 → 0 | 5 → 0 | 0 → 0 |
| `saga_ferrugem.py` | 6 → 0 | 5 → 0 | 3 → 0 | 5 → 0 | 0 → 0 |
| `saga_legiao.py` | 6 → 0 | 5 → 0 | 2 → 0 | 5 → 0 | 0 → 0 |
| `saga_queda.py` | 6 → 0 | 5 → 0 | 2 → 0 | 5 → 0 | 0 → 0 |
| `saga_urdume.py` | 6 → 0 | 5 → 0 | 2 → 0 | 5 → 0 | 0 → 0 |
| `saga_herdeiros.py` | 6 → 0 | 5 → 0 | 1 → 0 | 5 → 0 | 0 → 0 |
| `saga_seiva.py` | 6 → 0 | 5 → 0 | 1 → 0 | 5 → 0 | 0 → 0 |
| **Lote** | **59 → 0** | **50 → 0** | **26 → 0** | **50 → 0** | **1 → 0** |

Nenhum campo livre dos 10 módulos tem molde. Não há "Eco do Protagonista" nem outro nome próprio com a palavra neste
lote. "Descubra/Descobrir" sozinho também saiu de todos os 60 objetivos.

Contagem crua no fonte (por arquivo), para a soma com o Lote 1: "o protagonista" 203 → 177 (o que sobra está no
beat final e na `abertura`, travas); "decida o destino" 51 → 0; "Descubra… e decida" 48 → 0; "(NPC com segredo)"
50 → 0; "fica a cargo do motor" 1 → 0; "decide o destino" (beat final, travado) 57 → 57. A conta crua de "decida o
destino" e de "Descubra… e decida" sai menor que a por campo porque 8 + 2 objetivos partiam a frase em duas linhas do
literal (`"… decida o "` / `"destino …"`). A régua por campo pega esses casos.

**Massa do Vale removida neste lote: 136** (o protagonista 26 + decida o destino 59 + NPC com segredo 50 + motor 1; a régua do relatório do Lote 1 dava "~136 livres").
Somada ao Lote 1 (116): 252 das 951.

## Tamanho dos objetivos (regra nova 2)

- Antes: média de **172** caracteres (de 112 a 235).
- Depois: média de **201** caracteres (de 173 a 219), em 2 frases (6 objetivos) ou 3 frases (54). Nenhum passa
  de 220. No Lote 1 a média era 286, com 3 a 5 frases.
- O alongamento médio é de 1,17×. Os objetivos antigos mais curtos eram fórmula pura ("Descubra X e decida o
  destino de Y", 112–140 caracteres), e trocar a fórmula por uma cena com lugar e gente pede algumas palavras.
- **Exceções registradas (211 a 219 caracteres, ~5% acima da mira):**
  - `descida-ato-2` (219) e `herdeiros-ato-4` (215): duas pessoas e um objeto na mesma cena.
  - `queda-ato-2` (219) e `queda-ato-4` (217): o fecho depende de um nome próprio longo (Anunciata Prumo, Ivo
    Lajedo).
  - `legiao-ato-1` (212), `legiao-ato-2` (215), `legiao-ato-3` (212) e `legiao-ato-6` (219): a saga explica a mentira
    da República ("a guerra que não mata ninguém", "sem companhia, sem ser visto"), e a ironia não cabe em menos.
  - `ferrugem-ato-4` (212) e `herdeiros-ato-2` (216): a neve e o forno precisam da imagem do outro tempo para a
    ação ter sentido.
  - `urdume-ato-5` (215) e `herdeiros-ato-5` (218): o fecho é imagem ou pergunta, e a ação precisa vir inteira antes
    dele.

## Amostra: 12 objetivos antes e depois

| Ato | Antes | Depois |
|---|---|---|
| `lanternas-ato-1` | Um Desbotado atacou a ponte da Vila do Pigmento, e a Lanterna que a defende tem a luz quase apagada. Descubra o que acontece com uma Lanterna quando a luz acaba e decida o destino da oferta do Tinteiro. | Um Desbotado arranca a cor da ponte da Vila do Pigmento, e a lanterna no peito de Clara Vigília mal acende. Segure a ponte com ela. Depois da luta, alguém vai oferecer um desejo, e desejo ali tem preço. |
| `areal-ato-4` | Ciro virou o Sem-Rosto, líder mascarado da rebelião do Areal, e a cada ordem esquece alguém. Descubra quem está por baixo da máscara e decida o destino da Voz de Mando. | Ciro virou o Sem-Rosto, o mascarado que a rebelião do Areal obedece sem discutir, e a cada ordem ele esquece alguém. Desça com ele à Mina de Vidro Fundo. Repare quantos nomes ele ainda acerta. |
| `colmeia-ato-1` | Ferramentas somem da oficina de Ambrósio Escapo toda noite, e o relojoeiro não pode dizer o que viu. Descubra quem leva as peças e decida o que fazer com quem as entrega. | Limas, pinças e molas somem toda noite da oficina de Ambrósio Escapo, de porta trancada, e o relojoeiro mudo não pode contar o que viu. O aprendiz jura que é rato. Passe a noite ali e escute as calhas. |
| `colmeia-ato-5` | A Casa das Horas prepara uma ordem que ninguém lê em voz alta. Descubra o que a Ordem de Parar faz e decida o destino da Ordem. | Na Casa das Horas, os mostradores do Fundo são desmontados um a um, e o Intendente agradece sua ajuda contra o enxame. Ponha a mão na ordem que ninguém lê em voz alta. O Fundo inteiro cabe numa linha dela. |
| `descida-ato-3` | Na Vila dos Que Subiram, um homem que voltou do fundo oferece mapa e conselho, e um Eco Invertido ronda as casas à noite. Descubra o que aconteceu com o homem que subiu e decida o destino de Paulino. | Aceite o mapa de Paulino Desvão, que sabe de cor o preço de cada subida, e passe a noite na Vila dos Que Subiram, onde um Eco Invertido ronda as casas. Ninguém ali sabe o que Paulino pagou para voltar. |
| `descida-ato-6` | No Fundo do Poço do Avesso, a Boca do Fundo, que fez a Bússola, abre-se para recebê-la de volta. Enfrente ou acalme a Boca e decida o destino da Bússola que Mente no lugar onde ela nasceu. | No Fundo do Poço do Avesso, bússolas sem conta apontam para a garganta da Boca, que se abre para receber a sua de volta. Segure firme a corrente. A Boca tem a fome de cem anos. |
| `ferrugem-ato-5` | As casas e a Companhia sentam à mesma mesa para dividir o reino. Descubra o pacto da capitã e decida o destino do pacto de Isolda. | No Salão das Bigornas, as duas casas e a Companhia dividem o reino com vinho bom demais e guardas armados demais. Isolda brinda e promete que ninguém vai ficar para trás. Cosme não bebe; sente-se ao lado dele. |
| `legiao-ato-1` | Na linha do Setor Oitenta, onde a República diz que ninguém morre, uma Aranha da Legião rompe o front, e o piloto que comanda a linha fala com as máquinas inimigas. Descubra o que o capitão ouve e decida o destino dos nomes da linha. | Na Linha do Setor Oitenta, os cartazes juram que a guerra não mata ninguém, mas quem desce das Aranhas é gente. Uma Aranha da Legião rompe a trincheira. Fique perto do Capitão Nico Ceifa quando ele falar com ela. |
| `queda-ato-4` | Ivo Lajedo espera na Muralha Velha para levar Anunciata até Abel, e só o elmo dele sabe o que ele é. Descubra de onde veio o bronze do elmo e decida o destino de Ivo Lajedo. | Na Muralha Velha, Ivo Lajedo espera de elmo fechado para levar a mestra Prumo até Abel, e jura que ninguém mais precisa se machucar. Uma armeira velha conserta esse elmo há anos. Suba à torre dela enquanto Ivo espera. |
| `urdume-ato-3` | Um Desfiado parou no Portão de Fora e diz o próprio nome. Descubra quem apaga os nomes do Livro dos Anos e decida o destino de Teodoro Linho. | Ao anoitecer, um Desfiado para no Portão de Fora e diz, com voz de linha esticada, que se chama Teodoro Linho e mora na Rua da Cardadeira, número nove. A Guarda quer queimá-lo. Bata na porta da casa nove. |
| `herdeiros-ato-5` | No Paço Branco, a Regente oferece devolver a Brasa se a irmã vier sozinha buscá-la. Descubra onde a Brasa está de verdade e decida o destino da oferta da Regente. | A Regente manda dizer, por um corvo, que devolve a Brasa se Ferrenha vier buscá-la sozinha. No Paço Branco, uma camareira de mãos azuis leva chá ao salão do trono várias vezes por dia, sem xícara. Para quem é esse chá? |
| `seiva-ato-2` | O bando se esconde na Vila de Carvoal, onde os mineiros mortos voltam ao turno sozinhos, e Marta some toda noite. Descubra o que Marta esconde do bando e decida o destino dos mineiros de Carvoal. | O bando se esconde em Carvoal, onde o apito do turno toca de hora em hora e mineiros mortos descem sozinhos para a mina. Marta Brasido some toda noite rua abaixo. Vá atrás dela sem que ela veja. |

Os 60 antes/depois completos estão em `voz-objetivos-tmp/textos-lote2-antes.json` e `textos-lote2-depois.json`.

## Travas

Nenhum objetivo nem beat do meio deste lote é lido por teste ou por lógica. A reescrita não achou trava nova. Os
testes que leem objetivo (`test_textos_f2_estrutura`, que proíbe "protagonista" na tela, e `test_design_d4`, que só
lê contratos, Prova e rotinas) passaram. As travas do Lote 1 seguem intocadas: beat final
(`desfecho.opcoes_do_roteiro`), rótulos de marco, `abertura`, Bíblia e `app/sagas.py`.

## Divergências do plano (nomeadas)

1. **Dois beats do meio sem molde foram reescritos** (`legiao-ato-6`: "o Andarilho ia acabar" → "acabaria";
   `herdeiros-ato-6`: "o Gume ia esfriar" → "esfriaria"). O Vale lia o "ia" + infinitivo como "IA". O brief manda
   reescrever a frase em vez de forçar, e o Lote 1 fez o mesmo. Esses beats não eram da lista de molde.
2. **`saga_base.py` ficou fora:** o inventário por campo dá 0 em tudo (é a classe `Saga`, sem roteiro). As outras 5
   `saga_*` são do Lote 1 e continuam zeradas.
3. **`docs/mapa-do-que-falta.md` não foi tocado:** o mapa não tem item desta frente (o Lote 1 também não marcou).
   Fica para a mesa abrir o item ao publicar os dois lotes juntos.
4. **Fixups antes de fechar:** os fechos primos achados na releitura do lote foram corrigidos com `fixup!` e
   `rebase --autosquash` no commit de cada módulo. O histórico continua com um commit por módulo. A impressão
   digital deu IGUAL depois do rebase.

## Verificação

- **Impressão digital** (`impressao.py` com `VOZ_MODS` dos 10 módulos + `saga_base`, 309 objetos, tudo menos
  objetivo e beats do meio): **IGUAL** depois de cada módulo, depois do rebase e no fim. Conferência extra: os 60
  roteiros batem com os `trocas_*.py`, os 60 beats finais são iguais aos de antes, e 76 beats do meio mudaram.
- **Vale** 3.9.5 (`~/.local/bin/vale`, `scripts/anti-ia/vale/.vale.ini`) sobre os 60 objetivos + todos os beats do
  meio dos 60 atos: antes **27 erros, 76 avisos** (`vale-lote2-antes/saida.txt`); depois **0 erros, 0 avisos,
  0 sugestões** (`vale-lote2-depois/saida.txt`).
- **ruff check** nos 11 arquivos: limpo.
- **`python scripts/catraca.py`**: exit 0 (54 funções acima de 12, igual à base; mypy no motor: 0).
- **pytest focado por módulo** ao longo da reescrita: lanternas 61, areal 22, colmeia 191, descida 33, ferrugem 96,
  legiao 32, queda 36 (+17 pulados, banco), urdume 224, herdeiros 82 + 18, seiva 19 + 10, todos passaram.
- **pytest vizinhança** (38 arquivos de missão/saga/desfecho/marcos/mapas/design/progressão, log em `voz-objetivos-tmp/pytest-lote2-vizinhanca.log`): **721 passaram**, 17 pulados (os que pedem PostgreSQL), 0 falhas, em 3 min 20 s.
- A suíte inteira roda só no CI.
