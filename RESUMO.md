# RESUMO — Árvore ARV3 + ARV4 (F6 da refatoração "sem cara de IA")

Branch local `caju/arvore-arv3-arv4` (worktree `rpg-arv34-conta3`), saída de `2fbb217c` (main).
**Sem push e sem PR**: a mesa publica. Checkpoint da fase: `docs/fases/fase-arvore-arv3-arv4.md`.
Base: `~/workspace/proactivity/refatoracao-sem-cara-de-ia-23-12/relatorio-arvore.md` e `plano.md` (seção F6).
ARV1+ARV2 estão no PR #484. Esta frente mexe só no texto que o servidor monta. Nenhum `.css` e nenhum `static/*.js` mudou.

## Commits

| Commit | O quê |
|---|---|
| `8efd75f9` | Documento da fase |
| `9df454c3` | Atributo e tipo de dano pelo rótulo, camada sem travessão na frase, motivo de outra Via curto |
| `e0b9512d` | Teste de API novo, testes antigos no texto novo, item marcado no mapa |
| `ae66aa39` | Checkpoint do documento da fase |
| `84085234` | Testes do PR3 conferem a frase nova inteira |

## O que mudou (antes → depois)

**ARV3, atributo pelo id** (`app/arvore.py`, `falta_atributo`, 40 faltas):
"A camada III — Maestria inicial pede forca 12; você tem 8." →
"A camada III (Maestria inicial) pede Força 12; você tem 8." O rótulo vem de `app.engine.math.ATTR_NAMES`.

**ARV3, tipo de dano pelo id** (`app/techniques.py`, `publica`, 26 efeitos gerados):
"3d6 + mod de dano trovao (ataque contra a CA)" → "dano de trovão: 3d6 + mod (ataque contra a CA)".
O rótulo vem de `app.engine.combat.DANO_NOMES`. O tipo que é substantivo leva "de" (fogo, frio, trovão, energia,
veneno, ácido). O que é adjetivo vem colado: "dano necrótico", "dano cortante", "dano elétrico". O "mod" e o "CA"
ficam como estão, porque a tradução deles é a ARV5 (decisão do Erick aprovada, frente própria).

**ARV4, camada com travessão na frase:** um helper só, `arvore.camada_na_frase(camada, artigo)`, devolve
"a camada III (Maestria inicial)". Ele é usado pelos dois motivos que citam camada. O `CAMADAS` com travessão continua
só como rótulo de título (`camadaNome`, DECISÃO 6).

**ARV4, motivo de outra Via** (52 nós): "Fora da sua Via não se vai mais fundo do que dentro: a sua técnica mais funda
é da camada III — Maestria inicial." → "Fora da sua Via, o limite é a camada III (Maestria inicial), a mais funda que
você acendeu na sua." Antes, o herói sem técnica própria acesa recebia "camada nenhuma". Agora recebe
"Técnica de outra Via: antes, acenda uma técnica da sua."

## Divergência do plano (para o corpo do PR)

"Deduplicar o motivo": o `motivo` do nó travado é igual a `faltas[0].texto` em 134 nós. Mas isso é contrato testado
(`tests/test_arvore_tela.py:133`: o motivo é o que `aprender_no` diria), e a carta não exibe `motivo` para nó travado.
O `arvore.js` só exibe `motivo` em suspenso/concedida. Na tela, o motivo já aparece uma vez, em "O que falta". A
deduplicação ficou na composição (um helper monta a camada na frase) e no tamanho (frase curta). O contrato não mudou.

## Provas

- `tests/test_arvore_textos_sem_id.py` (novo, 6 testes, verdes):
  - a régua pega os textos velhos medidos pela auditoria (ids crus, "dano fogo", camada com travessão);
  - todo portão de atributo de todo nó, em 4 Vias, usa o rótulo e a camada entre parênteses (Força, Essência,
    Percepção e Intelecto aparecem);
  - os 26 efeitos gerados e todos os efeitos das técnicas ficam sem defeito;
  - o motivo de outra Via cita a camada uma vez e tem no máximo 100 caracteres;
  - **API:** GET `/arvore` (209 nós, com faltas `dip` e `atributo` presentes), GET `/tecnicas` e a recusa do POST
    `/arvore/aprender`. Nenhum texto lido pelo jogador (`texto`, `motivo`, `efeito`, `mensagem`, `requisito`, `linhas`)
    tem defeito;
  - a carta e a recusa do motor saem da mesma função.
- Testes antigos atualizados para a frase nova, todos mais estritos (frase inteira no lugar de um trecho):
  `test_arvore_tela.py:392`, e `test_arvore_pr3.py`: `test_portao_de_atributo_permanente`,
  `test_dip_nunca_mais_fundo_fora_do_que_dentro` e `test_dip_nao_conta_concessao_nem_universal_para_a_profundidade`.
  O exemplo de dados de `tests/js/tecnicas-hub.test.mjs` foi para o formato novo.
- Vizinhança rodada por arquivo, todos verdes: test_arvore_tela 25, test_arvore 37, test_tecnicas 7, test_hub_tecnicas 10,
  test_arvore_pr2 56, test_arvore_pr3 39, test_arvore_pr5 11, test_arvore_pr6 11, test_arvore_respec 18,
  test_arvore_cor_sangue 3, test_bug05_tecnicas 6, test_fase1d_catalogo_tecnicas 4, test_fase1d_tecnicas_inspiracao 6,
  test_herois_tecnicas_redesenho 6, test_tecnicas_circulos_altos 5, test_tecnicas_desktop 4.
  JS: `node --test tests/js/tecnicas-hub.test.mjs` 13/13.
- `ruff check .` sem erros. `python scripts/catraca.py` passou ("54 funções acima de 12; mypy no motor: 0 erros").
- A suíte completa não rodou local (regra da casa: só no CI).

## Fora do escopo (achados de passagem, para outra frente)

- `app/catalog.py:382` também mostra o tipo de dano pelo id ("Dano: {item['dano']}"), mas não é texto da Árvore.
- A rolagem do hub de técnicas no front monta "3d6 +3 de dano frio" (`tests/js/tecnicas-hub.test.mjs:71`). É texto do
  cliente, sem "de" no tipo substantivo. Fica para a frente do `static/`.
