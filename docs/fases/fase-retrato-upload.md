# Retrato enviado pelo jogador não salva + encaixe ruim (produção, 20/12/2026)

Fonte da verdade do andamento. Branch `caju/retrato-upload`, base `66b7764` (main).

## Defeito

Relato do Erick jogando em produção: Ficha do herói → "Retrato e corpo" → "Enviar a imagem do seu herói" →
enviou uma foto → **a foto não salvou** (a ficha continua com "Gravura da raça (padrão)"). E o encaixe da foto
no arco da carta "ficou horrível".

## Onde mora

- `static/retrato.js::montarSeletor` (input file) e `::imagem` (desenho do upload na carta).
- `static/app.js::enviarRetrato` (checa 2 MB no cliente e manda o `File` cru) e `::preencherFichaAventura`
  (callback do seletor; erro e sucesso vão para `say()`). A ficha abre como `<dialog>` modal, tanto pela
  missão quanto pelo botão "Ficha" do hub (`grupo-ferramentas.js::abrirFichaDe`).
- Servidor: `app/rotas_personagens.py::_rota_retrato` → `app/portraits.py::save_upload` → `update_character`.

## Causa raiz (provada)

**Foto de celular tem mais de 2 MB: o cliente recusa antes de enviar e escreve o erro em `#status`, que fica
atrás do `<dialog>` modal da ficha — nada é enviado, nada é dito e a ficha segue na gravura padrão.**

Evidência (navegador real, Chromium + servidor local em modo falso, 412×892, roteiro
`tmp-testes/retrato-e2e/repro.mjs`, hub → `abrirFichaDe` → "Retrato e corpo" → `setInputFiles`):

| Foto | POST /retrato | `ficha.retrato` no servidor | Ficha depois | `#status` | `#status` visível sobre o modal |
| --- | --- | --- | --- | --- | --- |
| `rosto.jpg`, 30 KB | 200 | `upload` | foto na carta (também ao reabrir) | "Retrato atualizado." | **não** |
| `camera.jpg`, 7,9 MB | **nenhum** | `null` | gravura da raça | "Imagem grande demais (máximo 2 MB)." | **não** |

O servidor está correto em todos os passos do plano (`tests/test_retrato_upload.py`):
1. POST PNG cru `image/png` → 200, `ficha.retrato = {"tipo": "upload", ...}`;
2. releitura pela lista → o mesmo retrato;
3. GET `/api/retratos/<arquivo>` → 200, mesmos bytes;
4. app novo sobre o mesmo `database_path` → retrato e arquivo continuam;
5. modo banco separado: `sqlite:///` não é aceito por `resolve_database_target` (só PostgreSQL), então o passo 5
   roda com PostgreSQL de verdade no job `PostgreSQL 16 e migração` do CI (fixture `banco`, mesmo padrão de
   `test_postgresql_fase1d.py`); localmente não há PostgreSQL nem Docker e ele é pulado.

Hipóteses descartadas ou secundárias:
- **H-concorrência:** existe uma corrida real (o turno do narrador lê o herói no começo e grava a ficha inteira
  no fim com `update_character_sheet`; um upload *durante* a narração seria apagado). Não explica o relato
  (a foto da câmera nem sai do navegador) e fica registrada como achado, fora do escopo deste PR.
- **H-frente:** confirmada (acima). Além disso, mesmo no sucesso o seletor só rotula "Gravura da raça (padrão)":
  nada diz que a imagem do jogador está em uso.
- **H-tipo:** o `accept` só tem png/jpeg/webp; o iOS converte HEIC para JPEG nesse caso, mas a foto convertida
  continua com vários MB e cai na mesma recusa silenciosa.

## Plano

1. [x] Reproduzir e provar a causa (testes de API + navegador).
2. [x] Corrigir na frente: reduzir a foto no aparelho antes de enviar (canvas, lado maior ≤ 1280, JPEG) quando
   passar de 2 MB ou vier fora de PNG/JPG/WEBP; aviso do retrato dentro da própria ficha (não atrás do modal);
   o seletor diz quando a imagem do jogador está em uso.
3. [x] Encaixe: upload ancorado no topo (`xMidYMin slice`), como a gravura; sem distorcer.
4. [x] Verificação: testes focados + vizinhança, navegador nos 3 tamanhos.

## O que mudou

- `static/retrato.js`: `prepararEnvio` (acima de 2 MB ou fora de PNG/JPG/WEBP → `<img>` + canvas, lado maior 1280,
  JPEG 0,85; se ainda passar, 960 e 0,7; fundo de papel no lugar da transparência; nunca distorce, nunca aumenta).
  Arquivo pequeno no formato certo vai como está. O `<img>` respeita a orientação EXIF da foto.
  `montarSeletor`: com upload salvo, aparece a opção "Sua imagem (em uso)" marcada (tocar nela abre a troca) e o
  convite vira "Trocar a imagem do seu herói". `imagem()`: `xMidYMin slice`.
- `static/app.js::enviarRetrato` passa o arquivo por `prepararEnvio`; `preencherFichaAventura` escreve
  "Enviando…", "Retrato atualizado." ou o erro em `#ficha-aventura-retrato-aviso`, dentro do modal.
- `static/index.html`: o parágrafo do aviso (`role="status"`). `static/gravura.css`: aviso só texto (Regra 10).
- `static/ux.css`: a regra do botão do retrato que já valia na criação (`#ficha`) vale na ficha da aventura
  (`.gravura#ficha-aventura` — a classe está no próprio `<dialog>`); sem ela, duas opções encavalavam.
- O servidor não mudou (teto de 2 MB e checagem de assinatura continuam).

Resultado no navegador depois da correção (mesmo roteiro): `camera.jpg` 7,9 MB → POST 200, gravado 960×1280 em
JPEG (546 KB, imagem de ruído — foto real fica menor), aviso "Retrato atualizado." visível dentro da ficha,
seletor "Gravura da raça (padrão)" + "Sua imagem (em uso)"; reabrir mantém. Arquivo ilegível de 3 MB → aviso
"Não deu para ler esta imagem…" visível, nada gravado. Selfie 9:16: antes a cabeça saía pelo topo do arco;
depois inteira, em 360×640, 412×892 e 1366×768.

## Fora do escopo (achados)

- Corrida do turno × retrato (H-concorrência acima): `narrator.py` grava a ficha inteira lida no começo do turno.
- `say()` em qualquer outro fluxo aberto dentro de um `<dialog>` modal tem o mesmo problema de aviso invisível.
- O ajuste `AJUSTE_RACA` (zoom/x/y) não foi reaproveitado no upload: é por raça, está vazio e não há dado por
  foto; um enquadramento manual pelo jogador seria feature nova (gate criativo).

## Checkpoint

- Passo 1 concluído (`6b3d91b`): `tests/test_retrato_upload.py` (3 testes × SQLite/PostgreSQL) +
  `.github/workflows/ci.yml` passa a rodar o arquivo no job PostgreSQL.
- Passo 2 concluído (`5d359af`): redução no aparelho, aviso dentro da ficha, "Sua imagem (em uso)";
  `tests/js/retrato-envio.test.mjs`; `tests/js/dom-minimo.mjs` ganhou `appendChild`.
- Passo 3 concluído (`24afc12`): `xMidYMin slice` + regra do seletor na ficha da aventura.
- Passo 4 concluído:
  - pytest (venv-verif, TMPDIR em tmp-testes): `test_retrato_upload`, `test_arte`, `test_criacao_etapas`,
    `test_ux3_saguao`, `test_design_d4`, `test_novato_fluxo`, `test_mesa_cosmeticos`, `test_ux5_icones`,
    `test_peso_do_front`, `test_paleta_fixa`, `test_feedback_jogadores`, `test_rankings_vitrine`,
    `test_limite_personagens`, `test_admin_fichas` → **120 passed, 3 skipped** (os 3 são o modo PostgreSQL,
    que roda no job do CI).
  - `node --test tests/js/*.test.mjs` → **278/278**. `ruff check app` limpo. `scripts/catraca.py` exit 0
    (55 funções acima de 12, mypy 0, sem subir teto). `scripts/ux/checar-ci.mjs` → "Tudo certo".
- Passo 5 concluído — merge de `origin/main` (`fb3bfb7`, 7 commits sobre `66b7764`):
  - `static/app.js`, `index.html`, `ux.css`, `gravura.css`: auto-merge sem conflito. Conferido linha a linha
    que todo acréscimo desta branch sobreviveu (`prepararEnvio` em `enviarRetrato`,
    `#ficha-aventura-retrato-aviso` em `preencherFichaAventura` e no HTML, regras do seletor/aviso no CSS);
    `retrato.js` não foi tocado pela main.
  - `.github/workflows/ci.yml`: único conflito. **Decisão:** o job `PostgreSQL 16 e migração` da main nova
    ainda roda uma **lista fechada** de arquivos (sem xdist, de propósito, por dividirem o mesmo banco), então
    fiquei com o texto da main e acrescentei só `tests/test_retrato_upload.py` à lista. O comentário da main
    "os três arquivos" virou "os quatro arquivos" para continuar verdadeiro. O job principal da main
    (`pytest -n auto --dist loadfile`) já coleta o arquivo novo no modo SQLite.
  - Reverificação (venv-verif, TMPDIR em tmp-testes): mesma lista de 14 arquivos do passo 4 →
    **120 passed, 3 skipped** (os 3 = modo PostgreSQL, só no CI); `test_retrato_upload` + `test_arte` +
    `test_criacao_etapas` sob `-n auto --dist loadfile` → 13 passed, 3 skipped. `node --test
    tests/js/*.test.mjs` → **282/282** (a main trouxe 4 novos). `ruff check app` limpo. `scripts/catraca.py`
    exit 0 (55 funções acima de 12, mypy 0, sem subir teto; precisa do `bin` do venv no PATH para achar o
    `ruff`). `scripts/ux/checar-ci.mjs` → "Tudo certo" (com `NODE_PATH` apontando para
    `tmp-testes/pw/node_modules`).
- Pendente para o coordenador: push, abrir o PR, conferir CI 16/16 (inclui o modo PostgreSQL do teste novo) e
  playtest no celular com uma foto real da câmera.

## Rodada de 21/12/2026 — CI vermelho em Python 3.12/3.13 (PR #325, head `cf765f6`)

### Diagnóstico

Nos dois ciclos do CI só o passo `pytest` falhou (3.12 e 3.13); JS, telas, lint, PostgreSQL e docker verdes. O log
bruto do Actions exige admin (403), então o nome do teste veio da reprodução local, não do log: os 128 arquivos de
teste que leem o front ou o retrato, no head do PR → **1 falha, 1361 passed, 3 skipped**.

| Teste | Erro | Classificação |
| --- | --- | --- |
| `tests/test_criacao_livre_celular.py::test_botao_do_retrato_cobre_a_miniatura` | `assert None` na busca por `#ficha .retrato-opcao {… overflow: hidden` em `ux.css` | **bug da branch** |

**Causa:** para a regra do botão valer também na ficha da aventura, o passo 3 trocou `.gravura #ficha .retrato-opcao`
por `:is(.gravura #ficha, .gravura#ficha-aventura) .retrato-opcao`. O estilo calculado era o mesmo, mas a regra
literal da criação, que o teste cobra, sumiu do arquivo. O arquivo de teste não estava na lista de vizinhança da
rodada anterior, por isso passou despercebido.

**Prova de que não é ambiental:** o mesmo arquivo passa (3 passed) nas bases limpas `fb3bfb7` e `3356093`, e o CI das
duas está verde em 3.12 e 3.13. Nenhuma falha ambiental encontrada.

### Atualização contra a main

Merge de `origin/main` em `8db7995` (a main andou além de `3356093`: entraram #346, #347, #328, #318, #340, #339,
#341, #321 e #349). **Nenhum conflito**, nada resolvido à mão. A atualização **não resolveu** a falha: ela persistiu igual
depois do merge.

### Correção

`static/ux.css`: os seis `:is(...)` viraram listas de seletores por extenso (mesma especificidade, mesmas
propriedades). Nenhum teste foi alterado. `app/rotina.py` e `app/contratos.py` não foram tocados pela correção.

### Divergências desta rodada

- **Publicação sem o merge da main:** o merge local arrasta 187 arquivos, entre eles `ci.yml` (o conector dá 403) e um
  `.webp` (o `push-files` só aceita UTF-8). Vai só `static/ux.css` + este documento, aplicados sobre `cf765f6`. O merge
  simulado dessa versão com a main `8db7995` deu a mesma árvore testada aqui (`c4b6781c`, antes deste documento).
- O PR continua "behind" até alguém usar "Update branch" no GitHub.
- **Pendência antiga do `ci.yml`:** `tests/test_retrato_upload.py` ainda não está na lista do job PostgreSQL. No CI ele
  roda só com SQLite; o modo PostgreSQL segue sem execução.

### Placares locais (árvore com a main `8db7995`)

- pytest, 130 arquivos que leem o front ou o retrato (`-n 4 --dist loadfile`): **1466 passed, 3 skipped** (os 3 = modo
  PostgreSQL). Na versão publicável, sem a main: 396 passed, 3 skipped nos arquivos de `ux.css`/retrato.
- `node --test tests/js/*.test.mjs`: **282/282**. `ruff check app` limpo. `scripts/catraca.py` exit 0 (54 funções
  acima de 12, mypy 0). `scripts/ux/checar-ci.mjs`: "Tudo certo".
- Suíte completa e Python 3.13: só no CI.

### Pendente para a mesa

CI verde no head novo, "Update branch" se o merge exigir, tirar o PR de draft e o playtest com foto real da câmera.
