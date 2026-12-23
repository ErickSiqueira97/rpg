# Ícones das técnicas na Árvore de Habilidades

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/icones-tecnicas-arvore`, base `main` `b5d204d`.
Conta 2. Aprovação do Erick em 23/12: plugar agora os 83 ícones já gerados (família FLUX.2) na Árvore; os ajustes de arte
vêm depois, trocando só os arquivos (mesmos nomes). Sem push nem PR nesta conta: a mesa publica.

## Plano

1. [x] Doc da fase (este arquivo) — `9614c60`.
2. [x] Assets: 83 arquivos em `static/img/tecnicas/<id>.webp`, 256×256, ids conferidos contra `app/arvore_nos.json` — `1d274e6`.
3. [x] Ligação: o nó da teia e a carta (painel de detalhe) mostram o ícone quando há arquivo; sem arquivo, o visual de hoje — `2c1ae00`.
4. [x] Cache-bust do `arvore.js`/`arvore.css` — `2c1ae00`.
5. [x] Checadores de tela verdes + capturas 360×640, 412×892, 1366×768 — `checar-arvore.mjs` ajustado no commit do checador.
6. [x] Testes focados + `ruff check` + `scripts/catraca.py`.
7. [x] Checkpoint final (este texto).

## O que entrou

- **83 ícones** em `static/img/tecnicas/<id>.webp` (256×256, WebP q80, 3,6–11 KB cada, 598 KB no total), convertidos com
  PIL (LANCZOS) dos originais de 1024×1024 em `~/workspace/proactivity/icones-tecnicas-piloto/`: Fé 28, Grimório 26,
  Rancor 24, Fôlego 1 (`folego_lamina_vento`), Energia 4. **Todos os 83 ids existem em `app/arvore_nos.json`: nenhuma
  divergência.** Os arquivos antigos do Hub (`grimorio-centelha-{64,128,256}.webp`, com hífen, do
  `scripts/arte/manifesto_tecnicas.py`) ficam onde estão: nomes não colidem (o ícone da Árvore usa o id com `_`).
- **Servidor** (`app/arvore_tela.py::icone`): cada nó de `GET /api/personagens/{id}/arvore` leva `icone` = URL do
  arquivo com `?v=` = hash do conteúdo (`app/estaticos.py::Versoes.url`, o mesmo do fundo dos mapas), ou `null` se o
  arquivo não existe. Assim o cliente nunca pede arquivo que não há (zero 404, zero imagem quebrada).
- **Nó da teia** (`static/arvore.js`): com `icone`, a pintura entra no lugar da gravura, recortada no círculo do miolo
  (`clipPath` `#arv-recorte-icone`) e 2 unidades menor que ele: moldura (camada) e anel (estado, seleção, foco) ficam por
  cima, à vista. Sem `icone`, exatamente o selo de hoje. Se a imagem falhar mesmo assim, ela sai e o selo entra.
  Caminho de herança (A14) continua sem gravura nem ícone.
- **Estados** (`static/arvore.css`): a pintura esmaece fora do aceso por opacidade (travado 0,5 × 0,5 do grupo,
  disponível 0,82, suspenso 0,6, aceso/herança/concedida 1). Sem `filter`: o aparelho fraco não repinta ~80 filtros a
  cada arrasto.
- **Carta** (o painel que abre no toque): o ícone em 5,5 rem (88 px) no círculo da carta, ao lado do nome; sem ícone,
  o selo de 4,2 rem de hoje. Falhou a imagem: volta ao selo.
- **Missão**: o painel Técnicas da partida (`static/tela-jogo.js`) abre a mesma teia (`arvore.js`, modo `usar`), então
  os ícones aparecem lá sem código a mais (capturas `missao-*`). A **lista-deck antiga** (`static/tecnicas.js`, Hub com
  a flag da Árvore desligada) é **outro caminho** (`arte.url` do `static/img/tecnicas/manifesto.json`): não foi tocada.
- **Pins**: `arvore.css?v=4→5` em `arvore.js`; `arvore.js?v=5→6` em `app.js` e `tela-jogo.js` (o arquivo
  `static/index.html` não referencia a Árvore); `tests/test_arvore_cor_sangue.py` acompanha os pins.

## Energia — casamento PROVISÓRIO (por motivo)

| técnica | arquivo do piloto |
|---|---|
| `energia_golpe` | `hf-flux2-energia-01-raio.webp` |
| `energia_explosao` | `hf-flux2-energia-05-explosao.webp` |
| `energia_torrente` | `hf-flux2-energia-02-esfera.webp` |
| `energia_rajada` | `hf-flux2-energia-03-arco.webp` |
| `energia_barreira` | **sem ícone** (a peça do punho não é barreira; geração certa na rodada de correções de 24/12) |

## Como entram as correções de arte

Trocar o arquivo `static/img/tecnicas/<id>.webp` (256×256, mesmo nome) e pronto: o hash do conteúdo muda a URL sozinho,
sem mexer em código nem pin. Ícone novo para uma técnica que ainda não tem: salvar `static/img/tecnicas/<id>.webp` com
o id do nó; o servidor passa a mandar `icone` e o nó troca o selo pela pintura. `tests/test_arvore_icones.py` barra id
que não é nó da árvore, tamanho diferente de 256×256 e arquivo acima de 40 KB.

## Técnicas que seguem sem ícone (126 = 125 não geradas + `energia_barreira`)

- **Aura** (18): `aura_brado_racha`, `aura_couraca`, `aura_estalo`, `aura_impacto`, `aura_onda`, `aura_onda_choque`, `aura_onda_sismica`, `aura_pele_ferro`, `aura_pulso_acelerado`, `aura_punho`, `aura_punho_partemuros`, `magia_badalada`, `magia_coragem_acesa`, `magia_gravidade`, `magia_laco_guarda`, `magia_parede_vento`, `magia_sopro_empurra`, `magia_talento_aceso`
- **Culinária de Batalha** (13): `culinaria_bagas_partilha`, `culinaria_banquete`, `culinaria_caldo`, `culinaria_caldo_animo`, `culinaria_fumaca_panela`, `culinaria_pimenta_dragao`, `culinaria_prato_forte`, `culinaria_prato_mestre`, `culinaria_tempero`, `culinaria_wok`, `magia_cha_alivio`, `magia_colherada_roda`, `magia_gole_caldo`
- **Energia (sem Via)** (1): `energia_barreira`
- **Engenho** (16): `engenho_bobina`, `engenho_bombarda`, `engenho_descarga_linha`, `engenho_disparo`, `engenho_escudo_bobinas`, `engenho_granada`, `engenho_graxa`, `engenho_placa`, `engenho_rede_arame`, `engenho_toque_bobina`, `engenho_torreta`, `magia_chapa_brasa`, `magia_forro_isolante`, `magia_gas_riso`, `magia_gume_desperto`, `magia_marca_armada`
- **Fôlego Interior** (20): `folego_corpo_turvo`, `folego_dragao_trovao`, `folego_lamina_vendaval`, `folego_passo_piscante`, `folego_respiracao_calma`, `folego_selo_brasa`, `folego_selo_fogo`, `folego_selo_golpe`, `folego_selo_sol`, `folego_selo_tempestade`, `magia_corpo_nevoa`, `magia_folego_nevoa`, `magia_halito_fera`, `magia_invisibilidade`, `magia_lamina_brasa`, `magia_leque_fogo`, `magia_nuvem_raios`, `magia_passo_sem_rastro`, `magia_pe_no_ar`, `magia_teleporte_curto`
- **Qualquer Via** (23): `magia_abrigo_dobrado`, `magia_adivinhacao`, `magia_conversa_bicho`, `magia_criado_ninguem`, `magia_despensa_limpa`, `magia_feicao_trocada`, `magia_golpe_certo`, `magia_ler_oculto`, `magia_lume_perene`, `magia_luzes_sinais`, `magia_maos_oficio`, `magia_olho_distante`, `magia_pedra_esconde`, `magia_pernas_lebre`, `magia_pes_agua`, `magia_rastro_achado`, `magia_recado_alado`, `magia_sol_bolso`, `magia_sopro_mato`, `magia_tranca_chave`, `magia_verdade_mostra`, `magia_veu_tinta`, `magia_voz_prende`
- **Sangue** (18): `magia_breu`, `magia_metamorfose`, `magia_olhos_abertos`, `magia_pavor_sangue`, `magia_sede_avesso`, `magia_sopro_peste`, `magia_sumir_vista`, `sangue_coracao_incansavel`, `sangue_cuspe_peconha`, `sangue_dreno`, `sangue_frenesi`, `sangue_furia_escarlate`, `sangue_garra`, `sangue_raio_nausea`, `sangue_regeneracao`, `sangue_sangria_lenta`, `sangue_sede_rubra`, `sangue_servo_osso`
- **Transmutação** (17): `magia_chao_espinhos`, `magia_golpe_espinho`, `magia_matilha_chamada`, `magia_po_vaga_lume`, `magia_tamanho_trocado`, `trans_casca_cerne`, `trans_chao_engole`, `trans_corrosao`, `trans_dissolucao`, `trans_estilhaco_cristal`, `trans_lanca_pedra`, `trans_madeira_firme`, `trans_mato_cerrado`, `trans_pele_pedra`, `trans_raizes_presas`, `trans_remendo`, `trans_respingo_acido`

## Verificação (23/12, servidor falso numa porta livre — a 8765 estava com outra sessão)

- `scripts/ux/checar-arvore.mjs`: **105/105 OK** (semente nova; uma rodada repetida sobre semente já usada falha só o
  respec, que já tinha sido feito — não é regressão).
- `scripts/ux/checar-arvore-responsiva.mjs`: **250/250 OK** (herói e missão, paisagem/retrato/computador).
- **Asserção ajustada** (`checar-arvore.mjs`): antes "≥ 200 selos desenhados, nenhum repetido". Agora a marca de cada nó
  é o ícone **ou** o selo (nunca os dois, nunca nenhum), as 208 marcas sem repetição, ≥ 80 nós com ícone, caminho de
  herança sem ícone, todo ícone da teia responde `image/webp`, e a carta de Vida Falsa mostra o ícone (256 px natural,
  ≥ 72 px na tela). Mesmo espírito: nenhuma técnica parece com outra.
- pytest focado (árvore ×9, hub/técnicas, CSP de estilo, cota de estáticos, peso do front, mesa/entrega, arte):
  **273 passaram**. `ruff check .` limpo. `scripts/catraca.py` rc=0 (54 funções acima de 12, como na base; mypy 0).
- Capturas: `/tmp/telas-ci/arvore-icones/` (`arvore-*`, `arvore-carta-*`, `arvore-missao-*` em 360×640, 412×892 e
  1366×768) e `/tmp/telas-ci/arvore-icones/responsiva/` (`heroi-*`, `missao-*`).

## Divergências do brief (para o corpo do PR)

- O brief pedia a ligação em `static/arvore.js`/`.css`; para não pedir arquivo que não existe, quem diz se há ícone é
  o servidor (campo `icone` no nó, `app/arvore_tela.py`, 1 função). Teste novo: `tests/test_arvore_icones.py`.
- As regras do #433 (foto no centro, carta escura) **não estão na base `b5d204d`** (o medalhão ainda diz GUILDA e a
  carta é pergaminho). A mudança daqui fica no miolo do nó e na caixa da arte da carta; ao rebasear sobre o #433,
  conferir `arteDaCarta`/`seloDaCarta` e a regra `.arv-carta-arte[data-icone]`.
- Peso: os 82 ícones à vista baixam juntos quando a teia abre (~600 KB, fora da primeira tela, cache longo). Se o
  celular sentir, o próximo passo é uma versão de 128 px para o nó e a de 256 só na carta.
