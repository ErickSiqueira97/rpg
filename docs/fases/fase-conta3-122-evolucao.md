# Cartão 122 — Sistema de Evolução (Missão 34, Astra) · decisões D-34.01–08 fechadas

Fonte da verdade do andamento. Branch `caju/cartao122-evolucao`, base `a141729e` (main). Dono: Conta 3.
Desenho: `missao34-astra-evolucao.md` (mesa) + Padrão Anti-IA. PR em draft, **sem merge**.

## Regras que o servidor impõe (resumo do desenho)

- Arma: 5 tiers × 4 níveis (T1.1 → T5.4, 19 passos pagos). Travas por tier: T2 nv 5 + rank D · T3 nv 9 + C ·
  T4 nv 13 + B · T5 nv 17 + A. Herói sem rank não passa do T1.
- Bônus de evolução: nv 2 = +1 ataque; nv 4 = +1 dano; troca de tier = +1 dano e +1 ataque. Teto no T5.4:
  **+9 dano / +3 ataque**, fora do teto de itens (somado à parte, com rótulo "evolução").
- Custo por passo: 1 Pedra de Evolução + Runas (tier de destino 1–5: 3.000/3.800/4.600/5.400/6.200 Runas por tier).
- Irreversível; a arma segue a mesma peça (id, proficiência, dado).
- Pedra de Evolução: drop em missão **concluída** (curta 5% · média 10% · longa 15%, +5 chefe, +5 rank S), teto
  1/dia/conta, estoque **da conta**, não se vende/compra/troca, fora da Loja.
- Pedras elementais (Fogo, Gelo, Raio, Ácido, Sombra, Luz): só na arma, encaixe no T2 (1º) e T4 (2º), nunca 2 iguais,
  500 Runas, trocar destrói a anterior. +1d4 do elemento no acerto, conta no limite de 2 fontes extras, respeita
  resistência/imunidade. Drop: missão longa 10% ou de chefe 15%.
- Maestria de técnica na Árvore: I/II/III por 500/1.500/3.000 Runas. I +1 dano; II +1 dano e efeito secundário
  +1 passo; III +1 dano e −1 PE (mín. 1). III de círculo 5 pede o Mestre final. Respec: técnica mantida conserva,
  removida devolve 100%.
- Trava de rank das bestas: não adestra besta de rank acima do próprio.
- **Zero Diamante** em qualquer caminho.

## Escolhas de implementação (divergências e lacunas nomeadas)

1. **Comprimento da missão**: os roteiros não têm campo curta/média/longa; só o texto de duração ("cerca de 12 a 14
   turnos"). O servidor deriva: maior número de turnos/rodadas ≤ 10 = curta, 11–14 = média, ≥ 15 ou várias
   noites/saga = longa. Função única em `app/evolucao.py`.
2. **Custo por passo**: o desenho dá Runas por tier (soma 23.000). O tier de destino divide o total pelos passos que
   chegam nele: T1 tem 3 (1.000 cada), T2–T5 têm 4 (entrada + 3): 950 · 1.150 · 1.350 · 1.550. Soma exata 23.000,
   conferida por teste.
3. **20 pedras × 19 passos**: de T1.1 a T5.4 são 19 passos, mas o desenho diz 20 pedras ("mínimo de 20 dias"). O
   último passo (T5.3 → T5.4, o teto) custa 2 pedras para fechar a conta. Registrado aqui como divergência.
4. **Estado por peça**: a arma é identificada pelo id do item (o jogo não tem instância única de item). A evolução
   mora na ficha do herói (`sheet.evolucaoArmas[id]`); duas cópias da mesma arma compartilham a evolução.
5. **Pedras elementais**: mesmo estoque da conta que a Pedra de Evolução (carteira de conta, uma moeda por pedra), com
   o mesmo extrato e chave idempotente.
6. **"Efeito secundário +1 passo"** (Maestria II): lido como +1 rodada na condição que a técnica aplica. Técnica sem
   condição recebe só o dano.
7. **Oficina da Casa (Missão 33)** e **adestramento de bestas** não existem no repo: entram só os ganchos (tier
   exposto no payload da arma; `evolucao.pode_adestrar(rank_heroi, rank_besta)` com teste). Sem sistema vizinho.
8. **Chefes A/S declarando faixa esperada**: tabela declarativa `FAIXA_ESPERADA_POR_RANK` (sem rebalancear chefes).

## Fatias (checkpoint vivo)

- [x] 0. Documento da fase + PR draft — **PR #749** (draft), aberto pelo conector em 30/12.
- [x] 1. Motor de evolução da arma (`app/evolucao.py`, `app/evolucao_store.py`, `app/rotas_evolucao.py`): tabelas,
      travas, custo, passo irreversível, bônus à parte no combate (`acao_ataque.py`), tile "Evolução +N" na Ficha.
      Commit `248ae74c`.
- [x] 2. Pedra de Evolução: estoque da conta (tabelas `pedras_conta`/`pedras_movimentos`, migração `evolucao_v1`),
      drop na conclusão paga solo (`turno_etapas.pagar_conclusao`) e mesa (`grupo_narracao`), teto diário. `6d482fa3`.
- [x] 3. Encaixes elementais: entraram no commit da fatia 1 (mesmo módulo e mesma rota): encaixe/troca destruindo a
      anterior, +1d4 no acerto dentro do limite de 2 fontes, resistência/imunidade do elemento.
- [x] 4. Maestrias na Árvore: `POST /arvore/maestria`, PE/dano/rodada no motor, respec da Árvore e da ficha com
      reembolso 100%. `9e9695ab`.
- Provas do motor: `tests/test_evolucao.py` (44) + `tests/test_evolucao_conclusao.py` (2, Farol jogado pela API até
  a conclusão paga; abandono não dropa). Vizinhança (38 arquivos: Árvore, economia, Diamante, combate, técnicas,
  conclusão): **640 passed**. ruff limpo; catraca sem piora (`_extra_damage` ficou ≤ 13 com dois ajudantes).
- [ ] 5. Telas: Mochila (seção Pedras + Forja da arma com antes/depois), Ficha (selo de tier, "Evolução +N"), Árvore
      (estrelas e Aprimorar). Prints 360×640, 412×892, 1366×768.
- [ ] 6. Gates (ruff, catraca, stylelint, JS), vizinhança, resultado e nota do Painel.

## Andamento

- 30/12: frente aberta; leitura do desenho, do Padrão Anti-IA e do código (carteira, combate, Árvore, respec,
  conclusão de missão).
