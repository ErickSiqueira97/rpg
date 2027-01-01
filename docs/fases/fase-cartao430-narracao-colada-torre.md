# Cartão 430: narração colada depois do #839

Branch `caju/cartao430-narracao-colada-torre`, base `c6ebd12` (main, #826). Frente da Narração.

## O que o #839 cobriu

`sem_markdown` no começo de `limpar_prosa` e na leitura do histórico (`db.get_saga`). Com isso, `a**Maíra**responde`
vira `a Maíra responde` no solo, na mesa e no duelo, que depois passam por `separar_nomes_colados`.

## O que ficou de fora (causa)

1. **Torre (cartão 392).** `torre_narracao._prosa` chama só `limpar_prosa`. Nunca passa por `separar_nomes_colados`
   (nem pelo `separar_frases_coladas` que mora dentro dele). Nome colado sem markdown (`encontraMaíraperto`,
   `eAnabelavança`) e frase colada (`recua.O guardião`) chegavam assim à tela da Torre. É o único caminho de narração
   do modelo sem o separador (`grep parse_narration app/`).
2. **Markdown depois de pontuação.** `sem_markdown` só punha espaço quando o marcador encostava numa letra:
   `pausa.**Maíra** ergue` virava `pausa.Maíra ergue`. No solo e na mesa o `separar_frases_coladas` consertava depois,
   mas na Torre e no histórico relido (`db.get_saga`, que não separa frases) a frase ficava grudada.

## Correção

- `app/torre_narracao.py`: a prosa da Torre passa por `separar_nomes_colados(limpar_prosa(...), nomes_da_cena(antes,
  mundo, extras=(herói,)))`, igual à mesa.
- `app/prosa_limpa.py::sem_markdown`: marcador de ênfase logo depois de `. , ; : ! ? …` também ganha o espaço antes.

## Testes

- `tests/test_cartao430_narracao_colada.py`: casos de `sem_markdown` depois de pontuação (e os que já funcionavam), e um
  turno da Torre com narrador que manda nome e frase colados.
- Gates locais: `ruff check .` e `python scripts/catraca.py` verdes; os casos puros de `sem_markdown` (430 e 399)
  conferidos à mão. A suíte com app (httpx/fastapi) roda no CI.

## Fora deste cartão

- Palavras comuns coladas que não são nome conhecido (`vocêentra`) não têm como ser separadas com segurança.
- Cartão 429 (narrador se perde sob carga) é outro defeito.
