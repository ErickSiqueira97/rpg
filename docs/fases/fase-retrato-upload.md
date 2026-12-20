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
