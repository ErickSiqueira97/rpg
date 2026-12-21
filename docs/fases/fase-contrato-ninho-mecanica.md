# Fase — Contrato Ninho Raso: mecânica de verdade (Onda das Missões, Lote A 3/3)

**Ordem do Erick (20/12 21:27):** pausar tudo o resto; todas as cadeiras no retrofit das missões.
**Frente:** Sasa (perfil padrão), worktree `rpg-contrato-ninho`, branch `caju/contrato-ninho-mecanica`, base `0d87769`.

## Diagnóstico

`contrato-ninho-raso` (rank D, nível 3, `app/contratos.py`) é molde puro: os beats narram os cristais, a rachadura que
pulsa e três saídas contra a Matriarca, mas nada no motor sustenta isso. Um teste vencido qualquer fechava `causaDoNinho`.

## Mecânica declarada: investigação por pontos, com consequência no encontro final

**A verdade:** a masmorra cresce porque o núcleo pulsa no ritmo da rachadura e os bichos levam sal novo para ela. Quem
entende o ritmo entende a causa.

1. **Os bichos de sal são o ator** (`bichos_de_sal`, `app/engine/npcs.py`). Vigiam os corredores e guardam o segredo da
   causa. A Matriarca é o `aliado` deles, não o `inimigoId`: ela mantém nome e ficha, e vencê-la não entrega a causa.
2. **Quatro pistas**, CD 12 a 14, somando 3 de peso para fechar `causaDoNinho` (`marcoAoIdentificar`):

   | Pista | Método | CD | Peso |
   |---|---|---|---|
   | `aneis` (cristais) | investigar | 12 | 1 |
   | `trilha` (sal no chão) | arredores | 12 | 1 |
   | `ritmo` (rachadura) | observar | 13 | 2 |
   | `descarga` (os bichos na fonte) | seguir | 14 | 2 |

   Nenhuma é obrigatória, mas só `ritmo` e `descarga` contam o compasso, e sem uma das duas o peso não passa de 2.
   **Causa descoberta implica ritmo descoberto.**
3. **Pontos:** cristais, rachadura e bichos. `descarga` também dá a rachadura como achada (`equivalentes`).
4. **O encontro muda com o preparo:**
   - sem pista nenhuma, atacar direto custa PV e a Matriarca ataca primeiro com vantagem (atalho, regra do motor);
   - pelo teto de cristal (penumbra e cobertura parcial, que já existiam), passar pelos bichos dá ataque surpresa;
   - barulho repetido faz os bichos chamarem a Matriarca para a luta;
   - acalmar no ritmo é teste social cara a cara: 20 natural supera a Matriarca; se falhar, ela ataca.
5. **`marcos_extras`:** `destinoDoNucleo` com as três opções que a tela já mostra; `matriarcaSuperada` só com o `como`.

## Lacuna já conhecida antes de codar

**RITMO-SEM-TRAVA.** O motor não condiciona um teste contra o chefe a uma pista: convencer o chefe é 20 natural para
todos (regra do Erick, 15/12), com ou sem o ritmo. É a mesma família da AFUGENTAR-CHEFE, do Horto. Detalhes no desfecho.

## Não mexer

id, título, rank, nível, `final_enemy` e ficha, recompensas, tema, `span`, mapa, `app/escolhas_dados.py` e o motor.

## Checkpoint

- [x] Desenho da frente (este documento).
- [x] Testes novos (`tests/test_contrato_ninho_mecanica.py`, 34 testes).
- [x] Mecânica em `app/contratos.py`.
- [x] Vizinhança, ruff e catraca (conferência da mesa — ver Desfecho).
- [x] Desfecho escrito aqui.
- [x] Revisão, push e PR (Caju): PR #336. Sem push pela sessão.

## Desfecho (21/12, fechado pela mesa)

A sessão da Sasa morreu num restart do runtime depois do commit da implementação
(`c17b22a`) e de um ajuste final de texto (o `como` do marco da Matriarca nomeando
Atuação/Persuasão), sem atualizar este checkpoint. A mesa (coordenação da frente)
assumiu do checkpoint: conferiu o diff, rodou os testes e fechou a frente.

### A mecânica como ficou, marco a marco

- **`causaDoNinho`:** só as pistas dos `bichos_de_sal` fecham (3 de peso): `aneis`
  investigar CD 12 (1), `trilha` arredores CD 12 (1), `ritmo` observar CD 13 (2),
  `descarga` seguir CD 14 (2). Como só `ritmo` e `descarga` somam o compasso e sem
  uma das duas o peso não passa de 2, **causa descoberta implica ritmo descoberto** —
  pela aritmética dos pesos, não por promessa de texto. 3 pontos (cristais, rachadura,
  bichos); `descarga` também acha a rachadura (`equivalentes`).
- **`matriarcaSuperada`:** muda com o preparo — sem pista, atacar direto custa PV e
  ela ataca primeiro com vantagem (regra do motor); pelo teto de cristal, passar pelos
  bichos dá ataque surpresa; barulho repetido faz os bichos a chamarem pra luta;
  acalmar no ritmo é o teste social cara a cara (20 natural; falhou, ela ataca).
  A Matriarca é o `aliado` dos bichos, sem `inimigoId`: vencê-la não entrega a causa.
- **`destinoDoNucleo`:** `marcos_extras` com as três saídas do beat final.

### Divergência nomeada

**RITMO-SEM-TRAVA (mesma família da AFUGENTAR-CHEFE, do Horto).** O desenho queria a
rota de acalmar condicionada a ter descoberto o ritmo. O motor não condiciona teste
contra o chefe a pista: o 20 natural vale pra todos (regra do Erick, 15/12), tenha ou
não descoberto o ritmo. O que a implementação garante de verdade: sem o ritmo não se
fecha a causa (pesos), e o `como` do marco — que só vira dica na tela depois da causa —
ensina a rota do ritmo só a quem descobriu. Lacuna registrada, sem mexer no motor.

### Resultados (conferência da mesa)

- `tests/test_contrato_ninho_mecanica.py`: **34 testes**, todos verdes.
- Focados + vizinhança rodados pela mesa: **325 verdes** (ninho, guilda/contratos,
  pontos, npcs/furtividade, farol, pedágio, story, conclusão, carrossel, banners,
  missões do topo, auditoria de regressão, mapeamento de referências). Nenhum teste
  existente alterado.
- `ruff check` em `app/contratos.py` e no teste novo: limpo. A suíte completa fica com o CI.
