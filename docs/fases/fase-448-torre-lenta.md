# Cartão 448: a Torre lenta (18 s no "Ataco o guardião")

Documento vivo da frente. Branch `caju/cartao448-torre-lenta`, base `main` `fa4aac52`. Sasa (perfil padrão).

## Relato

O Wendel mediu 18 s entre clicar "Ataco o guardião" no 6º andar da Torre Infinita e a ação resolver.
Hipótese da mesa: o turno espera a narração do LLM, e os slots lentos (Gemma, 14–20 s, timeouts) viram a latência do botão.

## Medição (antes)

Script fora do repo (`/tmp/medir448/medir448.py`): app de teste, sqlite, herói nível 4 no 6º andar, ataque repetido.
Motor = `torre_motor._turno`; persistência = `torre_motor._gravar` + registros do serviço; narrador = `Narrator._gather`
(o falso é instantâneo; o atraso emula o slot lento).

| Slot emulado | Motor (mediana) | Persistência (mediana) | Narrador (mediana) | Botão livre (mediana) |
|---|---|---|---|---|
| 0 s | 2,9 ms | 0,8 ms | 0,1 ms | 10,1 ms |
| 15 s | 20,6 ms | 4,7 ms | 15.032 ms | 15.183 ms |

Confirmado com números: o botão = motor + persistência + narrador, e o narrador é > 99% do tempo.
O prazo do narrador é `NARRADOR_ORCAMENTO_SEGUNDOS` (20 s) mais a moderação de saída: os 18 s do Wendel cabem nele.

## O que mudou

- `app/torre_servico.py::agir`: o motor resolve e grava (como antes, na trava), e a resposta sai já com `narracao: null`
  e `subida.narrando: true`. A cena é escrita numa tarefa (`_narrar`: mesmo `torre_narracao.narrar`, mesma cobrança,
  mesma reserva) e gravada na trilha. Erro inesperado na cena vira a reserva do motor (antes: 500 no botão).
- Ação nova `POST /api/torre/subidas/{id}/narracao`: espera a cena em escrita (com `shield`: quem desiste não cancela)
  ou lê da trilha.
- A ação seguinte espera a cena anterior entrar na trilha (ordem relato → narração e a "Última cena" do prompt).
- Log do servidor: `torre turno ... espera motor persistencia resposta` e `torre narracao ... narrador`, no mesmo logger
  da linha `turno` do solo. Nada na tela do jogador.
- `static/torre.js`: o Agir solta com o resultado do motor; o log mostra "O narrador está escrevendo…" (role=status)
  até a cena chegar. Resposta atrasada não pisa numa vista mais nova (contador `vez`).

## Medição (depois)

| Slot emulado | Motor (mediana) | Persistência (mediana) | Narrador (mediana) | Botão livre (mediana) | Cena na tela |
|---|---|---|---|---|---|
| 0 s | 29,7 ms | 3,8 ms | 0,1 ms | 75,5 ms | 89,7 ms |
| 15 s | 6,7 ms | 1,4 ms | 15.016 ms | 25,3 ms | 15.070 ms |

(Máquina dividida com outras sessões: os ms do motor variam entre rodadas; a ordem de grandeza não.)

## Divergência do plano

- O pedido era corrigir no mecanismo compartilhado do turno para as missões ganharem junto. **Nas missões a separação
  não é segura**: o turno solo (`Narrator._turno`) chama o árbitro (IA) ANTES do motor para decidir a intenção, e grava
  o mundo DEPOIS da cena, com o patch do narrador aplicado (`etapas.montar_mundo(patch_narrador=...)` → `save_turn`).
  Não há turno mecânico completo para gravar antes da narração. O solo já manda a mesa de dados (`evento dados`) antes
  da prosa no SSE. A Torre é o único caminho em que o motor grava antes e o narrador não muda nada (o patch é ignorado);
  a Torre em grupo não chama narrador. A correção ficou no serviço da Torre.
- A cena em escrita vive no processo (`shortcut:` comentado): o servidor roda 1 worker.

## Gates

- [x] ruff check: limpo
- [x] catraca: 54 funções acima de 12 (sem piora), mypy do motor 0 erros
- [x] testes novos: `tests/test_torre_botao_448.py` (3), `tests/js/cartao448-torre-cena-depois.test.mjs` (3)
- [x] torre + vizinhança: 386 py (1 ajustado: `test_cartao430` lê a cena pela ação nova), JS 778/778
- [x] `scripts/ux/checar-torre.mjs` em Chrome real, 360×640, 412×892, 1366×768: 57 OK, 0 falha
- [ ] CI 16/16 (a mesa abre o PR)
