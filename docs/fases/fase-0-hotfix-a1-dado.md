# Fase 0 — Hotfix A1 + dado peça única

Documentação da fase (Plano Master de Execução, 19/12/2026, regra 2). Esta doc é a fonte de verdade do
andamento: quem continuar a fase lê daqui e do último checkpoint no PR, e segue do "próximo passo".

## Objetivo

Um PR só com as duas dores vivas da mesa:

1. **A1 — termo de conduta.** O modal de aceite aparece na primeira ação recusada, sem recarregar; todo aviso
   de bloqueio tem um botão que abre o modal; aceitar destrava na mesma sessão (e a ação recusada segue).
2. **Dado como peça única.** O resultado do motor aparece uma vez só (hoje aparece 3×: faixa do passo,
   destaque sobre a mesa e o cartão, mais a linha do motor no registro), sem caixa dentro de caixa, e o
   número grande é a **face do dado**, não o total.

Mais: um comentário no PR respondendo a divergência 32 × 35 da Fase 2 (#287).

## Entradas

- Plano Master de Execução (19/12), seção da Fase 0 e regra transversal 10 (caixas aninhadas).
- `workspace/proactivity/correcao-pos-playtest-19-12/prompt-correcao-completo.md` (PR 1 = A1; item do dado do
  PR de UX), `relatorio-playtest.md` e `auditoria-caixas.md`: **ainda não lidos** — a pasta não está no
  repositório nem na pasta do projeto. Pedidos à Sasa em 19/12. Divergência nomeada: a fase seguiu a descrição
  do próprio plano; antes do merge, o PR é conferido contra o prompt quando ele chegar.
- Plano da Fase 2 aprovado (Claude Doc "Plano da Fase 2 do RPG") e o corpo do #287.

## Diagnóstico (lido no main `5f0e80a`)

- **A1.** `termo_conduta.VERSAO` passou a `2026-12-19`. Quem já estava com o jogo aberto (ou logou antes do
  deploy) não passa de novo por `abrirJogo`, onde o modal era pedido. A primeira ação cai no 403
  `{"codigo": "termo"}` (missão: `factory.py`; duelo: `profiles.py`; mesa em grupo: `grupo_rodada.py`) e a tela só
  mostra o texto "Aceite o termo de conduta para jogar." — sem modal, sem botão; só recarregar destravava.
- **Dado.** `static/mesa/mesa-jogo.js`: depois do lance, o mesmo resultado aparece na faixa
  (`textoDoPasso().depois`), no destaque (`mostrarDestaque`) e no item do cartão (`mostrarResumo` com
  `placarNo` + a conta "D20 · … · Total · CD · Resultado"), ao mesmo tempo. No fim do turno, a linha do motor
  (`⚔️ Ataque: 17 + 5 = 22 vs CA 15 …`) ainda entra no registro: só o teste de perícia era escondido
  (`LINHA_TESTE`). O número grande era `total`. Caixas: `.mesa-jogo` (borda + fundo) › `.mesa-faixa` (fundo +
  filete) / `.mesa-dados` › `.mesa-destaque` (borda + fundo) › selo.

## Mapa de arquivos

| Arquivo | O que muda |
|---|---|
| `static/app.js` | `api()` trata o 403 `termo`: abre o modal, aceita e repete a requisição; aviso com botão |
| `static/termo.js` | `pedir()` ganha "Agora não" (o modal deixa de prender a tela); `aviso()` com o botão "Ler e aceitar" |
| `static/gravura.css` / `ux.css` | estilo do aviso de bloqueio (folha, sem caixa extra) |
| `static/mesa/mesa-jogo.js` | peça única: face grande, faixa sem repetir resultado, cartão entra quando o destaque sai |
| `static/mesa/mesa.css` | `.mesa-jogo` sem borda/fundo (filete em cima); faixa sem caixa |
| `tests/js/*.test.mjs` | testes da peça única e do fluxo do termo no cliente |
| `tests/test_*termo*.py` | fluxo completo: conta sem aceite age (403 termo) → aceita → age na mesma sessão |
| `docs/mapa-do-que-falta.md` | marca os itens com o número do PR |

## Passos

1. [x] Ler o plano e o código; abrir o PR com esta doc (rascunho).
2. [ ] A1 no servidor: teste do fluxo completo (sem aceite → 403 `termo` em missão, duelo e grupo → aceite →
   a mesma ação passa, sem novo login).
3. [ ] A1 no cliente: `api()` intercepta o `termo`, abre o modal, repete a ação; "Agora não" deixa o aviso com
   o botão "Ler e aceitar o termo"; teste em `tests/js`.
4. [ ] Dado peça única: face grande, uma aparição por vez, linha do motor da sua rolagem fora do registro
   quando a mesa já a mostrou; teste em `tests/js`.
5. [ ] Achatar a mesa (sem caixa dentro de caixa).
6. [ ] Telas em 360×640, 412×892 e 1366×768 (script de tela), anexadas ao PR.
7. [ ] Comentário da divergência 32 × 35 (#287).
8. [ ] CI 16/16 → pronto para revisão → merge → conferir deploy e `/api/saude` → registrar no PR.

## Critérios de pronto

- Conta sem aceite entra, age, vê o modal na hora, aceita e joga na mesma sessão — teste automatizado.
- Nenhum teste existente enfraquecido, pulado ou apagado.
- Qualquer rolagem mostra o resultado uma única vez por vez na tela, com a face do dado em destaque.
- Tem caixa dentro de caixa? Não, na mesa de dados (conferido nas três larguras).
- Primeira tela ≤ 240 KB (`tests/test_peso_do_front.py`).

## Fora de escopo

O restante do PR de UX (opções → aparências, Técnicas/Diário, mapa/banner na mesa) e o PR do motor: Fase 2.
Troca da imagem do mapa (asset, aprovação visual do Erick).

## Checkpoint

- **Feito:** passo 1.
- **Falta:** passos 2 a 8.
- **Próximo passo exato:** teste de servidor do fluxo completo do termo (passo 2).
