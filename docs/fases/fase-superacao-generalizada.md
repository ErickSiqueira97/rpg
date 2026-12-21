# Fase: `superacao` generalizada (Classe 4 da auditoria do Duet, primeiro corte)

- Frente autorizada pelo Erick em 21/12/2026 (17:15/17:18). Sessão da Sasa (perfil padrão), branch
  `caju/superacao-generalizada`, worktree `rpg-superacao`, nascida da main remota `2a14344`.
- Território: `app/engine/chefe.py`, a declaração de `superacao` nos roteiros, a validação dela no importador
  (`scripts/gerador/entrada.py`) e os testes da área. Não toca mapas, HUD, eventos nem Árvore.

## O problema (Classe 4)

Rota social/informação sem valor mecânico: o jogador descobre coisas, e isso não muda o confronto. O caso
emblemático é o Farol: descobrir que o Guardião é Elói Varela não melhora o convencer, porque o ator dele não
declara `superacao` e o chefe exige 20 natural (regra do #227).

O levantamento do Astra (missão 4, 21/12) achou 107 rotas sociais prometidas (81 explícitas + 26 inferências).
Só 2 dos 80 confrontos explícitos cabiam na `superacao` do #337: a Estrada de Brasa (já declarada) e o Farol
(cabe declarando). Os outros 78 (103 com inferências) pedem mais do que o "segredo revelado + uma CD".
Os CDs do Astra (13 + 1 a cada 4 níveis, teto 17) são **proposta de desenho**, não decisão do Erick.

## Desenho

A declaração continua no ator ligado ao chefe (`inimigoId`), como no #337. Campos (todos opcionais, exceto
`pericias` e `cd` em cada rota):

```python
"superacao": {
    # rota principal (formato do #337, segue valendo igual)
    "pericias": ["persuasao"], "cd": 13,
    "motivo": "o que o herói sabe e dá matéria à conversa",   # vai na linha do teste
    "linha": "o que acontece quando ele cede",               # linha do sucesso
    # NOVO: o que o herói precisa saber antes. Sem "exige", vale {"revelado": True} (o #337).
    "exige": {"revelado": True, "marco": "algumMarco", "pistas": ["idDaPista", ...]},
    # NOVO: rotas extras, cada uma com a própria informação, perícia e CD.
    "rotas": [
        {"pericias": ["intimidacao"], "cd": 15, "exige": {"pistas": ["divida"]}, "motivo": "...", "linha": "..."},
    ],
}
```

- `exige.revelado`: a identidade/segredo do ator já foi provado pelas pistas (`ator.revelado`).
- `exige.marco`: um marco da missão já cumprido (`progressoConclusao`), por exemplo o marco narrativo do preparo.
- `exige.pistas`: pistas específicas DO ATOR já reveladas (`pista.revelada`). É aqui que entra a informação
  prévia vinda de uma escolha: o efeito `pistaDoAtor` (`app/escolhas.py`) libera a pista do ator, e ela passa a
  contar para a rota que a exige.
- Todas as condições de `exige` precisam valer (E). `exige: {}` declara uma rota sem pré-requisito, mas
  não usamos isso em roteiro: sem informação, o chefe continua no 20 natural (regra do Erick no #227).

**Resolução** (`superacao_pelo_segredo`): o motor junta a rota principal e as `rotas`, fica com as que
declaram a perícia do teste e têm o `exige` cumprido, e usa a de **menor CD**. A CD declarada substitui o
20 natural, cara a cara (fora da luta) e negociando na luta, como no #337. Falhar a CD fora da luta ainda puxa a
luta; convencer fora da luta ainda corta 25% do XP. Sem rota que sirva, nada muda: 20 natural.

**Compatibilidade:** ator sem `superacao` → comportamento idêntico ao de hoje. `superacao` no formato do #337
(sem `exige`, sem `rotas`) → idêntico ao de hoje (exige o ator revelado).

**Importador:** `scripts/gerador/entrada.py` passa a validar a `superacao` de um NPC de missão em arquivo
(perícia social conhecida, CD inteira de 10 a 20, `exige.marco` marco da missão, `exige.pistas` pistas do
próprio NPC). Missão nova declara a rota social como dado, sem código Python.

## Primeiro corte (este PR)

1. Motor: `exige` (revelado/marco/pistas) e `rotas` em `app/engine/chefe.py`.
2. Farol (aceite): o Guardião declara `superacao` — Persuasão CD 13 (proposta do Astra para o nível 1), com a
   identidade descoberta. Chamar Elói Varela pelo que ele é passa a valer no convencer.
3. Importador valida a `superacao` dos NPCs.
4. Testes: regressão do Farol (revelado → CD; sem revelar → 20 natural), `exige.marco`, `exige.pistas` via
   `pistaDoAtor`, rotas múltiplas (menor CD), perícia fora das rotas, e confronto sem declaração igual a hoje.

## Fica para o lote seguinte

- Os outros 78 confrontos explícitos (103 com inferências) da tabela do Astra. Antes de declarar qualquer um:
  colher o HTML integral da conversa do Astra, conferir os 2 CDs divergentes (Escadaria das Horas I e Câmaras
  do Relógio) e cruzar com a lista de IDs da auditoria do Duet (81+26 × 92).
- Grande Contenção I e Torre das Cartas I (2º e 3º da ordem do Astra) são campanhas de **grupo**
  (`app/grupo_*.py`): o caminho da mesa não passa por `chefe.tentativa`/`depois_da_tentativa`. Generalizar lá é
  frente própria (arquivos da mesa).
- Confronto cujo chefe não tem ator vinculado (`inimigoId`): hoje a `superacao` só mora no ator. Se a tabela
  pedir, o próximo passo é aceitar a declaração na ficha do chefe (`final_enemy_stats`).
- CDs finais: decisão do Erick (a fórmula do Astra é referência).

## Checkpoint

- [x] Worktree e branch criados a partir de `ssh/main` (2a14344).
- [x] Desenho escrito (este documento).
- [x] PR aberto com o documento (#353).
- [x] Motor (`exige` + `rotas`).
- [x] Farol declarado.
- [x] Importador valida `superacao`.
- [x] Testes novos.
- [x] Verificação local: pytest focado + vizinhança 1070 passed (27 arquivos); `ruff check app` 0; `python scripts/catraca.py` 0 (mypy do motor 0 erros; 2 erros de tipo do primeiro rascunho corrigidos antes do commit).
- [x] Mapa do que falta: item entregue marcado (#353) e o lote seguinte aberto.
- [ ] Fila de publicação registrada.
