# Fase: a missão do Grimdale (evento de Natal)

Branch `caju/grimdale-missao`, **empilhada** em `caju/sistema-eventos` (PR1, `docs/fases/fase-sistema-eventos.md`).
Quando o PR1 mergear, a mesa retargeta este PR para a `main`. Prompt: `prompt-grimdale-eventos.md`, PR2.

## Checkpoint (fonte da verdade)

- [x] 0. Leitura: `padrao-missoes-mecanica-20-12/padrao.md`, `scripts/gerador/LEIA-ME.md`, molde da Missão 04
  (`entradas/caverna-dos-cogumelos-cantores.yaml`), validação `scripts/gerador/entrada.py`, trava de rank (`app/guilda.acesso`).
- [x] 1. Entrada `scripts/gerador/entradas/longa-geada-de-vau-das-candeias.yaml` (rank D, nível 3, solo).
- [x] 2. Fundo do mapa original (desenhado por script fora do repositório, nada de pacote) + gerador até limpo
  (autoconferência, `_nevoa`, testes amarrados). Gerador: autoconferência ok, **635 testes amarrados verdes**,
  idempotente (segunda rodada sem mudar byte). Os desenhistas ficam em `orquestracao-claude/grimdale-arte/`
  (`desenhar_mapa.py`, `desenhar_banner.py`). Banner `gerada` em vez de `provisoria_texto`: o teste
  `test_pinturas_completas` exige pintura, e pôr a missão em `PINTURAS_PENDENTES` seria afrouxar o teste.
  Importador: a licença de asset próprio (`gerado`/`gerada`) deixou de sair como "Conteúdo comprado… carta 00".
- [x] 3. Ligação com o evento: `data/eventos/grimdale-natal.json` → `"missoes": ["longa-geada-de-vau-das-candeias"]`.
- [x] 4. Testes focados + vizinhança + JS + ruff + catraca; telas (mapa da missão e portal) em 360×640, 412×892, 1366×768.
  `tests/test_grimdale_natal.py` 7/7 + `test_eventos` 14/14; vizinhança (gerador, missões geradas, mapas, névoa,
  arte, peso do front, banners, pinturas, bestiário, ganchos, aventuras, estáticos) **727/727**; node 285/285; ruff
  (app + scripts/gerador) e catraca exit 0. Ponta a ponta com o servidor real (`RPG_EVENTOS=grimdale-natal@2026-12-21..2027-01-06`):
  `/api/topo` e `/api/aventuras` trazem o evento, a faixa aparece e o portal abre o detalhe da missão nos três
  tamanhos. Herói sem rank D vê "Rank D exigido · concluir a primeira missão" (ver Risco).
- [x] 5. Corpo do PR (`pr-grimdale-missao-corpo.md`) + operação `merge-grimdale-missao` na fila. Push via SSH. **PR2 no checkpoint final; não abrir nem mergear (é da mesa/vigia).**

## Decisões do Erick (21/12 18:12–18:13, aplicadas antes do merge)

- [x] 6. **Missão de evento é pra todos.** O risco abaixo se confirmou e o Erick decidiu abrir: a entrada virou
  `rank: E, nivel: 1` e a besta foi reajustada à faixa do nível 1 (Rimo-Pardo: vida 30→12, CA 13→12, ataque 5→4,
  dado 8→6, danoMod 3→2). Missão regerada com `--force`; o diff gerado é só rank/nível/besta (mais a forma do
  gancho, abaixo) — mapa, banner, marcos, textos e recompensa não mudaram. Herói novo, recém-saído da criação,
  agora entra no evento: evento de Natal é celebração aberta, não conteúdo de progressão.
  - Consequência mecânica da mudança de rank: a forma do gancho `consequencia` colidia com a da Caverna dos
    Cogumelos Cantores, vizinha no rank E (o importador exige forma distinta por rank). A forma do Grimdale virou
    `npc_volta` — é o Gerlo, que sobe e desce a serra e volta no eco da missão.
- [x] 7. **Sigla dos eventos: ES (Especial).** A missão de evento se marca com ES onde as missões comuns mostram a
  letra do rank, e o ranking do evento se chama **Ranking ES** (o ranking em si é o próximo passo desenhado na
  fase do sistema de eventos; aqui entra a marca). Escopo mínimo aplicado:
  - `app/eventos.py`: `SIGLA = "ES"` + `sigla_da_missao(id)` (pelo registro, o evento no ar ou não) e o campo
    `sigla` na chamada (`/api/topo` e `/api/aventuras`).
  - `app/mapas.py`: o nó do portal sai com `"sigla": "ES"`.
  - `app/rotas_sagas.py`: `/api/missoes` ganha `"sigla": "ES"` nas missões de evento.
  - `static/aventuras.js` + `static/carrossel.js`: o losango do cartão mostra **ES** (a cor e a moldura seguem o
    rank de verdade, E) e o cabeçalho do detalhe mostra "ES · Especial"; `static/ux.css` ganha a regra da letra
    um ponto menor para a sigla de duas letras caber no losango (sem cor nova).
  - Testes: `test_grimdale_natal.py` (marca ES da missão, sigla no portal e na chamada, rank E/nível 1),
    `test_eventos.py` (payload exato com a sigla) e `tests/js/carrossel-carta.test.mjs` (o selo ES no cartão).

## Desenho

**Fonte**: só o esqueleto da jornada de sobrevivência ("inverno tardio → névoa e presas → travessia na neve →
obstáculo → marcas no chão → chefe"). Nenhum texto, asset ou nome do pacote do Clube dos Taberneiros. Tudo abaixo é
invenção original. "Grimdale" é só o nome do evento.

- **Missão**: *A Longa Geada de Vau das Candeias* (`longa-geada-de-vau-das-candeias`), rank E, nível 1, solo,
  porta Missões (`selo_origem: nenhum`), 12 a 15 turnos. (Nasceu rank D, nível 3; a abertura para todos é a
  decisão do Erick registrada acima.)
- **Vila**: Vau das Candeias, que vive de acender velas de sebo para os viajantes da serra. O inverno devia ter
  partido há um mês e não parte.
- **NPC com segredo**: Gerlo Cardo, o lenhador que serve de guia. O avô dele roubou do altar da serra o *Lume de
  Degelo*, uma brasa que nunca apaga, e a vila acende as candeias com ela há quarenta anos. Gerlo sobe toda noite
  para devolver a brasa e volta sem coragem. As marcas no chão são dele.
- **Chefe**: Rimo-Pardo, o cervo da geada, espírito da serra. Ele segura o inverno até o Lume voltar.

**Cenas** (o esqueleto): vila sob o inverno que não passa → a bruma e a matilha → a travessia do campo de neve →
a Garganta Branca (ponte de gelo) → as marcas no chão até o altar → Rimo-Pardo e a decisão.

## Mecânica declarada (padrão de 20/12) e como cada uma é creditada pelo motor

| Mecânica | Marco | Crédito do motor |
|---|---|---|
| (c) combate além do chefe: a matilha da bruma | `matilhaRepelida` | `teste_do_motor` (rolado no servidor) |
| (a) travessia com escolha com consequência | `travessiaEscolhida` | `escolha_resolvida`: lago gelado (rápido: o frio cobra **vida 3** + pista) ou encosta longa (**+10 Runas** de abrigo, mas o chefe chega **+15%** mais forte) |
| (a) etapa da travessia: o obstáculo | `gargantaVencida` | `teste_do_motor` |
| marcas no chão (investigação) | `marcasNoChao` | `pista_identificada` (pistas de Gerlo até o limiar) |
| chefe | `cervoSuperado` | `inimigo_superado` |
| (d) escolha final explícita | `destinoDoInverno` | `desfecho_decidido`, três saídas apresentadas ao jogador |
| (b) exploração com névoa | todos | `nevoa.raio` do importador, `_nevoa` limpa (cada marco com lugar próprio) |

## Divergências do plano (nomeadas)

1. **Uma escolha consequente só.** O motor guarda uma escolha por missão, e o importador recusa duas
   (`entrada._marcos`). A travessia tem uma escolha com preço (a rota). A outra etapa (a ponte de gelo) é um teste
   do motor, sem segunda escolha.
2. **Combate além do chefe, no modo solo, é teste do motor e não uma segunda luta por rodadas.** O importador
   aceita um marco `combate` só (o da besta), e capanga só entra na mesa (`app/mesa_escala.py`). Uma segunda luta
   de verdade no solo depende do item 2 da auditoria do motor, que está fora desta frente (sem Python novo por
   missão). A matilha é um marco rolado no servidor, e o narrador o conta como combate.
3. **Banner original desenhado por script (`gerada`), provisório.** A arte do pacote está proibida e não há
   pintura própria aprovada. O banner é gate criativo do Erick: trocar é pôr a arte nova em `arte_origem` e rodar
   `--force`.
4. **Fundo do mapa desenhado por script** (casamento `gerado`), original, fora do repositório (só o SVG gerado entra).
5. **Sem colecionável ou título do evento.** A maquinaria de colecionável por missão solo não existe (o
   `recompensa_mesa` é só da mesa). A recompensa fica em XP e Runas da tabela do rank, item da missão e
   consumível do catálogo.
6. **`carta: 0`**: a missão não vem do pacote de 76 cartas. O campo existe para rastreabilidade, e 0 quer dizer
   "fora do pacote".

## Risco para o evento (franqueza) — RESOLVIDO em 21/12

- **Rank D trava quem não tem rank D.** `app/guilda.acesso` exige que o rank do herói seja maior ou igual ao da
  missão, e conta ADM passa. Herói rank E ou sem rank via o portal, mas a missão ficava trancada. O Erick decidiu
  abrir (item 6 acima): a missão é rank E, nível 1, e o evento é pra todos.

## Correção do CI do PR2 (21/12, mesa)

- O job "testes de tela" falhou nas duas runs do PR #358 no passo `checar-aventuras.mjs`: 6 falhas, a mesma
  asserção nas 3 resoluções × 2 vistas — "rank E com 9 aventuras numa lista só". Causa raiz provada por sonda
  na tela: o checador lia o rank do cartão pelo **texto** do losango (`.carta-rank`), e o cartão da Geada mostra
  "ES" por desenho (decisão do Erick); o rank de verdade do cartão é "E" (`data-rank="E"`, a cor segue o rank).
  As contagens do cabeçalho e do botão do rank batiam (9 = 9); só a comparação texto × letra reprovava.
- Correção mínima, sem tocar no desenho: `scripts/ux/checar-aventuras.mjs` passou a ler o rank do cartão de
  `dataset.rank` (com o texto como reserva) — a guarda continua provando que todo cartão da lista é do rank
  aberto, agora pela fonte legível por máquina que a própria tela carimba no losango.
- Verificação local pós-correção: os 5 checadores do job verdes (aventuras 321 OK), focados+vizinhança Python
  148/148, JS 286/286, ruff 0, catraca exit 0.

## Correção do mapa do evento (21/12 à noite, print do Erick na prévia)

- **O defeito:** na prévia da missão no modal, o mapa aparecia como um pergaminho bege vazio com os
  marcadores flutuando — o Erick: "a agente não produziu o mapa do evento". Causa provada por reprodução
  local (servidor + o componente real): o asset existia e estava registrado (`data/mapas` → fundo
  `longa-geada-de-vau-das-candeias.svg`), carregava (200) e renderizava — mas a arte era o **desenho
  vetorial chapado** de `grimdale-arte/desenhar_mapa.py` (formas planas sobre papel bege, registrado na
  entrada com `conferido_visualmente: false`). Sob a névoa densa da prévia (véu 0,99 do #354), o que
  sobrava visível era o papel: leitura de "mapa não produzido". Não era cache, URL nem proporção (a
  família do #349 foi descartada por medição: payload, rede e render conferidos um a um).
- **A correção:** a base do mapa virou **pintura raster** no padrão de arte de 21/12 (battlemap pintado,
  nível Cripta/Minas), gerada por script próprio novo (`grimdale-arte/pintar_mapa.py`, fora do repo,
  semente fixa — nenhum asset de pacote): serra de picos nevados ao norte, a Garganta Branca com a ponte
  de gelo no ponto do marco, o lago gelado rachado sob o marco da travessia, o bosque na orla do marco
  da matilha, a vila com o cais na entrada e a roda de pedras do Altar de Gelo nos marcos finais — os 7
  pontos caem nos lugares pintados. Plugado pelo importador (nova origem em
  `pacote/mapas/serra-gelada.png`, gerador com `--force`; regerar não muda nenhum byte) e a entrada marca
  `conferido_visualmente: true` com a conferência registrada. O banner provisório NÃO foi tocado (é da
  frente paralela do selo ES).
- **Guarda nova:** `tests/test_mapas.py::test_fundo_da_missao_do_evento_e_mapa_pintado` mede a pintura
  do fundo (blocos lisos ≤ 30% e gradiente ≥ 6,0; o esquema antigo marcava 38% e 4,8) — a missão do
  evento não volta a passar com fundo esquemático.
