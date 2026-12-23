# Fase — Ficha: o botão "Subir de nível" mira o herói exibido (e a varredura do diálogo)

Frente irmã da do rito de estágio (PR #376). Relato-base: a frente do rito provou que o
diálogo da ficha (`#ficha-aventura`) é o mesmo no solo, na mesa em grupo e no duelo, mas
ações dele miravam o `fichaAtual` do fluxo solo — o clique agia em OUTRO herói, com a
confirmação atrás do diálogo. O #376 corrigiu o rito; esta frente varre o diálogo inteiro
e corrige o que restou doente, no mesmo padrão.

## Varredura do diálogo `#ficha-aventura` (base `0e5dca8a`, antes da correção)

| Ação | Mira | Confirmação | Veredito |
| --- | --- | --- | --- |
| Fechar (`#fechar-ficha-aventura`) | navegação (fecha o diálogo) | — | certa |
| Retrato (seletor, `preencherFichaAventura`) | herói **exibido** (`ficha.id` do closure) | **dentro** da ficha (`#ficha-aventura-retrato-aviso`) | **defeito parcial:** no sucesso, `fichaAtual = atualizada` **sem guarda** — exibir a ficha de outro herói e trocar o retrato dele troca em silêncio o herói do fluxo solo |
| Corpo (radios `corpo-aventura`) | herói **exibido** (`ficha.id`) | `say()` — o `#status` fica **atrás** do diálogo modal (sucesso e erro) | **defeito:** confirmação/erro invisíveis + o mesmo `fichaAtual = atualizada` sem guarda |
| Abrir inventário (`#ficha-abrir-inventario`) | navegação (fecha e vai à aba Inventário da mesa) | — | certa |
| **Subir de nível** (`#subir` + `#asi`) | **global do solo** (`fichaAtual`): `if (!fichaAtual) return;` morre em silêncio; posta em `/api/personagens/<fichaAtual.id>/subir` | `say()` atrás do diálogo; a celebração comemora o herói errado | **defeito principal:** na mesa/duelo, o botão aparece pela ficha exibida (`pendente` dela) mas sobe o nível de outro herói |
| Rito (`#rito`) | global do solo | `say()` atrás do diálogo | doente nesta base — **correção já existe no PR #376** (frente dona); fora desta frente, relação nomeada no corpo do PR |

O servidor está são nos dois endpoints: `/subir` e `/rito` são do dono
(`store.get_character(user.id, ...)` → 404 pra ficha de outro) e `apply_asi` exige
`pendente`, valida atributo/teto e desarma o pendente. O defeito é todo de cliente.

## Correção (padrão do #376)

- [x] Globais `fichaAventuraId`/`fichaAventuraMundo` guardados a cada
  `preencherFichaAventura` (linhas idênticas às do #376 — padrão irmão, base sem ele).
- [x] `#subir`: mira `fichaAventuraId || fichaAtual.id`; `fichaAtual` só é atualizado se
  for o mesmo herói; o diálogo redesenha com a ficha nova; painel solo só refresca quando
  o alvo é o `fichaAtual` (e há `sagaId`); aviso **dentro** da ficha
  (`#ficha-aventura-subir-aviso`), escrito por último; erro idem. A celebração comemora o
  herói que subiu de verdade.
- [x] Corpo: guarda no `fichaAtual = atualizada`; sucesso/erro também **dentro** da ficha
  (`#ficha-aventura-corpo-aviso`).
- [x] Retrato: guarda no `fichaAtual = atualizada`.
- [x] `index.html`: os dois avisos novos + bump de `app.js?v=113` → `?v=114`.

## Achado extra da varredura (na mesma ação do retrato)

O seletor de retrato monta o id da gravura com o corpo do herói (`racaComArte` →
`"humano-feminino"`), mas o servidor (`app/portraits.py::is_gallery_id`) só aceitava o id
puro — **herói de corpo diferente do da arte da raça recebia 400 "Retrato da galeria
inválido." ao aplicar a gravura da própria raça**. A leitura/desenho sempre aceitou o
sufixo; a escrita passou a aceitar o mesmo contrato (base precisa ser raça de verdade;
sufixo só `masculino`/`feminino`). Provado pelo checador (o clique na gravura falhava com
o 400 antes, com o alvo já certo) e por `tests/test_retrato_galeria.py`.

## Verificação (placar final)

- [x] Checador novo `scripts/ux/checar-ficha-nivel.mjs` (modelo do `checar-rito.mjs`):
  **antes da correção: 9 FALHA(S)** (na mesa, quem subia era o herói A do fluxo solo; o
  diálogo trocava de ficha sozinho; nenhum aviso dentro da ficha; a gravura dava 400).
  **Depois: TUDO OK — 27/27** em 360×640, 412×892 e 1366×768 (solo, mesa positivo com
  segundo herói do mesmo dono, mesa negativo com ficha de outra conta, corpo e retrato).
  Prints em `~/workspace/orquestracao-claude/prints-ficha-nivel/`.
  Semente: o plano de teste só tem 1 vaga — o segundo herói entra como cópia da linha no
  banco e a conta vira Pro (`pro_ate` futuro), o estado real de quem tem 2+ heróis ativos;
  sem isso ele nasce "adormecido" e o servidor recusa as escritas (403).
- [x] Testes do endpoint: `tests/test_subir_nivel.py` **6/6** (o `/subir` só tinha o caso
  403 de personagem adormecido) e `tests/test_retrato_galeria.py` **12/12**.
- [x] Vizinhança: pytest **208 passed + 3 skipped** (ficha/personagens/retrato/grupo/
  duelo/mesa/inventário); JS `node --test tests/js/*.test.mjs` **297/297**.
- [x] `ruff check` limpo; `python scripts/catraca.py` **exit 0**.
- [x] Push SSH, PR não-draft (corpo em linguagem de jogador, relação com o #376 nomeada),
  op na fila.

## Cura 22/12/2026 — rebase na main `59c3473`

- [x] Rebase dos dois commits da frente sobre a main `59c3473`; o bump velho `app.js ?v=115`
  (a main já está em 115) foi descartado.
- [x] Conflito único em `static/index.html` (bloco "Retrato e corpo"): a main (#369) trocou o
  `fieldset` do corpo pela pílula segmentada. União: fica a pílula da main e entra o
  `<p id="ficha-aventura-corpo-aviso">` desta frente logo abaixo. `app.js` e `portraits.py`
  mesclaram sem conflito.
- [x] Pin: `app.js ?v=116` (esta frente muda o conteúdo do app.js) em `index.html` e em
  `tests/test_ajustes_turno_v98.py`. O #376 e o #391 curados também nascem 116 — quem mergear
  depois sobe.
- [x] Checador adaptado à Ficha da main: o seletor `.retrato-opcao` saiu da Ficha (#369 —
  agora é "✎ Editar foto" + "Usar a gravura da raça"). O passo do retrato agora envia uma
  foto no herói exibido e depois volta à gravura — que manda `raca:humano-feminino`, o id com
  sufixo de corpo que o `is_gallery_id` desta frente aceita (provado ponta a ponta). Mesmas
  asserções de antes (aviso dentro da ficha, fichaAtual intacto) + 4 novas: **TUDO OK 31/31**.
- [x] pytest da área **84 passed + 3 skipped**; `ruff check` limpo; `catraca.py` **exit 0**.
