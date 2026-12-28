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
- [ ] Passo 1 — teste de regressão (falha na main) com os três fragmentos.
- [ ] Passo 2 — correção.
- [ ] Passo 3 — gates: testes focados + vizinhança, `ruff check`, `python scripts/catraca.py`.
- [ ] Passo 4 — mapa do que falta, PR, resultado.
