# Cartão 375 (PR #775), 2ª rodada: CI vermelho no head 1f9813b6

Run com falha: `52975772054` (pull_request, head `1f9813b6`). O passo que falhou vem da API pública `/actions/jobs/<id>`:

| job | passo que falhou |
|---|---|
| testes de tela (paineis) (`164022669844`) | **sala por link**. Não é o Aventuras 4.1, que agora passa. |
| portão do CI (`164027729825`) | consequência do de cima |

Na 1ª rodada, a sala por link nem chegou a rodar, porque o Aventuras 4.1 caía antes. O relatório anterior dizia que ela "passou no
run `52969045982`", mas isso estava errado: ela tinha sido pulada, não aprovada.

## Causa: defeito real do 375, não é o checador

- O componente único (`static/grupo.js`, função de desenho da mesa) passou a mostrar e esconder só o invólucro
  `#grupo-mesa .grupo-saguao`. Com isso, perdeu a linha que a main tinha: `lobby.hidden = d.estado !== "lobby"` (`lobby = #grupo-preparo`).
- O `#grupo-preparo` nasce com `hidden` no `index.html`, e mais nada tirava esse atributo. Resultado: **a sala de espera inteira
  ficava invisível** (título, assentos, Copiar link / WhatsApp / Discord, "Entrar com este herói"). Na tela aparecia só o status e "Fechar a sala".
- Conferi no navegador com um script de depuração, no servidor falso da porta 8796. Antes e depois de sentar, o `#grupo-preparo` dava
  `{hidden: true, display: none}`, enquanto o `.grupo-saguao` ficava visível com os 8 assentos lá dentro. O checador falhou em
  "o anfitrião aceita o próprio convite e senta", em "link à vista", na grade e em "Gerar novo link". Depois disso, caiu num `click` de 45 s
  num botão invisível.

## Correção (1 linha, `97419672`)

`static/grupo.js`: `$("#grupo-preparo").hidden = d.estado !== "lobby";` ao lado da linha que mexe no `.grupo-saguao`.
Escolhi devolver a linha em vez de tirar o `hidden` do HTML porque o `ux.css` lê o atributo (`#grupo-mesa:has(#grupo-preparo:not([hidden]))`,
largura da mesa). Sem o atributo, essa regra valeria também durante a partida.
Nenhum checador nem teste mudou.

## Gates locais (head `97419672`)

- Job paineis, os 4 passos na ordem do workflow, com servidor falso próprio (porta 8796, banco em `tmp-pytest/`, `CADASTRO_MAX_POR_IP=100`).
  Todos os scripts aceitam `BASE`, e o Aventuras também recebeu o `DATABASE_PATH`:
  - painel Aventuras (4.1): exit 0, 321 OK, 0 FALHA
  - sala por link: exit 0, 120 OK, 0 FALHA
  - Heróis e Técnicas: exit 0, 113 OK, 0 FALHA
  - Loja → Visuais: exit 0, 49 OK, 0 FALHA
- Suíte JS (`node --test tests/js/*.test.mjs`): 624/624
- pytest fora do tmpfs (`TMPDIR=~/workspace/orquestracao-claude/tmp-pytest`, `-n 3`): os 37 arquivos que leem `grupo.js`, saguão ou
  `#grupo-preparo`, mais `test_peso_do_front.py`. Resultado: 441 passed, 16 skipped (skips marcados nos próprios testes)
- `ruff check app scripts tests`: limpo
- `python scripts/catraca.py`: exit 0
- Anti-IA: nada mudou. A linha nova é JS, e esse job passou no head anterior.

## Fora daqui

- Não rodei os grupos `ci` e `duelo` dos testes de tela localmente. Os dois passaram no run `52975772054`, e a mudança só mexe no saguão da mesa.
