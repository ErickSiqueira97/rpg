# Entrar no site sempre pousa no saguão

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/entrada-saguao`, base `main` `c95c7256`.
Relato do Erick (20/12): ele toca em "Início", sai da missão e, na entrada seguinte, está dentro dela de novo.

## Causa raiz (conferida no código)

1. `abrirJogo()` reabria sozinho a missão apontada por `localStorage.sagaId`, sem passar pelo saguão.
2. `abrirSaga` grava esse ponteiro e o botão Início não o limpa: sair para a cidade só valia até a próxima carga.
3. `perguntarRetomar` sem diálogo funcional respondia "continuar", ou seja, entrava na missão sem perguntar.

## Plano

- `abrirJogo` termina sempre em `mostrarLobby()`. A missão salva espera em "Em andamento".
- `perguntarRetomar` sem diálogo, sem `showModal` ou sem resumo responde "fechar".
- Os botões "Continuar" (`abrirSaga(id, { retomando: true })`) ficam como estão.
- Nada no servidor, nas mesas em grupo nem no CSS.

## Aceite

- Com `sagaId` salvo e missão em andamento, a entrada termina no saguão e não chama `abrirSaga`.
- "Continuar" no cartão mostra "Missão salva" e abre a missão com o rascunho intacto.
- Sem diálogo funcional, ninguém entra nem abandona a missão sem escolher.
- Testes do brief verdes, primeira tela ≤ 240 KB, catraca com exit 0.

## Desvios do brief (para o corpo do PR)

- **Dois testes exigiam o defeito** e mudam junto: `tests/test_ajustes_retomar.py` (o brief dizia que não mudaria;
  os testes de servidor dele ficam intactos, só muda a asserção de tela) e `tests/test_api.py`. Nenhum ficou mais
  fraco: agora proíbem `abrirSaga(` em `abrirJogo`, e os dois falham com o `app.js` antigo.
- **Dois scripts de navegador dependiam da retomada na entrada**: `scripts/ux/checar-termo-a1.mjs` (roda no CI) e
  `scripts/ux/checar-jogo.mjs` (não roda no CI). Passam a abrir a missão de forma explícita; as conferências antigas
  continuam e cada um ganhou a conferência de que a entrada pousa no saguão.

## Escolhas

- `escolherSaga` saiu: o boot era o único chamador.
- A gravação e as limpezas de `localStorage.sagaId` ficaram como estavam. Ninguém mais lê o ponteiro, então o Início
  não precisa limpá-lo.

## Limites conhecidos

- **Diálogo indisponível, segundo toque:** `abrirSaga` marca a missão como "já perguntada" antes de tratar "fechar".
  O primeiro "Continuar" fica no saguão e o segundo, na mesma aba, entra sem perguntar. O mesmo vale depois do "×",
  como já era. Sem isso, um aparelho sem diálogo nunca mais abriria a missão. Mantido.
- **`checar-jogo.mjs` já estava defasado antes desta frente:** a conta de `semear.py` não aceita o termo e, com o termo
  aceito, o script para ao preencher `#texto` (invisível). A base para no mesmo ponto. Os trechos que mudei nele ficam
  depois dessa parada e **não chegaram a rodar por ele**; a sonda abaixo cobriu os mesmos comportamentos.

## Passos

1. [x] Documento da fase.
2. [x] Testes falhando pelo motivo certo (com o `app.js` antigo: 6 de 6 no teste JS novo e 2 em pytest).
3. [x] Correção em `static/app.js`.
4. [x] Scripts de navegador.
5. [x] Verificações e checkpoint final.

## Checkpoint final

Arquivos tocados: `static/app.js`, `tests/js/entrada-saguao.test.mjs` (novo), `tests/test_ajustes_retomar.py`,
`tests/test_api.py`, `scripts/ux/checar-termo-a1.mjs`, `scripts/ux/checar-jogo.mjs` e este documento.
Nada em `app/`, CSS, HTML ou mesas em grupo.

| Verificação | Resultado |
| --- | --- |
| Testes JS do repo (`node --test tests/js/*.test.mjs`) | 268 passaram, 0 falharam (6 novos) |
| Pytest do brief, com `test_api.py` e `test_peso_do_front.py` | 42 passaram, 0 falharam |
| Demais testes Python que leem o front | Varredura local interrompida pelo coordenador (VM saturada pelas frentes paralelas) depois da bateria do brief verde; a suíte completa roda no CI deste PR |
| Primeira tela | 234,2 KB (teto 240) |
| `python scripts/catraca.py` | exit 0, `docs/catraca.json` intacto |
| `checar-termo-a1.mjs` no Chromium (360×640, 412×892, 1366×768) | 33 de 33 |
| Sonda descartável do relato no Chromium, mesmas 3 telas | 27 de 27; na base, falha logo na entrada |

A sonda (fora do repositório) tocou em Continuar, "×", Continuar, escreveu um rascunho, tocou em Início, recarregou,
voltou à missão com o rascunho intacto e recarregou de dentro dela: toda entrada pousou no saguão.

Não rodado aqui: a suíte completa do pytest e os demais jobs do CI. Sem push e sem PR, como pedido.
