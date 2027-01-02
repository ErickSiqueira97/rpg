# Fase 438 — rodízio do narrador no teto (slots mortos)

Branch `caju/cartao438-rodizio-narrador` (worktree `wt-sasa-438`). Executora: Sasa (despacho do Erick, 01/01 15:13).
Brief: `briefs-fila-01-01/brief-conta2-438-rodizio-narrador.md`. A mesa abre o PR.

## Evidência de partida (painel ADM, 01/01 ~15:09)

3.073 chamadas, 1.696 sucessos (1,81 chamada por sucesso), 184 cota, 585 timeout, 87 formato, 521 "outras";
reserva 48/454 turnos = 11%. OpenRouter e Z.ai: configurados, livres, **0 chamadas**. Gemma 31b: 922 chamadas,
63 sucessos, 581 timeouts.

## Checkpoint

- [x] 1. Diagnóstico por código + simulação (`/tmp/probe438.py`, refeito em teste):
  - OpenRouter/Z.ai **não estão na cadeia**: a fila de produção é a `FILA_DO_JOGO` (o `cloudflare` puro vira
    `llama-3.1-8b-instruct-fast`, como o painel mostra) e ela não lista `zai` nem `openrouter`. O painel diz
    "configurado" porque olha só a chave (`provedores_do_painel`), não a cadeia. Se eles estivessem na lista, o
    rodízio os poria na FRENTE (fração 0), então o defeito não é a ordem.
  - Gemma 31b com peso 350 (igual ao 26b) rende 63 sucessos por dia.
  - Cloudflare: o slot real (llama) cai no peso do provedor (220), o mesmo número do slot qwen. Isso não mata o slot.
    A pausa até 21:00 é de cota diária; como houve 0 chamadas hoje, ela veio de ontem ou do "Testar provedores",
    que não conta chamada.
- [x] 2. Mudança 1: OpenRouter e Z.ai com chave, fora de NARRADOR_PROVEDORES, entram no fim da cadeia
  (`CAUDA_GRATIS`). Teste: no estado de 01/01 a fila os alcança.
- [x] 3. Mudança 2: peso padrão do Gemma 31b 350 → 60, atrás do 26b. Teste: no rodízio o 26b vem antes e o 31b leva a fatia do peso (60/410 ≈ 15%) dos lentos
  (sem a folga do 1º da lista).
- [x] 4. Gates: ruff ok, catraca ok, 46 arquivos de vizinhança (476 testes): 475 ok + 1 flake de tempo sob -n 4 (passa 3/3 sozinho, não usa a fila).
- [x] 5a. Relatório em `comentarios/438-sasa-2027-01-01.md` (diagnóstico por slot, capacidade, próximos experimentos).
- [ ] 5b. **Push pendente**: o proxy da sessão derruba o SSH (`Connection reset by 198.19.0.1 port 3128`) em 5
  tentativas (01/01). A branch está pronta localmente. Comando:
  `git -C ~/workspace/orquestracao-claude/wt-sasa-438 push ssh caju/cartao438-rodizio-narrador`

## Correção do CI do PR #873 (retomada 3, 01/01 ~22:35)

- [x] 6. Remoto em `3d849c9c` (ancestral do local); local `d7705d07` = main mergeada + README. Push SSH caiu no proxy.
- [x] 7. CI do `3d849c9c` (run 53184554434): só o passo `pytest (grupo 1 de 2)` da 3.12 falhou; o portão é reflexo.
  Lint (ruff + catraca) passou no CI e passa local no head mergeado. A 3.13 (suíte inteira) passou.
- [ ] 8. Reproduzir o grupo 1 local (`--splits 2 --group 1`) e achar a causa.
- [ ] 9. Corrigir, gates verdes, push.

## Divergências do plano

- A correção (a) muda a semântica de NARRADOR_PROVEDORES: antes, provedor fora da lista ficava fora da fila; agora
  OpenRouter e Z.ai com chave entram no fim. O Hugging Face continua só se estiver listado, porque gasta crédito.
  Para tirar um deles, remova a chave.
- Se o `.env` de produção tiver `NARRADOR_PESOS` com `gemini:gemma-4-31b-it:350` (a sugestão do `.env.example`),
  o `.env` vence o padrão. Nesse caso, a mudança 2 só vale quando alguém trocar esse valor no `.env`.
