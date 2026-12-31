# Fase F3: tokens do `admin.css` (resíduo, cartão 119)

Branch `caju/f3-admin-residuo`, base main `e8761f38`. Conta 2.

## Checkpoint (fonte da verdade)

- [x] Medir: `admin.css` = **13 achados** na base (stylelint da casa), os mesmos 13 da tabela da mesa.
- [x] Provar no `:root`: nenhum token tem o mesmo valor computado **no mesmo domínio**, então **nada migra**.
- [x] Bloco `excecoesAdmin` + `ignoradosAdmin` + override `**/admin.css` no fim dos overrides. Só adição:
      Gravura, Ux e Rankings não mudam.
- [x] `scripts/anti-ia/excecoes-admin.md` (§ A1–A7 + controle negativo).
- [x] Stylelint do `admin.css` = **0**.
- [x] Controle negativo: 13 de 13 valores parecidos não nomeados continuam acusando.
- [x] **Commit** da config + documento de exceções: `b8d1c01c` (a sessão da conta 2 parou por disco
      cheio no `/tmp` no meio do encerramento; a mesa conferiu no `git status`/`git log` e o commit
      tinha entrado — só adição, 173 inserções, 0 remoções).
- [x] Gates (rodados e conferidos pela mesa, 25/12): trava (`trava_padrao.py --base e8761f38`) verde;
      testes focados da vizinhança do admin **41 passed** (`test_raio_unico`, `test_ux5_icones`,
      `test_admin_contas`, `test_admin_fichas`, `test_admin_herois`, `test_admin_relatos`,
      `test_csp_estilo`, `test_cota_estaticos`); `ruff check .` limpo; `catraca.py` exit 0
      (54 funções acima de 12, igual à base; mypy no motor 0 erros).
- [x] Commit deste documento da fase (pela mesa, fechando o checkpoint).

## Resultado: antes 13 → depois 0

| # | Linha | Valor | Desfecho | § |
|---|---|---|---|---|
| 1 | 2 | `padding … 2rem` (`body.admin`) | exceção, respiro acima da escala | A1 |
| 2 | 7 | `margin-bottom: -1px` (aba) | exceção, sobreposição funcional | A2 |
| 3 | 13 | `margin: 1.25rem …` (`.subtitulo-painel`) | exceção com dono (e declaração vencida pela linha 139) | A3 |
| 4 | 29 | `border-radius: 999px` (`.novos-qtd`) | exceção, pílula | A5 |
| 5 | 29 | `font-size: 0.8em` (`.novos-qtd`) | exceção, valor em `em` | A7 |
| 6 | 46 | `border-radius: 50%` (status) | exceção, círculo | A6 |
| 7 | 86 | `border-radius: 0.3rem` (checkbox) | exceção, raio de desenho (não há token de 4,8px) | A5 |
| 8 | 106 | `margin: 0.1rem 0` (`.ficha-lista li`) | exceção, fio | A4 |
| 9 | 107 | `padding: 3rem 0` (`.restrito`) | exceção, respiro acima da escala | A1 |
| 10 | 111 | `padding: 0.05rem …` (`.selo-pro`) | exceção, fio | A4 |
| 11 | 114 | `gap: 2px` (gráfico) | exceção, fio | A4 |
| 12 | 117 | `border-radius: 4px 4px 0 0` (`.barra`) | exceção, raio de desenho | A5 |
| 13 | 138 | `margin: 0.1rem 0` (`.lista-alertas li`) | exceção, fio | A4 |

**Migrado: 0.** Dois tokens coincidem só no número e foram recusados de propósito: `--fs-xl` (1,25rem)
é da escala de fonte, e `--toque-fino` (3rem) é de alvo de toque. Nenhum dos dois é da escala de espaço.

**`admin.css` não muda nenhum byte, e o pin `admin.css?v=2` fica** (é o mesmo precedente da fatia do `styles.css`).

## Provas

- Stylelint da casa sobre `static/admin.css`: **0 achados**, com o override.
- Controle negativo, numa cópia temporária `admin.css` fora do repositório e não commitada: os 13 valores
  parecidos ou deslocados de propriedade acusaram todos (tabela em `scripts/anti-ia/excecoes-admin.md`).

## Desvios do brief (nomeados)

- **Observação sem ação:** a declaração `margin: 1.25rem` da linha 13 está morta, porque a linha 139
  redefine `.admin .subtitulo-painel` e vence. Apagá-la zeraria o achado sem mudança visual. Não fiz isso
  porque o brief proíbe troca além de migração exata. Fica pra mesa decidir.
- **Parada por disco cheio (sessão da conta 2):** o volume do diretório temporário ficou com 0 MB livre
  durante o encerramento da sessão, que parou antes de rodar os gates. A mesa retomou do checkpoint:
  conferiu que o commit `b8d1c01c` tinha entrado, rodou todos os gates (verdes, no checkpoint acima) e
  commitou este documento.
