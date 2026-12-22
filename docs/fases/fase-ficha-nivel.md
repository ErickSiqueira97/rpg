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

- [ ] Globais `fichaAventuraId`/`fichaAventuraMundo` guardados a cada
  `preencherFichaAventura` (linhas idênticas às do #376 — padrão irmão, base sem ele).
- [ ] `#subir`: mira `fichaAventuraId || fichaAtual.id`; `fichaAtual` só é atualizado se
  for o mesmo herói; o diálogo redesenha com a ficha nova; painel solo só refresca quando
  o alvo é o `fichaAtual` (e há `sagaId`); aviso **dentro** da ficha
  (`#ficha-aventura-subir-aviso`), escrito por último; erro idem.
- [ ] Corpo: guarda no `fichaAtual = atualizada`; sucesso/erro também **dentro** da ficha
  (`#ficha-aventura-corpo-aviso`).
- [ ] Retrato: guarda no `fichaAtual = atualizada`.
- [ ] `index.html`: os dois avisos novos + bump de `app.js?v=113` → `?v=114`.

## Verificação

- [ ] Checador novo `scripts/ux/checar-ficha-nivel.mjs` (modelo do `checar-rito.mjs`):
  solo (sobe, aviso dentro, ficha redesenha, gravado confere), mesa positivo (ficha de B
  exibida, A é o `fichaAtual`: quem sobe é B, A intacto), mesa negativo (ficha de outra
  conta: 404 dentro da ficha, ninguém muda), corpo e retrato na mesa (alvo certo e
  `fichaAtual` não troca). Rodado **antes** da correção (prova) e depois (verde).
- [ ] Testes do endpoint `tests/test_subir_nivel.py` (o `/subir` só tinha o caso 403 de
  personagem adormecido): sobe +2 e desarma; sem pendente → 400; atributo no teto → 400;
  outro dono → 404; atributo inválido → 400.
- [ ] pytest focado + vizinhança, `ruff check`, `python scripts/catraca.py` — exit 0.
- [ ] Push SSH, PR não-draft (corpo em linguagem de jogador, relação com o #376 nomeada),
  op na fila.
