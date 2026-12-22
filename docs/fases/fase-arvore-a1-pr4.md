# Árvore de Habilidades — Lote A1, PR4: a TELA (teia) + selo por técnica + painel de uso na missão (+ PR4b: respec)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr4-tela`, base `main` `02966a1`
(PR1 #352, PR2 #359 e PR3 #363 mergeados). Conta 3. Referências: `brief-lote-a1.md` (§3.6, §7, §8, adendo "a Árvore
é o painel de uso na missão", "Referência visual"), `docs/fases/fase-arvore-a1-pr3.md`, protótipo aprovado pelo Erick
em 21/12 20:47 (`ts-spaces/arvore-de-habilidades-prototipo`). Aceite do Erick: **lapidar o design e o espaçamento
entre os ícones** + **ícone por técnica** ("lembrando que tem os ícones", 21/12 20:57).

**Decisão de doc:** o PR4b (respec mínimo, branch `caju/arvore-a1-pr4b-respec`, empilhada) ganha a sua própria
seção no fim DESTE documento (um doc só para a sequência PR4a→PR4b; o PR4b atualiza a seção dele no próprio PR).

Tudo atrás de `FEATURE_ARVORE` / `settings.feature_arvore`. Flag desligada = respostas e telas de hoje, byte a byte.

## Plano (PR4a)

1. [ ] Doc da fase (este arquivo) + PR aberto antes de codar.
2. [ ] Motor sem regra nova: `_barrado_pelo_caminho` partido em três conferências (caminho, atributo, camada) para a
   carta itemizar o que falta — mesmo texto, mesma ordem (PR3 segue verde).
3. [ ] Selos por técnica: `app/arvore_selos.py` (gerador) → `app/arvore_selos.json` (mapa versionado id → família,
   forma, detalhe, moldura) + `scripts/gerar_selos.py --conferir`; testes de cobertura (todo id de
   `arvore_nos.json`) e unicidade (nenhum id com a especificação completa de outro).
4. [ ] Estado da teia: `app/arvore_tela.py` — posições calculadas (tronco × galho × camada, espaçamento mínimo
   garantido e testado), estado por nó (aceso / herança / caminho de herança / suspenso / disponível / travado com
   motivo e o que falta itemizado), saldo, pontos, PE, progresso por tronco, Mestres por portão, caminho até um alvo.
5. [ ] Rotas (`app/rotas_arvore.py`): `GET /api/personagens/{id}/arvore[?alvo=]`, `POST …/arvore/aprender`
   (`aprender_no` pela `store.spend_runas_on_character`), `POST …/arvore/mestre` (`concluir_mestre`). Flag
   desligada: 404 `nao_encontrado`. `/api/saude` ganha `arvore: true` só com a flag ligada.
6. [ ] Tela do hub: aba Técnicas → teia (`static/arvore.js` + `static/arvore.css`, módulo baixado só ao abrir a aba).
   Pan, pinça, busca, filtro por Via e galho, carta da técnica, "Acender o caminho", Aprender sem reload,
   cabeçalho (saldo, PE, progresso por tronco), A14 (caminho tracejado, sem gravura), selo de herança, suspensão.
7. [ ] Painel de uso na missão: a aba Técnicas da partida abre a MESMA teia em modo uso (aceso → Usar, custo de PE).
8. [ ] Testes pytest focados + vizinhança; `ruff check`; `python scripts/catraca.py`.
9. [ ] `scripts/ux/checar-arvore.mjs` (360×640, 412×892, 1366×768) + prints em
   `~/workspace/orquestracao-claude/prints-arvore-pr4/`.
10. [ ] Corpo do PR, push, fila, checkpoint final.

## Checkpoint

- (vazio — atualizado a cada passo)

## Divergências (nomear no corpo do PR)

- (a preencher)

## PR4b — respec mínimo (seção do PR empilhado)

- Ainda não começado. Plano: `POST …/arvore/respec/previa` (não muta), `POST …/arvore/respec` (apaga só nós `ponto`,
  devolve os pontos pagos, preserva herança/caminho/concedidas, revalida Mestres, conta respecs em `sheet.arvore`,
  1º grátis, seguintes = Runas do rank E 50 · D 80 · C 150 · B 250 · A 400 · S 600), fora de missão
  (`rotas_comum._missao_ativa`), flag desligada = rota inexistente.
