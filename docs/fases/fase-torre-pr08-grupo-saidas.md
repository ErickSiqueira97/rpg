# Torre Infinita — PR 08: quedas e recuos em grupo (+ o Poço no solo)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr08-grupo-saidas`, empilhada no head do
PR 07 (`bc6c7eb`: a pilha 01–07). Passo 8 do checklist do Astra (Missão 9), complexidade alta. Sem interface e sem rota
pública (PR 11). Sem push e sem PR: a publicação é da mesa.

## Fontes

- Desenho aprovado (21/12/2026, 22:39), modo grupo (b): quem zera os PV sai **sozinho** com 1 PV e perde metade dos
  marcos **dele**; a mesa segue com um a menos e o chefe **não reescala pra baixo**; a subida da mesa acaba quando o
  último herói cai ou quando a mesa recua; entre andares, um herói pode recuar sozinho e guardar 100%.
- Checklist do Astra, item 8: "escala congelada, continuidade com 1 sobrevivente, saída do anfitrião tratada,
  encerramento só sem ativos". Riscos R08 (reescala após queda), R11 (eliminado travar a mesa), R12 (saída do
  anfitrião encerrar a partida), R06 (recuo no meio da luta).
- RESUMO do PR 07: ganchos `combate.caidos`/`quedas_pendentes`, alcance que espera a queda, e o **alerta**:
  `torre_sair_participante` grava `andar_saida = andar_atual`, que depois da vitória já é N+1.
- RESUMO do PR 06: regra da metade (`a_perder`, teto, perde os maiores), `PV_DA_QUEDA`, recorde = andar mais alto
  vencido, idempotência por releitura.

## Plano

0. **Item 0 (commit próprio, `8286244`):** a Restauração do Poço (`chamado.RESTAURAR`) é recusada na subida solo,
   antes do motor, sem gravar. Teste prova a recusa com a carga na ficha da luta (antes da correção, o herói voltava
   a 49/49 PV).
1. **Store (a causa do alerta):** a saída de quem caiu grava o **andar da queda** (o `andar` do `combate_json` em que
   ele está em `caidos`/`quedaPendente`), não o `andar_atual`; vale em `torre_sair_participante` e em
   `torre_encerrar_subida`. A saída individual ganha `perda` (a metade, na mesma transação) e `encerrar_se_vazia`
   (a última saída encerra a subida na mesma transação, com o recorde da mesa). O recorde de grupo passa a ser
   gravado (dono = a mesa, elenco = quem começou).
2. **Marcos:** `alcance_do_heroi` de quem está `ativo` mas com a queda pendente é até o andar da queda − 1 (defesa
   em profundidade: nenhum caminho de alcance dá o marco N a quem caiu no N).
3. **`app/torre_grupo_saida.py` (novo):** `cair`, `aplicar_quedas`, `recuar`, `concluir`, `resultado`.
4. **`torre_grupo`:** `quedas_pendentes` só conta quem ainda está `ativo`; vencer o topo sem queda pendente conclui.
5. **Testes** (SQLite + PG): queda individual, armadilha do andar, recuo 100%, derrota de todos, conclusão no 20,
   idempotência, recursos dos outros intactos, anfitrião que sai.

## Leituras (com a fonte)

(preenchidas conforme o código fecha)

## Andamento

- [x] Item 0: Poço recusado no solo (`8286244`).
- [x] Doc da fase (este arquivo).
- [x] Store: andar da queda, perda e encerramento na saída individual, recorde da mesa (`2db2e88`).
- [x] `torre_marcos.alcance_do_heroi` com a queda pendente (`2db2e88`).
- [x] `app/torre_grupo_saida.py` e os ajustes em `torre_grupo` (`7756aef`).
- [x] Testes (SQLite + PG): `tests/test_torre_grupo_saida.py`, 22 verdes, 0 pulados (`87a011d`).
- [ ] Mutações (andar da queda, perda, último encerra, alcance com queda pendente).
- [ ] Vizinhança (Torre ×7, mesas, Krampus), `ruff`, catraca.
- [ ] RESUMO e checkpoint final.
