# Fase 1 — Importador de Missões

Documento da fase (protocolo de continuidade do Plano Master, regras 2, 2a e 7). Quem continuar esta fase
lê este arquivo e o último comentário "ONDE PAREI" do PR, confere o branch `fase-1-importador-missoes` e
segue do próximo passo. Não abrir PR paralelo.

## Objetivo

Um script, `scripts/gerar_missao.py`, que lê **uma missão já adaptada** (arquivo YAML revisado por
humano/IA) e gera todas as superfícies do jogo de uma vez, com validação embutida que falha alto. Ele
substitui os ~24 min e os 13+ arquivos artesanais por missão do #289. A prova é a Missão 02, "O Labirinto
dos Espelhos Quebrados", gerada pelo script. O Claude não importa as outras 74: os lotes são do Caju.

## Entradas lidas (todas coladas pela Sasa no thread do plano, 19/12)

1. Prompt do gerador (`gerador-missoes-19-12/prompt-gerador-missoes.md`): interface, molde = #289,
   formato da entrada, validação, prova na Missão 02.
2. Estudo funcional da unificação, §7.2 e §8.4: o importador nasce no molde Missão × Trilha.
3. Estudo do mapa, Parte 4: padrão de banner e mapa, `banner_status`, `mapa.casamento`,
   `conferido_visualmente`, posições do molde, pesos e proporções checados no script.
4. Diff do #289 (branch `caju/missao-cripta-khorval`, ainda aberto e atrás da main).

## Divergências nomeadas (regra 6)

**D1. O #289 toca 17 arquivos, e não os 9 da lista do prompt.** Os 8 a mais:
`app/escolhas_dados.py` (a escolha consequente da missão), `app/missions.py` (import do módulo novo),
`static/arte-ia.js` (ícone do item), `static/art/banners/<id>-768.webp` (contado à parte do `.svg`) e três
testes que fixam o catálogo e o bestiário (`tests/test_bestiario2.py`, `tests/test_conclusao_missoes.py`,
`tests/test_sagas.py`). Pela regra "o molde manda", o importador cobre todos.

**D2. O roteiro gerado é dado (JSON), não código Python.** O #289 escreveu a missão como literal
`MissionScript` em `app/missoes_pacote.py`, e o item, a escolha e a entrega em mais três arquivos Python.
Gerar código Python por máquina 74 vezes é frágil: não é idempotente com segurança, o diff é difícil de
revisar e qualquer erro de aspas quebra o import do jogo inteiro. Por isso:

- o importador escreve **um arquivo de dados por missão**, `data/missoes/<id>.json`, com o roteiro, a
  escolha, o item, a entrega e os campos do molde unificado;
- um módulo único, `app/missoes_geradas.py`, lê esses arquivos ao iniciar e registra cada missão nos
  mesmos registros que o #289 editou à mão: `CATALOG`, `ESCOLHAS`, `EQUIPMENT` e `ALIASES`, a tabela de
  entregas de `poderes_mundo.py` e `BANNERS_FIXOS`;
- o resultado no jogo é idêntico ao do molde, mas cada missão nova mexe em 0 arquivos Python;
- o módulo tem nome próprio (não `missoes_pacote.py`) para não conflitar com o #289, que cria esse arquivo.

Os registros JSON (`bestiario.json`, `ganchos.json`, `mapeamento.json`, o mapa), os assets,
`LICENSES-ASSETS.md` e `static/arte-ia.js` continuam sendo editados pelo script, no estilo de cada arquivo.

**D3. Os testes que fixam o catálogo deixam de exigir edição por missão.** Hoje cada missão nova obriga a
editar três asserções. Elas passam a somar as missões geradas por nome (`*MISSOES_GERADAS_IDS`, e o total
do bestiário somado às bestas geradas). A conferência continua explícita: nenhuma asserção é afrouxada,
porque a lista gerada é lida dos arquivos e conferida contra o catálogo pelo teste do importador.

**D4. Campos do molde unificado sem motor ainda.** `herois` até 8, `escolha.votavel`, `ameaca` (fuga),
`caca`, `frentes`, `capangas` e `recompensa_mesa` são validados e gravados no JSON da missão, mas o motor só
passa a usá-los nas Fases 4 e 7. O importador recusa entrada incoerente com eles desde já, para as 74
nascerem no molde novo sem retrabalho.

**D5. `preparar-asset.py` não está no repositório** (vive na skill de implantação). O preparo de imagem
(redimensionar, WebP, invólucro SVG+base64) entra no próprio importador, com Pillow, nos mesmos alvos.

## Mapa de arquivos

Novos:
- `scripts/gerar_missao.py`: a interface de linha de comando (`<entrada>.yaml`, `--dry-run`, `--force`,
  `--sem-testes`).
- `scripts/gerador/`: `entrada.py` (lê e valida o YAML), `superficies.py` (escreve cada superfície),
  `assets.py` (preparo de imagem), `relatorio.py`.
- `scripts/gerador/entradas/labirinto-dos-espelhos-quebrados.yaml`: a entrada da Missão 02.
- `scripts/gerador/LEIA-ME.md`: como o Caju roda um lote, com o formato da entrada comentado.
- `app/missoes_geradas.py` e `data/missoes/<id>.json`.
- `tests/test_missoes_geradas.py`: toda missão de `data/missoes/` ocupa todas as superfícies e nasce no molde.
- `tests/test_gerar_missao.py`: o importador em diretório temporário (gera, roda de novo sem mudança,
  recusa id repetido sem `--force`, recusa besta fora da faixa, recusa aproximado sem conferência, recusa
  missão sem escolha, dry-run não escreve nada) e a Missão 02 conferida no catálogo.

Editados pelo importador ao gerar a Missão 02: `data/bestiario.json`, `data/ganchos.json`,
`docs/referencias/mapeamento.json`, `data/mapas/missao-<id>.json`, `static/img/mapas/<id>.svg`,
`static/art/banners/<id>.svg` e `<id>-768.webp`, `LICENSES-ASSETS.md`, `static/arte-ia.js`.

Editados à mão uma vez:
- `app/missions.py` (import do módulo) e os quatro registros que somam as missões geradas (`escolhas_dados.py`,
  `engine/equipment.py`, `poderes_mundo.py`, `banners.py`);
- os 3 testes de catálogo (D3);
- `.gitignore` (`!data/missoes/`);
- `requirements-gerador.txt` (PyYAML e Pillow, instalados só no job de testes do CI, fora da imagem do jogo);
- `docs/mapa-do-que-falta.md`.

## Formato da entrada (YAML)

YAML pela legibilidade na revisão, como a Sasa preferiu. Campos: os do prompt (§2), mais os do molde
unificado (§7.2/§8.4 do estudo) e os do mapa (Parte 4). O exemplo completo e comentado é a entrada da
Missão 02. Regras que o script confere:

- `id` kebab-case, único em catálogo, ganchos, bestiário, itens, banners e mapas (senão falha, pede `--force`);
- `tipo: missao` (missão avulsa); nunca `campanha`. `selo_origem: guilda | nenhum` obrigatório; a porta
  (Missões ou Guilda) é derivada e precisa ser inequívoca;
- `herois: {min, max}` com `1 <= min <= max <= 8`; ausente vira `{min: 1, max: 8}`;
- pelo menos um marco com `escolha` de 2 a 4 opções, cada uma com rótulo curto de botão, eco e eco pessoal
  do voto;
- todo marco declara `credito` (um estado do motor, nunca "o narrador conta");
- exatamente um marco final, que cita o objeto da decisão;
- besta com vida e CA na faixa do nível (`validar_historias`) e stats sempre de 1 herói;
- `recompensa.xp_runas: tabela_do_rank`: nenhum número de XP ou Runas na entrada;
- `ameaca`, se houver: `invencivel: true`, testes e CD de Furtividade na faixa do rank, ponto de fuga,
  refúgio, rota da ameaça e rota alternativa; nenhum crédito do marco de fuga passa por dano;
- `caca`, de 1 a 3 espécies: a espécie existe no bestiário ou é registrada como candidata nomeada, e a
  pista fica num marco do próprio roteiro;
- `assets.banner_status: carta | gerada | provisoria_texto` (provisória exige motivo);
  `assets.mapa.casamento: direto | aproximado | gerado`; aproximado sem `conferido_visualmente: true` bloqueia.

A Trilha (segundo documento de entrada, `colecao` + atos) é validada pelo mesmo leitor. A geração de
trilhas fica fora desta fase (ver "Fora de escopo"); a validação já recusa `tipo: campanha`, ato sem
roteiro e pagamento por tipo.

## Passos

1. [x] Ler as entradas e o diff do #289; abrir este PR em rascunho com este documento.
2. [x] `app/missoes_geradas.py` + `data/missoes/`: o carregador registra uma missão de dados em todos os
   registros. Prova: um JSON de teste vira missão jogável no catálogo.
3. [x] Leitor e validador da entrada (`scripts/gerador/entrada.py`), com os testes de recusa.
4. [x] Superfícies JSON e texto: missão, mapa (posições do molde), bestiário, ganchos, mapeamento (contagens
   calculadas), licenças, ícone do item; formatação idêntica à de cada arquivo; idempotência e `--force`.
5. [x] Assets: banner 936 px e 768 px, mapa 1600 px ≤ 600 KB, invólucros SVG+base64, pesos e proporção
   conferidos.
6. [x] Validação embutida: os testes amarrados do #289 mais as autoconferências; relatório final.
7. [x] Entrada da Missão 02 e geração pelo script, com o tempo medido. **Feito por Caju em 19/12:** mapa e
   arte reais do pacote conferidos a olho (mapa: labirinto de câmaras com espelhos/portais em praticamente
   todas as salas — casamento aproximado aprovado nos 4 critérios; arte-02 sem o selo, sujeito no quadro).
   Geração completa: 10 superfícies, validação embutida verde (185 testes amarrados), 78,7 s no total.
   Relatório de geração no comentário do PR.
8. [ ] Corpo do PR com o relatório de geração; CI 16/16; merge; conferência do deploy; painel atualizado.

## Critérios de pronto

- `python scripts/gerar_missao.py scripts/gerador/entradas/labirinto-dos-espelhos-quebrados.yaml` gera
  tudo e sai com 0; rodar de novo não muda nenhum byte; rodar com id repetido sem `--force` sai com erro.
- `--dry-run` lista o que geraria e não escreve nada.
- A validação embutida roda por padrão e o relatório diz se ela rodou.
- A Missão 02 aparece em `/api/missoes`, com mapa, banner, besta, item entregue uma vez por herói, gancho
  e licença; `validar_historias()` vazio.
- Nenhum asset gerado entra na primeira tela (teste de peso do front intocado).
- CI 16/16 verde.

## Fora de escopo

- Importar qualquer missão além da 02 (os lotes são do Caju).
- Automatizar a adaptação criativa.
- Mudar UI, motor ou tabelas de rank e recompensa; o motor usar os campos de mesa, fuga e caça (Fases 4 e 7).
- Gerar trilhas no catálogo (só a validação da entrada entra aqui; a geração entra com a Fase 4, quando
  existir o modelo único de Trilha no motor).
- Trocar o invólucro SVG+base64 por WebP puro.
- Mexer no #289 ou em outros PRs abertos.

## Checkpoint

- Feito: passos 1 a 6. O importador roda de ponta a ponta com imagens sintéticas: gera as superfícies, a
  segunda rodada não muda nenhum byte e a validação embutida passa (185 testes amarrados, ~8 s no total).
  Ela pegou de verdade uma regra do bestiário (vulnerabilidade a dano de arma), que virou checagem da entrada.
  Também apareceu um `.gitignore` que escondia `data/missoes/`, corrigido.
- Falta: passo 8 (CI 16/16 neste push, merge, conferência do deploy, painel atualizado).
- Divergência nomeada (D6): rodando com a arte real, o banner leve estourou o teto da casa
  (`tests/test_arte_ia.py`, MAX_BANNER_LEVE = 40.960 B): o gerador mirava 110.000 B e a escada de
  qualidade parava em 62 — as imagens sintéticas eram pequenas demais para revelar. Correção em
  `scripts/gerador/assets.py`: `TETO_BANNER_768` = 40.960 e escada estendida até 32. A arte-02 fecha em
  40.770 B (WebP 30.010 B, q50). Nenhum teste foi alterado.
- D7 (achado do Caju ao rodar): sem `--force`, o gerador reaproveitava do disco a imagem já preparada da mesma
  origem, mesmo com `--force`; uma mudança no próprio gerador não chegava às imagens. Agora `--force` prepara
  as imagens de novo, e o LEIA-ME explica quando usar.
- Próximo passo exato: aguardar o CI deste push; com 16/16, merge e conferência do deploy (a Missão 02
  aparece em `/api/missoes`).
