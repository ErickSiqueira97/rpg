# F3.0 — as definições da escala de espaço (frente da mesa, 23/12)

Decisão do Erick (23/12/2026, ligação): escala de espaço de 6 passos APROVADA
(proposta em `~/workspace/orquestracao-claude/escala-espaco-f3-proposta.md`, gravada no fim do
plano da refatoração anti-"cara de IA").

Este PR só DEFINE os 4 passos que faltavam no `:root` do `static/styles.css`, junto dos dois que
já existiam:

| Token | Valor | Estado |
|---|---|---|
| `--espaco-minimo` | 0,25rem (4 px) | novo |
| `--espaco-compacto` | 0,375rem (6 px) | novo |
| `--espaco-grupo` | 0,5rem (8 px) | já existia |
| `--espaco` | 0,75rem (12 px) | já existia |
| `--espaco-amplo` | 1rem (16 px) | novo |
| `--espaco-largo` | 1,5rem (24 px) | novo |

`--respiro` (clamp fluido) fica fora da escala, como token avulso. Valores acima de 1,5rem,
intermediários sem passo perto e abaixo de 0,15rem seguem livres.

**Regra de sequência da F3 (achado da frente-teste do dsh, 23/12):** as definições entram
PRIMEIRO; as migrações que usam os tokens novos vêm depois. A branch do convite-mesa.css
(dsh, `caju/f3-dsh-convite-mesa`) usa `--espaco-minimo`/`--espaco-compacto` e só fica completa
com estas definições no ar. Pin: `styles.css?v=13` nos HTMLs que referenciam a folha.
Nenhum uso muda neste PR — o visual é idêntico ao da main.
