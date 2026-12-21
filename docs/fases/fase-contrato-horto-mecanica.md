# Fase — Contrato Horto Borrado: mecânica de verdade (Onda das Missões, Lote A 1/3)

**Ordem do Erick (20/12 21:27):** pausar tudo o resto; todas as cadeiras no retrofit das missões.
**Frente:** Sasa (perfil padrão), worktree `rpg-contrato-horto`, branch `caju/contrato-horto-mecanica`, base `e5afa7f`.
**Origem:** desenho do lote 1 (Caju), seção "Contrato 2 — `contrato-horto-borrado` — FURTIVIDADE + PONTOS".

## Diagnóstico

`contrato-horto-borrado` (rank E, nível 2, `app/contratos.py`) é molde puro: os beats narram a descoberta da bica e as
rotas contra a Lebre Borrão, mas nada no motor sustenta isso. Um teste vencido qualquer fechava `bicaAchada`.

## Escolha: furtividade + pontos (o caminho principal; o fallback não foi preciso)

O motor (`app/engine/npcs.py`) já dá conta: percepção passiva, estado `furtivo`, suspeita e `aliado`.

1. **Os coelhos são o ator vigia** (`ninhada`, nome público "Ninhada de tinta"). A Lebre é o `aliado` dela, não o
   `inimigoId`: assim a Lebre mantém nome e ficha, e vencê-la não entrega a bica de brinde.
2. **Pistas** da ninhada alimentam `bicaAchada` (`marcoAoIdentificar`, 3 de peso), CD 11 a 13, nenhuma obrigatória.
3. **Pontos**: pegadas (arredores), canteiros (investigar) e Dalva (conversar). Dois quaisquer acham a bica.
4. **Chegar à bica sem ser percebido** dá ataque surpresa na Lebre (vantagem). **Percebido**, não há vantagem; com
   barulho repetido a ninhada chama a Lebre, que entra na luta sozinha.
5. **`marcos_extras` de `destinoDoNinho`**: as três saídas do beat final, sem mudar as opções.

## Não mexer

id, título, rank, nível, `final_enemy` e ficha, recompensas, tema, `span`, mapa, `app/escolhas_dados.py` e o motor.

## Checkpoint

- [x] Desenho da frente (este documento).
- [ ] Testes novos, vistos falhando.
- [ ] Mecânica em `app/contratos.py`.
- [ ] Vizinhança, ruff e catraca.
- [ ] Desfecho escrito aqui.
