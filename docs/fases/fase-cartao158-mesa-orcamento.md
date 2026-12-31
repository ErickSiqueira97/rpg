# Cartão 158 — o narrador perde o fio e trava os controles da missão (o resto que o 290 deixou de fora)

Branch `claude/cartao158-mesa-orcamento` (PR #803), base `origin/main` 66e9992 (#789).

## O que já estava feito

O #634 (cartão 290, parte 1) tirou os recomeços falsos do gateway e o #636 (parte 2) trocou o aviso em prosa por um
estado próprio. O #636 registrou o que do 158 ficou de fora: o texto com prazo, o campo `retomada` e o
"orçamento único da mesa" (`app/grupo_narracao.py`), "se ainda fizer falta, entra num cartão próprio".

## Medição na main (66e9992)

Gateway de verdade (`LiteLLMGateway`), provedor simulado: o árbitro não responde e o narrador escreve, cai no meio
(perde o fio) e o próximo da fila não responde. Tempos na proporção dos de produção, em escala menor.

- **Solo** (orçamento 2 s): o turno fecha em 1,4 s. O prazo do turno já cobre árbitro e narração. Sem defeito.
- **Mesa em grupo** (orçamento 3 s): a rodada fica 4,2 s narrando. O árbitro gasta o prazo dele e a narração ganha
  outro prazo inteiro (`_cena_da_rodada`, `time.monotonic() + orcamento`). Em produção (20 s): até ~40 s, mais a
  espera da vaga, com o Agir em "Aguarde a cena" e pausa e votos recusados ("o mestre está narrando").

## Correção

`app/grupo_narracao.py`: a narração da rodada usa o mesmo `prazo` dos árbitros (`_cena_da_rodada` recebe o prazo, não
o orçamento). Sem tempo, `stream()` já recusa a chamada e a rodada fecha com a narração de reserva do que o motor
resolveu, como no solo com os dados rolados. Na abertura não há árbitro, então a narração tem o prazo todo.

## Testes

`tests/test_cartao158_mesa_orcamento.py` (2 testes): o prazo da narração não passa do prazo dos árbitros, e a mesa
com o narrador que perde o fio sai de "narrando" dentro do orçamento, com a rodada fechada. Na main: **2 falham**
(4,2 s com orçamento de 3 s). Com a correção: **2 passam** (~2 s).

Gates: pytest completo **7944 passaram, 127 pulados, 0 falha**; JS **627/627**; `ruff check .` ok;
`scripts/catraca.py` exit 0.

## O que muda e o que observar

Rodada com árbitros lentos agora fecha mais vezes pela narração de reserva, em vez de esperar mais 20 s. O
`narracaoReserva` da mesa (`dados.ia`) mede quanto.

## Fora daqui

O texto com prazo e o campo `retomada` do 158 original: o #636 decidiu que o texto do Erick não mostra prazo.
