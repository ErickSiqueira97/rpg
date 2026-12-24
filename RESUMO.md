# RESUMO — F4d: contraste abaixo do WCAG AA (plano anti-cara-de-IA)

Branch `caju/f4-contraste`, base `main` `23311e71`. Sem push e sem PR (a mesa publica). Documento da fase:
`docs/fases/fase-f4-contraste.md`.

## O que mudou

Nenhuma cor nova e nenhuma mudança de paleta. Os quatro pontos medidos pelo Impeccable agora usam tokens que já
existiam:

| Ponto | Arquivo | Antes | Depois |
|---|---|---|---|
| "VS" do placar do duelo | `static/gravura.css:1456` | `var(--ouro)` | `var(--ouro-texto)` |
| Selo "Concluída" da carta | `static/ux.css:1085` | papel sobre `var(--ouro)` | papel sobre `var(--ouro-texto)` |
| "Convite pendente" do saguão | `static/ux.css:2719` | `var(--ouro)` | `var(--ouro-texto)` |
| "0/1" do mapa (texto nasce em `static/mapa.js:279`) | `static/mapa.css:41` | `#fff8e8` em disponível/atual | regra removida: fica na `--mp-tinta`, como os outros contadores |

Pins: `gravura.css?v=122`, `ux.css?v=24` e `mapa.css?v=23` em `index.html`, `admin.html`, `changelog.html`,
`excluir-conta.html` e `privacidade.html`.

## Medidas (cor computada do texto × fundo efetivo; iguais em 360×640, 412×892 e 1366×768)

| Ponto | Antes | Depois |
|---|---|---|
| "VS" | #a8822a / #eee2c6 = **2,77:1** | #6e5418 / #eee2c6 = **5,55:1** |
| "Concluída" | #eee2c6 / #a8822a = **2,77:1** | #eee2c6 / #6e5418 = **5,55:1** |
| "Convite pendente" | #a8822a / #ebddbe = **2,65:1** | #6e5418 / #ebddbe = **5,31:1** |
| "0/1" sobre o ponto dourado | #fff8e8 / #c79a45 = **2,44:1** | #2e2014 / #c79a45 = **6,10:1** |
| "0/1", parte sobre o papel (1366) | #fff8e8 / #e6d4ad = **1,38:1** | #2e2014 / #e6d4ad = **10,79:1** |

No tema escuro, `--ouro-texto` = `--ouro` (#cfa94a), então nada muda lá. O mapa tem paleta fixa nos dois temas.

Prints antes/depois dos 4 pontos nas 3 larguras (24 + 2 recortes ampliados do "0/1"):
`~/workspace/orquestracao-claude/tmp-testes/f4d/prints/`. Script: `tmp-testes/f4d/capturar.mjs`. Servidor falso na
porta **8743** com banco próprio e `RPG_LLM_FAKE=1`.

## Verificações

- `checar-ci.mjs` (axe, porta 8743): **saída 0, 239 OK, "Tudo certo"**. O checador avisa que `color-contrast` já não
  aparece em herois, mochila, aventuras, duelos e mesa (`docs/acessibilidade.json`). **O mesmo aviso sai na base
  `23311e71`** (rodada em worktree temporário, porta 8744), então não vem desta frente. Não mexi na lista. Fica como nota
  para a mesa: dá para encolher a lista num PR à parte.
- pytest focado (63 arquivos que citam esses CSS + mapas, aventuras, peso do front, mesa): **660 passaram, 1 falhou**:
  `tests/test_carga.py::test_cem_jogadores_simultaneos` (p95 56,8 s contra o teto de 30 s; `POST /api/personagens` a
  9,5 s). **Na base `23311e71` ele falha igual (p95 50,3 s)**: é a máquina carregada (load 56 na hora), não CSS. O teste
  não foi tocado. No CI deve passar como sempre.
- `node --test` de `carrossel-carta` e `campanha-bloqueio`: 9/9.
- `ruff check .`: ok. `python scripts/catraca.py`: ok (complexidade 54 acima de 12, mypy no motor 0 erros, sem regressão).
- `docs/mapa-do-que-falta.md` não tem item da F4d: nada a marcar.
