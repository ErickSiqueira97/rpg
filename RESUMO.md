# RESUMO — Rimo-Pardo: trava de nomes do narrador (cartão 103)

Branch `caju/rimo-nomes`, base `main` `556ede3e`. Sem push e sem PR (a mesa publica). Documento da fase:
`docs/fases/fase-rimo-nomes.md`.

## O que mudou

### Item 1: SYSTEM_PROMPT (`app/story.py`)

A linha do protagonista virou a trava de todos:
`- Nomes no beat e na prosa: protagonista = ficha; NPC e inimigo = mundo. Nunca troque.`

**Divergência do pedido (para o corpo do PR):** a primeira versão era uma regra longa, com a ressalva de que NPC e
inimigo só são a mesma pessoa quando o mundo diz (88 tokens). Ela quebrou
`tests/test_memoria.py::test_h_custo_de_recuperacao_nao_cresce_com_a_campanha[300]` (2886 > 2800). Nesse teste a parte
fixa (regras + mundo + memória de 450) já estava em ~2798 tokens na main, ou seja, com 2 de folga. Não mexi no teste.
O SYSTEM_PROMPT ficou com a forma compacta (+1 token), e a regra completa foi para `REGRA_NOMES`, no bloco do
mundo. Ela só entra quando a cena tem NPC **e** inimigo, que é quando a troca pode acontecer:

> Regra de nomes (como o nome do protagonista): cada NPC só pelo nome desta lista (o nome do ator, quando houver);
> cada inimigo só pelo nome da lista de inimigos, com a espécie e o papel ditos lá. Nunca dê a um NPC o nome de um
> inimigo ou chefe, nem a um inimigo o nome de um NPC; só são a mesma pessoa quando a linha do inimigo diz "é o NPC".

Aviso para a mesa: o teto de 2.800 desse teste está praticamente esgotado. A próxima regra que entrar no
SYSTEM_PROMPT vai bater nele.

### Item 2: `format_world()` (`app/story.py`)

- **Inimigo:** antes era `- Rimo-Pardo: fora de combate (em outro ponto do mapa); ...`. Agora é
  `- Rimo-Pardo (cervo da geada; chefe da missão; em Clareira do Altar de Gelo; não é NPC: nenhum NPC usa este nome): fora de combate; ...`.
  Os três estados (em combate, superado, fora de combate) usam a mesma identidade. A linha é montada sem tocar nos
  dados da missão:
  - espécie: o campo `especie` do inimigo, se houver; senão, o começo da `lore` do bestiário (`data/bestiario.json`).
    O corte vai até a primeira vírgula, ponto, `;`, `:` ou "que", para não levar a resposta de enigma (a lore do
    Krampus, por exemplo, tem a resposta da pergunta dele depois do primeiro trecho);
  - papel: "chefe da missão" (`final`) ou "inimigo";
  - lugar: o `local` do inimigo; para o chefe sem local, o ponto do mapa do único marco `tipo: inimigo` da missão
    (`cervoSuperado`, que dá "Clareira do Altar de Gelo");
  - vínculo: quando o inimigo é um ator do cadastro (`inimigoId`, caso do Guardião do Farol), a linha diz
    "é o NPC <nome público>". Antes da revelação só aparece o codinome, então o segredo não vaza. Sem ator, diz
    "não é NPC: nenhum NPC usa este nome".
- **NPC:** quando a entrada do `<estado>` tem nome curto ou diferente ("Gerlo"), a linha ganha
  `[nome do ator: Gerlo Cardo, o lenhador-guia; chame só assim]`. O ator é achado pelo `atorId`, pelo nome revelado
  (`identidade.ator_da_entrada`) ou pelo `nomePublico` (`npcs.mesma_pessoa`). Se o nome já é o do ator, nada muda.
  Depois da revelação vale o nome real (`npcs._nome`).
- `REGRA_NOMES` (ver o item 1) entra depois da regra de presença.

### Item 4 do memorando (teste de regressão): `tests/test_nomes_narrador.py` (novo, 7 testes)

Os testes seguem o molde de `tests/test_npc_apresentado.py`, na cena do relato: o Gerlo no Campo de neve funda,
listado como "Gerlo", e o chefe no altar. Eles provam:

- a trava do SYSTEM_PROMPT;
- a linha do chefe com espécie, papel e lugar, sem o nome do Gerlo;
- a linha do NPC com o nome do ator, sem "Rimo";
- que o NPC que já tem o nome completo não ganha a nota;
- que a `REGRA_NOMES` só entra quando há NPC e inimigo juntos;
- o `assemble_context` inteiro: sistema, inimigos e NPCs amarrados, e o bloco do segredo sem "Rimo";
- o contraponto do Farol: o chefe que é o próprio NPC diz "é o NPC" e não vaza "Elói".

Contra o `app/story.py` da main, 6 dos 7 falham. O que passa é o controle (NPC já com o nome completo).

## Provas

Todas com o venv `venv-verif` no PATH e `TMPDIR=tmp-testes`.

| Prova | Resultado |
|---|---|
| `pytest tests/test_nomes_narrador.py` | 7 passed |
| Mesmo teste contra o `story.py` da main | 6 failed, 1 passed (o controle) |
| Vizinhança: todos os testes que usam `format_world`/`assemble_context` (20 arquivos) + `test_bug13_texto_e_npcs`, `test_diario_identidade_auditoria`, `test_narrador_v99`, `test_npc_apresentado`, `test_semente_segredo`, `test_api`, `test_feedback_jogadores`, `test_fase2_frente_d`, `test_mesa_entrega` | 1152 passed |
| `tests/test_memoria.py` (o do teto de tokens), depois da forma compacta | 21 passed |
| `ruff check app tests scripts` | All checks passed |
| `python scripts/catraca.py` | exit 0 (54 funções acima de 12, mypy do motor 0 erros) |

A suíte completa fica com o CI.

## O que ficou para o juiz do servidor (item 3, fora desta frente)

Não mexi em `validate_narrator_patch` nem em `parse_narration`. Minha leitura de onde o juiz entra, em dois pontos
baratos e determinísticos:

1. **Estado (`<estado>.npcs`)**, na fusão dos NPCs em `validate_narrator_patch` (`app/story.py`, o bloco
   `if isinstance(patch.get("npcs"), list)`). Se uma entrada tem nome que `npcs.mesma_pessoa` casa com um inimigo
   **sem** ator ligado (`ator_do_inimigo is None`), é troca, e o juiz recusa ou devolve a entrada ao nome antigo. É o
   caso Gerlo → "Rimo-Pardo" do lado do estado, e o painel e o mapa leem esse estado.
2. **Prosa**: `falantes_da_cena` (mesmo arquivo) já acha "X diz/responde/…" na narrativa. Um falante cujo nome é de
   inimigo fora de combate e longe do `local` do herói (agora existe `_local_do_inimigo`), com um NPC presente, é
   troca de nome. A saída é pedir a narração de novo ou trocar pelo NPC presente. Atenção: o `_NOME_PROPRIO` dali não
   pega nome com hífen ("Rimo-Pardo"), e o juiz precisa disso.

Os dois pontos dependem de a linha do inimigo dizer se ele é ou não um NPC, e isso esta frente já entrega
(`_identidade_do_inimigo`). O juiz pode reusar a mesma decisão.

## Arquivos

- `app/story.py`: linha de nomes do SYSTEM_PROMPT; `_especie_do_inimigo`, `_local_do_inimigo`,
  `_identidade_do_inimigo`, `_nome_do_ator`, `REGRA_NOMES`; `format_world()`.
- `tests/test_nomes_narrador.py`: novo.
- `docs/fases/fase-rimo-nomes.md`: checkpoint.
- `docs/mapa-do-que-falta.md`: item entregue `[x]` e o juiz do item 3 aberto `[ ]`.
