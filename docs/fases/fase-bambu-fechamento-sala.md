# Fase: fechamento da mesa em jogo (Plano de Correção do Bambu, Frente B, cartões 140/11)

Branch `caju/bambu-fechamento-sala` (conta 2, worktree `rpg-f3-conta2-ux`). **Sem push e sem PR**: a mesa publica.
Resumo da entrega: `RESUMO.md` na raiz.

## Defeito (Corrida 1, 24/12, mesa Sinos)

Anfitriã sem "encerrar para todos"; abandonar transfere a anfitriã; quem assume não tem aviso no saguão, só na
crônica de dentro; só a convidada promovida fecha a mesa (consolidado D23; plano, itens B2 e B3).

## Causa

- `app/grupo_convites.py:238` (`sair`): só fecha para todos com a mesa em `lobby` (PR #370).
- `app/grupo_convites.py:260`: com a campanha `ativo`, a saída da anfitriã passa a mesa ao próximo assento.
- Não havia outro fim pela anfitriã: `sozinho("encerrar")` (`:298`) só vale com 1 jogador; a pausa por inatividade
  (`grupo_mesa.py::_fechar_paradas`) nunca encerra. Os outros seguiam `aceito`, presos à mesa única.
- O aviso da troca era só `_mensagem(...)` da crônica (`:264`); `/api/grupos` não tinha nada para quem assumiu.

## Checkpoint

- [x] Diagnóstico e reprodução: `tests/test_bambu_fechamento_sala.py`, 8/8 vermelhos (commit `820bb121`).
- [x] Servidor: `POST /api/grupos/{id}/encerrar` + `anfitriaoPassou` (commit `a3fa2f64`); 8/8 verdes, ruff e catraca limpos.
- [x] Tela: "Encerrar para todos" ao lado de "Sair da mesa" (só anfitriã, em jogo) e selo "Agora você é o anfitrião"
      em Aventuras (commit `f34f9024`, texto de jogador, separado).
- [x] Checador de tela `scripts/ux/checar-mesa-encerrar.mjs`: 72/72 OK (3 tamanhos × claro/escuro), commit `bc7bcc19`.
- [x] Vizinhança: 220 passed; ruff limpo; catraca exit 0. `RESUMO.md` escrito.
- [ ] Mesa: revisar o diff, decidir a divergência abaixo com o Erick, abrir o PR e marcar B2/B3 no mapa com o número.

## Divergência a nomear no PR

O PR #370 deixou "a saída do anfitrião no meio da campanha segue passando a mesa ao próximo assento" como decisão
separada com o Erick. Esta fase **não** muda isso: `sair` segue transferindo. Ela **acrescenta** o "Encerrar para
todos", que o critério de pronto da Frente B pede ("anfitriã encerrando pra todos"). Se o Erick preferir que sair já
feche para todos, o caminho novo é o mesmo `encerrar_para_todos`.
