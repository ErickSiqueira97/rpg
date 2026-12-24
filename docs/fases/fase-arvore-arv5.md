# Árvore ARV5: o vocabulário das cartas na língua do jogador (vale pro jogo todo)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-arv5`, base `main` `23576e97` (pós-#486).
Frente F6 da refatoração "sem cara de IA" (auditoria `relatorio-arvore.md` de 23/12, plano seção "F6 — Decisão ARV5").

## Decisão do Erick (ligação de 23/12/2026)

Aprovada a tradução, valendo pro jogo todo e não só pra Árvore:

| Antes | Depois |
|---|---|
| "mod" | bônus |
| "CA" | defesa |
| "salvaguarda" | resistência |
| "(cresce no 5, 11 e 17)" | "fica mais forte nos níveis 5, 11 e 17" |
| "Custo grátis (truque)" | "não gasta PE" |
| "Portão atributo 12+" | o atributo por extenso ("Portão Força 12+") |

## Regras desta frente

- Só texto que o jogador lê. Chave interna, id, nome de campo da API, valor de contrato (`"alvo": "CA"`, `"rolagem":
  "salvaguarda"`, `bonus_ca`, `metadeNaSalvaguarda`, `somaMod`) e comentário não mudam.
- Campo da API que carrega texto pronto muda o texto, nunca o nome.
- "CA" só a sigla solta da defesa (não `CAÍDA`, `CAMADA` etc.).
- Frase do dano: "Ataque de 2d6 + bônus, dano de fogo" (substantivo com "de", adjetivo sem: "dano cortante"), o mesmo
  `_dano_na_frase` da ARV3.

## Fora desta frente (e por quê)

- **Um nome só para camada/círculo** (item do plano original da ARV5): o relatório ainda vale ("camada II" e "Círculo II
  de VI" na mesma carta), mas a decisão do Erick de 23/12 não cobriu esse item. Fica como gate criativo aberto; nada muda.
- **"CD"** (classe de dificuldade): não está na decisão.

## Passos

- [x] 1. Documento da fase (este arquivo).
- [x] 2. Técnicas: descrições escritas à mão (`app/techniques.py`, `app/tecnicas_m3.py`, `app/tecnicas_m4.py`) e o
      efeito/custo gerados (`publica`).
- [x] 3. Árvore: "não gasta PE" e o Portão com o atributo por extenso (`app/arvore_tela.py`, `static/arvore.js`).
- [ ] 4. Resto do jogo: itens, marcos, condições, catálogo, efeitos, linhas do combate, ficha e telas (`app/`, `static/`).
- [ ] 5. Régua: `tests/test_arvore_textos_sem_id.py` estendido (nenhum texto lido contém o jargão); testes velhos com a
      frase nova inteira.
- [ ] 6. Verificação local (ruff, catraca, vizinhança), mapa marcado, RESUMO.md.

## Checkpoint

Passos 1–3 no commit `9c57b222`. Passo 4 em andamento (sessão retomada em 24/12): varredura AST das strings de
`app/` (fora docstring) achou 164 com o jargão; indo arquivo a arquivo.
