# Fase Saguão por link: sai o código da sala, entra o link; a grade de assentos sem buraco

Branch: `caju/saguao-link-assentos`. Base: `9c70f4f` (#353), igual a `ssh/main` no início da sessão (conferido com
`git fetch` via SSH em 21/12). Quem continuar lê este arquivo e segue do "Checkpoint".

Direção do Erick (dono), 21/12 17:43–17:49, com prints: "a ideia é tirar todos os códigos de convite e entrar direto
na sala por link"; a grade de assentos da sala de "O Labirinto dos Espelhos Quebrados" mostra 4 vagas e um buraco;
o link vale também para os duelos (17:49).

## Divisão em duas frentes (dois PRs)

| PR | Branch | O quê |
|---|---|---|
| 1 (este) | `caju/saguao-link-assentos` | Parte 1 (grade), Parte 2 (link da mesa, remoção do código e do "convidar pelo nome"), o mecanismo único do link (`app/link_sala.py` + `POST /api/salas/entrar`) e a Parte 4 da mesa |
| 2 | `caju/duelo-link` | Parte 3: sala de duelo amistoso e ranqueado por link, no mesmo mecanismo, e o compartilhar na criação do duelo |

O PR 2 **reaproveita** o `app/link_sala.py` deste PR (nada de segundo sistema), então ele nasce da ponta desta branch
(empilhado) e só pode ser mergeado depois deste. Divergência do plano (que pedia o PR 2 a partir da main), nomeada.

## Parte 1: causa do buraco (com evidência)

- `static/grupo.js` monta 1 `<li>` por vaga até `d.maxJogadores`; `static/ux.css:1781-1782` dá 3 colunas à grade
  e só `[data-lugares="8"]` vira 4 colunas.
- O servidor entrega `maxJogadores = 4` para esta mesa: `TelaDaMesa._saguao` → `_lugares(campanha)` →
  `campanha.maximo` → `mesa_missoes.maximo_de_herois("labirinto-dos-espelhos-quebrados")` → `molde.herois.max`
  do dado da missão, que é **4**: `data/missoes/labirinto-dos-espelhos-quebrados.json` (`"herois": {"min": 1,
  "max": 4}`), vindo do importador `scripts/gerador/entradas/labirinto-dos-espelhos-quebrados.yaml:23`, com o
  comentário do autor: `# mesa até 8 no sistema; o enigma do reflexo fica confuso com mais de 4`.
- 4 `<li>` numa grade de 3 colunas = fileira 1 com 3, fileira 2 com 1 vaga + **buraco de 2**. Bate com o print.
- Também têm teto declarado: `caverna-dos-cogumelos-cantores` (4) e `minas-do-rei-sem-sombra` (6). As campanhas
  de grupo e as missões sem teto ficam com 8.

**Decisão (divergência do plano, nomeada):** o número 4 **não é bug da fonte**, é um teto de design declarado no
arquivo de dados da missão, com o motivo escrito, e o mesmo número já aparece no cartão da missão
("lugares", `app/aventuras.py`). Trocar para 8 seria uma decisão criativa (gate do Erick), não um conserto; não
mexi. O conserto é a grade: ela passa a desenhar **qualquer total válido (2 a 8) sem buraco**. Se o Erick quiser
8 lugares nesta missão, é uma linha no YAML do importador (`herois: {min: 1, max: 8}`) e a grade já desenha 4×2.

Colunas por total (`data-lugares`): 2 → 2; 3 → 3; 4 → 4 (uma fileira); 5 → 3+2 com a fileira de baixo
centrada; 6 → 3×2; 7 → 4+3 centrada; 8 → 4×2. Nas três telas.

## Parte 2: o link da sala

- **Token:** `secrets.token_urlsafe(18)` (24 caracteres, 144 bits), não enumerável. Mora nas colunas que já
  existem `grupos.codigo` / `grupos.codigo_expira` (sem migração nos dois bancos); o código de 6 letras morre.
- **Validade:** a mesma regra do código: 24 h, até a sala começar ou fechar. Nasce junto com a sala; se vencer com
  a sala ainda aberta, o saguão do anfitrião gera outro sozinho. Passar o anfitrião **não** troca mais o link (a
  sala é a mesma; o novo anfitrião vê o mesmo link).
- **URL:** `/?sala=<token>`. Sem login: o fluxo normal de entrar/criar conta e o token espera na URL (como já era).
- **Resolução:** `POST /api/salas/entrar {"token"}` em `app/link_sala.py`, uma rota só que pergunta a cada dono
  de sala (por enquanto a mesa; no PR 2 o duelo). A mesa: `GrupoService.entrar_link`.
  - token que não existe, ou de anfitrião que bloqueou, ou de quem foi removido → "Esse link de sala não vale."
    (neutro);
  - sala que começou → "Essa sala já começou…"; fechada → "Essa sala fechou…"; vencido → "Esse link venceu…"
    (mensagens claras, sem entrar). Quem já está na mesa e abre o link de novo vai para a mesa.
  - erros seguidos por conta continuam limitados (10 a cada 10 min).
  - entra no primeiro assento livre e já senta com o primeiro herói que serve (como o código fazia); sem herói que
    sirva, escolhe na sala. A mesa única vale (`_exigir_mesa_unica`).
- **Os dois caminhos de entrada:** (a) o link; (b) o convite de amigo (lista "Chamar o grupo" → aviso →
  aceitar → sala). Nenhum pede código nem nome digitado.

### Removido

- Cliente: a caixa `#saguao-codigo` (valor, validade, "Gerar código", "Copiar convite" do código), `codigo(d)`,
  `linkConvite(cod)`, o formulário "Convidar pelo nome" (`#saguao-nome-form`), o formulário de entrada por código
  em Aventuras (`#amigos-codigo-form`), o handler dele em `static/amigos.js` e o CSS `.mesa-codigo`.
- Servidor: `POST /api/grupos/{id}/codigo`, `POST /api/grupos/entrar-codigo`, `gerar_codigo`, `entrar_codigo`,
  `CODIGO_LETRAS`, `CODIGO_TAMANHO`, `CODIGO_NEUTRO`.

### Entra no saguão

No lugar da caixa do código: **Copiar link** + WhatsApp (o texto leva só o link) + Discord, em uma linha, só para o
anfitrião, visível desde a criação da sala.

### Limite conhecido (nomeado)

`POST /api/grupos/{id}/convidar {usuario}` continua aceitando um nome de conta: é por ele que a lista de amigos
convida (manda o nome do amigo). A tela não tem mais campo para digitar nome; travar a rota só para amigos mexe em
~25 arquivos de teste que montam mesas por nome e fica como proposta à parte.

### Achado no caminho (consertado)

Abrir a mesa pela janela da aventura deixava a sala **rolada para baixo** (331 px no 360×640): fechar a janela faz
`history.back()` e o navegador devolvia a rolagem da lista de Aventuras por cima da sala, e o `#grupo-log.focus()`
também rolava. O topo da sala (onde mora o link) ficava fora da tela. Agora a sala de espera abre no topo
(`static/aventuras.js` `abrirMesa`, `static/grupo.js` `abrir`), com o link e o "Começar" à vista.

## Parte 4: verificação

- `scripts/ux/checar-saguao-link.mjs` (novo, também no CI): nas 3 telas, o anfitrião abre a mesa pela porta da missão
  e o link já está à vista; "Copiar link" copia `/?sala=<token>`; o WhatsApp leva só o link; uma conta **sem login**
  abre o link, entra pela tela de login e cai direto na sala, sentada com o herói; o amigo convidado pela lista vê o
  aviso, aceita e cai na sala; link de sala começada e de sala fechada avisam e não entram; a mesa de 8 em 4×2, a de 4
  numa fileira e a grade de 2 a 8 lugares sem buraco; nenhuma tela pede código nem nome; nada vaza; zero erro de JS.
  O link vencido é conferido no pytest (o relógio do servidor real não anda 24 h).
- A mesa de 4 na tela usa a resposta do servidor trocada para `maxJogadores: 4` (a missão de 4 pede rank que conta
  nova não tem, e conta ADM não se cadastra por HTTP); o número 4 do servidor está em `tests/test_saguao.py`.
- CI: `CADASTRO_MAX_POR_IP` do servidor de telas subiu de 50 para 100 (o roteiro novo cria 12 contas).

## Checkpoint

- [x] 0. Doc da fase e PR aberto (#360).
- [x] 1. Backend: `app/link_sala.py`, `entrar_link`, rotas, remoção do código.
- [x] 2. Cliente: saguão (bloco do link), amigos.js (`?sala=` → `/api/salas/entrar`), Aventuras sem o formulário.
- [x] 3. Grade de assentos por `data-lugares`.
- [x] 4. Testes Python atualizados para a nova realidade + testes novos do link (focados: 109 passaram).
- [x] 5. Scripts de tela: `checar-saguao-link` (novo, tudo OK nas 3 telas), `checar-sala-espera` (tudo OK),
  `checar-aventuras` (321 OK, saída 0).
- [x] 6. `ruff check app` 0, `python scripts/catraca.py` 0 (gravado o ganho: `grupo_rotas.instalar_rotas` 36 → 32),
  `node --test tests/js/*.test.mjs` 286/286.
- [x] 7. Suíte Python completa (`pytest -n 8 --dist loadfile`): 5619 passaram, 25 puladas, 2 falharam. Uma era
  `tests/test_ux5_visual.py` (lista de botões com o `#saguao-copiar` e o `#grupo-convidar` que saíram), atualizada e
  verde. A outra é `tests/test_carga.py::test_cem_jogadores_simultaneos` (p95 < 30 s): falha igual na **main limpa**
  (`ssh/main` 9c70f4f num worktree à parte: 39,7 s) com a máquina carregada (load 5–7 com outras sessões); é ambiente,
  não o diff. O CI decide.
- [x] 8. Push (head `807b18f`), corpo do PR #360 (`~/workspace/orquestracao-claude/pr-saguao-link-corpo.md`), fila
  `merge-360-saguao-link`. Próximo: PR 2, `caju/duelo-link` (doc em `docs/fases/fase-duelo-link.md`).
