# Cartão 290 (recorrência) — o narrador da mesa deixa o número em branco

Branch `sasa/290b-numeros-mesa` (base `origin/main` 2c489ad2). Checkpoint vivo da frente.

## O defeito

Quati, 28/12, produção, mesa em grupo "As Provas dos Novatos" (com Bambu; anfitrião usou "Narrar agora" 3×),
depois do deploy do #634 + #636: "deixando-o com / de vida", "Quati tem vida / e está equipado",
"vida reduzida para /".

## Diagnóstico (causa raiz)

- O #634/#636 tratam o narrador que **recomeça** (reset do rascunho, teto de tokens do `<estado>`, prazo). Nenhum
  dos dois mexe em número na prosa: o defeito de agora é outro, não uma regressão deles.
- O número não some no caminho: a prosa "com 8/12 de vida" passa intacta por `parse_narration` → `limpar_prosa`
  → `separar_nomes_colados` → `strip_moralizing` → `fade_to_black` (o pipeline de `app/grupo_narracao.py`), e o
  front não tem regex que apague algarismo da narração. O prompt da mesa leva os números (GRUPO `vida X/Y`,
  `format_world`, `RESULTADO_TRAVADO`).
- Quem escreve a barra sem número é o modelo: o `RESULTADO_TRAVADO` diz "não invente número" e a casa pede "conte a
  cena sem números"; o modelo às vezes obedece apagando só o algarismo e deixa a moldura ("com / de vida"). É o
  mesmo comportamento já registrado no Bug 22 (15/12, "total de ,") e na Fase 1d ("cai para /").
- **Por que chega à tela na mesa:** o solo tem validação + reescrita (`app/narrator.py::_reescrever`); a mesa
  (`GrupoNarracao`) não tem nenhuma das duas. A única rede comum é `app/story.py::sem_lacunas` (chamada dentro de
  `parse_narration`), e os padrões dela não cobrem barra órfã nem "com/para … de vida" — os três fragmentos passam.

## Correção (menor diff que fecha a classe)

- `sem_lacunas` (rede comum de solo e mesa, dentro do `parse_narration`): barra sem algarismo dos dois lados vira
  lacuna, e "com/para/em" + "de vida/PV" também. A frase com o buraco sai inteira, como no Bug 22.

## Passos

- [x] Passo 0 — diagnóstico e este documento.
- [x] Passo 1 — `tests/test_bug22_numeros_em_branco.py::test_cartao290_mesa_barra_sem_numero_sai` (os três
  fragmentos pelo `parse_narration`, o mesmo da mesa) e `test_cartao290_barra_com_numero_e_e_ou_ficam` ("8/12",
  "e/ou" ficam). Na main: o primeiro falha (as três frases chegam à tela).
- [x] Passo 2 — `app/story.py::_LACUNA`: barra com espaço de um lado e "com/para/em" + "de vida/PV/PE". 8/8 no
  arquivo do Bug 22.
- [x] Passo 3 — gates: `ruff check` ok; `python scripts/catraca.py` exit 0 ("3 item(ns) melhoraram", sem
  `--gravar`, arquivo compartilhado). Vizinhança: 51 arquivos que leem narração ou mesa (`parse_narration`, `<narrativa>`, `grupo_narracao`, narrar), fora do tmpfs, `-n 4 --dist loadfile`: **1728 passaram**.
- [x] Passo 4 — mapa do que falta (feito); PR na fila (`push-pr-290b-numeros-mesa`, corpo em `~/workspace/orquestracao-claude/pr-cartao290b-corpo.md`); resultado em `sasa-290b-resultado.md`.

## Publicação

- Push travado nesta sessão: HTTPS sem login; SSH `github-rpg` com a chave do root e o proxy derrubando a conexão; conector GitHub pediu aprovação. Registrado na fila de publicação.
