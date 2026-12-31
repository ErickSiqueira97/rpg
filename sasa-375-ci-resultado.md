# Cartão 375 (PR #775): CI vermelho no head b734a9d8, diagnóstico e correção

Run com falha: `52969045982` (pull_request, head `b734a9d8`). Os passos que falharam vêm da API pública `/actions/jobs/<id>`:

| job | passo que falhou |
|---|---|
| padrão anti-IA (`164000253598`) | catraca do padrão nos arquivos mudados |
| testes de tela (paineis) (`164000380015`) | painel Aventuras (4.1) |
| portão do CI (`164004603332`) | consequência dos dois acima |

## 1. padrão anti-IA: falha nova do 375

- **Causa:** `static/hud-missao.css:393` (presença da sala, `.mt-presenca .grupo-heroi`) usava dois valores soltos:
  `gap: 0 0.45em` e `padding: 0.15rem …`. Com isso a catraca do arquivo subia de 25 para 27 achados (`scale-unlimited/declaration-strict-value`).
- **Correção:** troquei pelos tokens da escala: `gap: 0 var(--espaco-compacto)` e `padding: var(--espaco-minimo) var(--espaco-grupo)`.
  O checador não mudou. Commit `8b5afd59`.
- **Prova local:** `trava_padrao.py --base 48f74806` com stylelint 16.26.1 dá `hud-missao.css 25 → 25 igual` e exit 0 (há 0 texto do Vale mudado).

## 2. testes de tela (paineis): falha NOVA do 375, não é a mesma do #670/#673

- **Não vem de antes:** a main no merge-base `48f74806` (run `52963711632`) passou em "painel Aventuras (4.1)" e no job paineis inteiro.
  No #775 é o mesmo passo que quebra, mas a causa está no 375.
- **Causa A (o checador ficou para trás):** o componente único tirou do `index.html` a marcação antiga da mesa (etapa 3c do
  `docs/fases/fase-cartao375-componente-unico.md`), junto com a folha da votação e a bandeja do cartão 105. O `checar-aventuras.mjs`
  ainda esperava `#grupo-jogadores .grupo-heroi`, `.grupo-voto` e `.grupo-votacao-pergunta`. Resultado: "a missão começa na mesa com
  2 heróis" falhava e, logo depois, o script caía com um `TypeError` (`null.scrollHeight`).
- **Correção A (o teste muda porque a tela mudou de propósito, e as provas continuam):** o checador passou a ler a marcação do componente.
  - presença: `#grupo-partida .mt-presenca .grupo-heroi` = 2, com `#grupo-acao` à vista;
  - votos: `.atalho[data-tipo="voto"]` no painel Missão. No celular, ele abre antes a folha Missão. Os votos são ≥ 2, nenhum fica coberto e cada um tem ≥ 44 px;
  - continua sem "Votar na decisão" e com um "Faltam" só;
  - a pergunta (`.mt-pergunta`) aparece inteira, junto dos votos;
  - o voto fica marcado (`aria-pressed`).
  - Saiu só "a bandeja recolhe" e "Ver pergunta completa", porque esses elementos não existem mais no componente.
- **Causa B (defeito real, que o checador corrigido encontrou):** a pergunta da votação fica dentro da lista "O que fazer agora", que tem altura de
  3,5 opções e rola. A pergunta ocupava esse espaço, e o **segundo voto ("Seguir o símbolo") ficava escondido**, sem nenhum sinal de que havia mais,
  em 360, 412 e 1366. O jogador via só uma das duas escolhas.
- **Correção B:** uma regra em `hud-missao.css`: `#grupo-partida #grupo-painel-missao .atalhos:has(.mt-pergunta) { max-height: none; }`.
  Com a votação aberta, a lista mostra todas as opções. Ela só vale na mesa e só durante a votação, então o solo não muda. Commit `6e3b8238`.
- **Prova local:** servidor falso próprio na porta 8795, com banco em `tmp-pytest/`. O `checar-aventuras.mjs` deu exit 0, com 321 OK e nenhuma FALHA.

## Gates locais (head depois do push)

- suíte JS completa (`node --test tests/js/*.test.mjs`): 624/624
- pytest fora do tmpfs (`TMPDIR=~/workspace/orquestracao-claude/tmp-pytest`, `-n 3`):
  - os 56 arquivos de teste que o 375 mexe: 570 passed;
  - vizinhança do CSS, checador, anti-IA, peso da 1ª tela, grupo e mesa espelho: 72 passed
- `ruff check app`: limpo
- `python scripts/catraca.py`: exit 0
- `trava_padrao.py` (padrão anti-IA): exit 0
- `checar-aventuras.mjs` (paineis / Aventuras): exit 0

## Fora daqui

- `scripts/ux/checar-sala-fecha.mjs:57` ainda lê `#grupo-jogadores`. Ele não roda no CI e fica para uma frente própria.
- Não rodei os outros passos do grupo paineis (sala por link, Heróis e Técnicas, Loja → Visuais) localmente. No run `52969045982` eles passaram.
