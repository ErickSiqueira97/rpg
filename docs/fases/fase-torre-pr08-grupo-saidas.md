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

1. **Item 0 como filtro irmão, não dentro do `_pede_descanso`** (divergência pequena do brief, nomeada):
   o brief diz "estender o filtro `_pede_descanso` com `chamado.RESTAURAR`". O `_pede_descanso` também é usado
   pela rodada do grupo (`torre_grupo._conferir_pedidos`). Estendê-lo ali faria o grupo recusar a rodada inteira, em
   vez de deixar a maquinaria das mesas responder "Na campanha em grupo, o Poço não responde". Isso mudaria o
   comportamento e o teste do PR 07, e o brief diz "não mexa no que já funciona". Por isso o critério entrou como
   `_pede_restauracao`, chamado no mesmo ponto do solo (`_resolver`), logo depois do `_pede_descanso`. Efeito no
   solo: o mesmo da extensão.
2. **O andar da queda, na causa (store):** `_andar_de_saida` devolve o `andar` do `combate_json` quando o herói está
   em `combate.caidos` (grupo) ou o combate marca `quedaPendente` (solo). Senão, devolve o `andar_atual`, como
   antes. Vale para `torre_sair_participante` e `torre_encerrar_subida`, por herói. Saída direta pela store sem luta
   gravada (os testes dos PRs 02/05) continua no `andar_atual`. No solo nada muda: a queda é sempre no `andar_atual`.
3. **Defesa em profundidade no alcance:** `alcance_do_heroi` de quem está `ativo` mas em `combate.caidos` vai até o
   andar da queda − 1. Assim nenhum caminho de alcance (abrir o andar, encerrar, retomada) dá o marco N a quem caiu
   no N, mesmo antes de a queda ser aplicada. A espera do PR 07 na `rodada` continua.
4. **Quando a queda é aplicada:** é explícita, como no solo (`torre_saida.cair`). A chamada é
   `torre_grupo_saida.cair(subida, herói)` ou `aplicar_quedas(subida)`, todas as pendentes. Ela vale no meio da luta
   (o herói sai na hora e a mesa segue) e depois do fim do andar. O serviço do PR 11 chama `aplicar_quedas` depois de
   cada rodada com `caidos`. `quedas_pendentes` passa a contar só quem ainda está `ativo`. `combate.caidos` fica como
   a história do andar, e quem já saiu continua sem agir nele.
5. **O último a sair encerra a subida** na mesma transação da saída dele (`encerrar_se_vazia`). A pergunta "sobrou
   alguém de pé?" é lida dentro da transação, então duas saídas ao mesmo tempo não deixam a subida ativa sem ninguém.
   O motivo é o da última saída (`queda` ou `recuo`). A mesa segue com 1 sobrevivente (o "continuidade com 1" do
   Astra).
6. **Derrota de todos:** `aplicar_quedas` com todos os de pé com queda pendente encerra numa transação só
   (`torre_motor.encerrar` → `torre_encerrar_subida`, motivo `queda`, `pv_saida=1`, `perda=a_perder` por herói,
   `recorde=True`). Aplicar queda a queda (`cair` em cada um) chega ao mesmo fim, e a última queda encerra.
7. **O recorde da mesa** (o caminho do PR 02, `torre_recordes` com modalidade `grupo`):
   - `dono_id` = a mesa (`mesa_id`), como no teste do PR 02;
   - elenco = **todos os que começaram**, por assento, inclusive quem caiu ou recuou (desenho: "a mesa identificada
     pelos heróis dela, elenco que começou a subida");
   - andar = o mais alto vencido (`andar_maximo`, o critério do PR 06): a derrota no 20 grava 19, a conclusão grava 20;
   - turnos = os da subida.
   Nunca entra no quadro Solo. A ordem do ranking e a decisão aberta nº 4 (grupo completo × cada participante) são do
   PR 10.
8. **Recuo com queda pendente na mesa é recusado** (como `abrir_andar` e `concluir`): a queda é aplicada antes. Isso
   deixa a ordem dos marcos simples, e o serviço aplica as quedas logo depois da rodada. Quem caiu e tenta recuar
   recebe "quem caiu já caiu", e quem já saiu pela queda recebe "já saiu pela queda".
9. **Conclusão no 20:** a `rodada` conclui sozinha quando não há queda pendente (como o `agir` do solo). Com queda
   pendente, a conclusão vem quando a última queda é aplicada (`_depois_da_saida`). Quem está de pé conclui com 100%.
   `recuar` no topo conclui a mesa inteira (como o solo: quem venceu o topo conclui, não recua).
10. **Saída do anfitrião (R12):** a subida não depende do anfitrião depois da entrada. Ele cai ou recua como qualquer
    um, e a mesa segue (testado: o fraco é o anfitrião).
11. **Decisão aberta nº 9 (chefe e último herói caem juntos), no grupo:** fica a leitura do PR 07 (vitória da mesa).
    Quem caiu nesse andar sai pela queda, no andar da queda, sem o marco dele. Se ninguém fica de pé, a subida
    encerra por queda e o recorde fica com o andar vencido.
12. **Mesa recua junta:** não há chamada própria. Cada um recua, e o último encerra com motivo `recuo`. Uma
    `recuar_mesa` seria só açúcar para o PR 11.

## Andamento

- [x] Item 0: Poço recusado no solo (`8286244`).
- [x] Doc da fase (este arquivo).
- [x] Store: andar da queda, perda e encerramento na saída individual, recorde da mesa (`2db2e88`).
- [x] `torre_marcos.alcance_do_heroi` com a queda pendente (`2db2e88`).
- [x] `app/torre_grupo_saida.py` e os ajustes em `torre_grupo` (`7756aef`).
- [x] Testes (SQLite + PG): `tests/test_torre_grupo_saida.py`, 22 verdes, 0 pulados (`87a011d`).
- [x] Docstring do `torre_encerrar_subida` (resto não commitado antes do restart do ambiente, conferido: `ad9ead8`).
- [x] Mutações, refeitas depois do restart (SQLite, `tests/test_torre_grupo_saida.py`):
  - andar da queda = `andar_atual` derruba 2;
  - perda ignorada na saída individual derruba 5;
  - o último a sair não encerra derruba 2;
  - alcance sem a queda pendente derruba 1.
- [x] Vizinhança refeita depois do restart: Torre ×8 (as 7 + esta) com **199 verdes** (127 SQLite + 72 PG, 0
  pulados); mesas e Krampus com **121 verdes**; `ruff check .` limpo; catraca exit 0.
- [x] RESUMO e checkpoint final. **Frente concluída.**
