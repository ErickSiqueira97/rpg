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
- [ ] Testes novos, vistos falhando antes do código.
- [ ] Mecânica em `app/contratos.py`.
- [ ] Vizinhança, ruff e catraca.
- [ ] Desfecho escrito aqui.
- [ ] Revisão, push e PR (Caju). Sem push nesta frente.
