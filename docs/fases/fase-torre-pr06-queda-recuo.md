# Torre Infinita — PR 06: queda e recuo (o fim da subida solo)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr06-queda-recuo`, empilhada no head do
PR 05 (`39ababb`: PR 01 catálogo + 02 persistência + 03 combate solo + 04 continuidade + 05 marcos). Passo 6 do
checklist do Astra (Missão 9). Só **solo**: grupo é dos PRs 07–09. Sem interface e sem rota pública (PR 11). Sem
push e sem PR: a publicação é da mesa.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`, piloto APROVADO pelo Erick em 21/12/2026, 22:39), item 5: "entre
  andares, o jogador pode encerrar a subida e guardar as recompensas"; "morrer encerra a subida com metade das
  recompensas de marco". Lote piloto, linha 69: "Morrer encerra a subida com 50% e o herói sai vivo com 1 PV, a
  Torre não mata personagem permanente".
- Checklist do Astra, item 6: "interceptar 0 PV antes das salvaguardas, saída com 1 PV, perda de metade dos marcos,
  recuo só entre andares com 100%". Máquina de estados: Combate = só combater; Intervalo = recuar/descansar;
  Queda/Recuado/Encerrado = nada. Fechar a aba não equivale a recuo.
- Riscos: **R04** (morte permanente indevida), **R06** (recuo durante golpe fatal), R05 (retomada), R02/R15 (pagar
  duas vezes).
- Peças prontas: o gancho `queda_pendente` (PR 03), a reconciliação da mochila na saída (PR 04), a liquidação e
  `torre_marcos.abertos`/`liquidar(..., perder=)` (PR 05), `torre_gravar_recorde` (PR 02).

## Plano

1. **Módulo novo `app/torre_saida.py`** (o motor já tem 446 linhas): `cair`, `recuar`, `concluir`, a regra da
   metade (`a_perder`) e a leitura `saida_do_heroi`.
2. **Uma transação só por saída.** `torre_encerrar_subida` ganha três opções, todas dentro da transação que já tira
   o herói de `ativo` (mochila do PR 04 + marcos do PR 05):
   - `pv_saida`: o PV com que o herói sai (1 na queda);
   - `perda`: a função que escolhe quais marcos abertos se perdem, chamada **dentro** da transação sobre os marcos
     lidos ali mesmo (nenhum marco escapa entre ler e gravar); o resto liquida;
   - `recorde`: grava o recorde solo (andar vencido + turnos) pelo mesmo `ON CONFLICT` do PR 02.
   Processo que cai no meio não deixa nada pela metade: ou a saída inteira grava, ou nada grava e a subida continua
   ativa com a queda pendente (a chamada seguinte refaz).
3. **Queda** (`cair`): só com `queda_pendente`. Sai com 1 PV, sem morte (a ficha persistida não muda), perde a
   metade dos marcos abertos desta subida e liquida o resto; recorde registrado.
4. **Recuo** (`recuar`): só na etapa `intervalo`. Recusado no meio da luta e com queda pendente. Guarda 100% (a
   liquidação do PR 05), sai com o PV/PE com que estava, recorde registrado.
5. **Conclusão** (`concluir`): vencer o andar do topo (20 no piloto) encerra como `conclusao`, com 100% e recorde 20.
   O `agir` chama sozinho na vitória do topo; `concluir` também é público e idempotente (retomada).
6. **Abandono**: não muda. Segue estacionando em `pendente` (decisão aberta, nomeada de novo).
7. **Idempotência**: repetir `cair`/`recuar`/`concluir` numa subida já encerrada pelo mesmo motivo devolve o mesmo
   resultado sem gravar nada; por outro motivo, recusa.
8. Testes (`tests/test_torre_saida.py`, SQLite e PG), vizinhança, `ruff`, catraca, RESUMO.

## Leituras e escolhas PROVISÓRIAS (a confirmar pelo Erick)

- **Decisão aberta nº 2 (metade com número ímpar):** o desenho não diz. Leitura conservadora: **perde o teto da
  metade** (5 abertos → perde 3, guarda 2; 1 aberto → perde 1). O que o herói guarda arredonda para baixo, o mesmo
  sentido do piso dos 25% do PR 04, e ele nunca guarda mais que os 50% do lote piloto.
- **Quais se perdem:** **os maiores** (os andares mais altos, que são os de mais Runas e os últimos alcançados).
  Leitura conservadora: o que ficou em risco por último é o que a queda leva. Constante fácil de trocar.
- **"A ficha fora da Torre reflete 1 PV" (decisão aberta nº 10):** o jogo não guarda PV atual fora das missões:
  toda aventura nasce com `vidaMax` (`fresh_world`). Escrever 1 PV na ficha pediria que as aventuras o lessem, o
  que muda o jogo fora da Torre (fora dos limites). Aqui: o participante sai com `pv = 1` e estado `caido` (nunca
  morte), a ficha persistida não muda, e `torre_saida.saida_do_heroi` expõe o PV de saída para quem decidir usá-lo.
- **Recorde:** o "andar alcançado" é o **mais alto vencido** (`andar_maximo`), o mesmo critério do alcance dos
  marcos no PR 05 (caiu no 7 → recorde 6). Subida sem nenhum andar vencido não grava recorde.

## Andamento

- [x] Doc da fase (este arquivo).
- [x] Store: `torre_encerrar_subida` com `pv_saida`, `perda` e `recorde` na mesma transação; `torre_ultima_saida`.
- [x] `app/torre_saida.py`: cair, recuar, concluir, a regra da metade, a leitura da saída; conclusão automática no
      `agir`. Torre ×5 antiga verde no SQLite (79 verdes) depois da mudança.
- [x] Testes novos (`tests/test_torre_saida.py`): **34 verdes** (17 casos × SQLite e PG, 0 pulados). Mutação: sem a
      perda → 7 caem; recuo liberado na luta → 1 cai; sem o 1 PV da saída → 4 caem.
- [x] Vizinhança verde: Torre ×5 (SQLite + PG) **108 verdes**; mesas e economia **152 verdes**. `ruff check .` limpo;
      `python scripts/catraca.py` exit 0 (54 acima de 12, nenhuma nova; mypy do motor 0).
- [x] RESUMO.md e checkpoint final. **Frente concluída**: sem push e sem PR (a publicação é da mesa).
- [x] **Rebase de 23/12 sobre o #411 atualizado** (`caju/torre-pr05-marcos` @ `9fdb0627`, que já traz o #410 em
  `8591b937` e a main `6f5d5d2e`): `git rebase --onto caju/torre-pr05-marcos 39ababb5 caju/torre-pr06-queda-recuo`.
  Backup do head antigo: `backup/torre-pr06-pre-rebase-9a73db41`. **Nenhum conflito textual**, mas o merge
  automático estragou o `RESUMO.md`: pôs a seção "Rebase de 23/12" do PR 05 dentro do RESUMO do PR 06 e apagou o
  resto do RESUMO do PR 05. Refeito em `1d1b3833`, na regra da cadeia: o do PR 06 em cima e o do PR 05 (com PR 04 e
  #417 dentro) intacto embaixo. Código: o patch dos 3 commits é idêntico ao antigo (diff de diffs vazio).
  Verificação com PG 16 descartável: Torre ×6 **142 verdes, 0 pulados**; economia/pagamentos 69 (PG); mesas e
  economia 152 (SQLite); `postgresql_*` + `retrato_upload` 38 verdes (o `test_importacao_e_operacoes_financeiras`
  exige banco vazio: verde com banco recriado). `ruff check .` limpo, `catraca.py` exit 0.
  **Checkpoint: rebaseado, sem push** (a mesa publica na ordem da cadeia).
