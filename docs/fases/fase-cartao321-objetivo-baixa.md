# Cartão 321: o objetivo dá baixa quando a ação é feita

Relato do Erick (29/12 17:40, produção, A Longa Geada de Vau das Candeias). A tela mostrava "Falta: ler as marcas na
neve depois da garganta, em Trilha de cascos acima da garganta". Ele clicou na ação, a narração leu as marcas e a
linha "Falta" ficou. Depois ele derrubou Rimo-Pardo e o confronto não levou ao fim: a missão só concluiu quando ele
clicou na decisão. Ordem do dono: corrigir no motor, para todas as missões.

## Checkpoint

- [x] Reproduzido na main (f6b62e4a) pela API, com o narrador roteirizado da Geada (`tests/test_objetivo_da_baixa.py`)
- [x] Causa raiz nomeada (abaixo)
- [x] Correção no motor (`_acao_cumpre_o_marco` em `app/engine/npcs.py`, chamada em `depois_da_acao`)
- [x] Provas: 3 testes novos reprovam na main e passam com a correção; os 3 guardas (parcial, falha, pista que não é
  a ação do marco) passam nos dois lados
- [x] Gates: ruff e `scripts/catraca.py` limpos
- [ ] CI do head verde: **bloqueado**. O conector recusou `create_pull_request` (permissão de escrita não concedida) e o
  `gh` está sem login. O CI só roda em `pull_request`. Branch publicada; falta abrir o PR em draft
- [x] Suíte inteira local (fora do tmpfs): 7495 passam; só `test_carga` (p95 > 30 s) reprova, e ele oscila igual na
  main (main 31,6 s reprovou numa rodada; a correção passou em 30,1 s e 31,8 s)
- [x] Resultado em `sasa-321-resultado.md` (retomada pela Sasa: a Conta 2 ficou sem assinatura)

## Reprodução (main f6b62e4a)

Depois da garganta, o jogador manda o texto do botão: "Ler as marcas na neve depois da garganta".

- O motor rola Sobrevivência 17 vs CD 12 (sucesso) e libera a pista "pegadas": "🔎 Pista: Na neve depois da garganta…".
- `marcasNoChao` continua `False`, e `dicaPendente` continua "Falta: ler as marcas na neve depois da garganta…".
- Com o chefe derrubado (`cervoSuperado: True`), `fase` não vira `desfecho`: o passo das marcas, ainda aberto, segura
  o fim. A decisão só aparece depois, pelo caminho de fim travado.

## Causa raiz

`marcasNoChao` não é um marco narrativo comum. É o `marcoAoIdentificar` do ator Gerlo Cardo. Quem o grava é só
`_revelar` (`app/engine/npcs.py`), chamado por `_liberar_pista` quando a soma do `peso` das pistas reveladas do ator
chega a `pistasParaIdentificar` (3). Enquanto isso não acontece, `marco_bloqueado` faz `validate_narrator_patch`
recusar o marco, mesmo que o narrador o mande.

A tela, porém, pede uma ação só: o "pendente" do mapa ("Ler as marcas na neve depois da garganta"). Essa ação libera
uma pista de peso 2. Então fazer exatamente o que a tela pede nunca basta: falta 1 de peso, e ninguém diz isso ao
jogador. O mesmo molde (marco ligado à identificação de um ator) está em mais de 100 atores do catálogo.

O chefe não tem defeito próprio. `_mark_engine_progress` (`app/engine/resolve.py`) grava o marco de inimigo quando o
PV chega a 0. Mas `em_desfecho` exige todos os marcos do meio, e o das marcas seguia aberto. Para o jogador, o
confronto não contou.

## Correção (no motor, todas as missões)

`_acao_cumpre_o_marco` (`app/engine/npcs.py`), chamada em `depois_da_acao`: o motor revela o ator e o marco dá baixa
no mesmo turno quando cinco condições valem juntas. Divergência do plano acima: a primeira versão aceitava **uma**
raiz de `raizes_do_marco` e quebrou 5 testes de contratos com duas pistas de propósito (Contrapeso, Estrada de Brasa,
Horto, Pedágio). Neles, "o ritmo" ou "o casarão" é um dos pontos que somam. Ficou a regra estreita:

1. a ação cita **todas** as raízes do objetivo que a tela mostra (o `pendente` sem o verbo);
2. o teste é vencido (sucesso ou crítico);
3. a pista desse ator sai no mesmo turno;
4. o método é investigar, observar, arredores ou conversar;
5. a ação não é só andar.

O parcial (cartão 163), a falha e citar só um pedaço do objetivo ("olho a neve em volta") continuam somando peso.

## Parentesco

PR #728 (cartão 312, fail-forward): merge limpo com este PR, e os testes dos dois passam juntos. Sobreposição de
comportamento: no #728, a terceira falha seguida vira `resultado: "sucesso"` com `comCusto`, então `npcs.grau` lê
"sucesso". Com os dois na main, a terceira falha numa ação que cita o marco do ator (ler as marcas três vezes e errar)
fecha o marco pelo avanço com custo, e não só libera a pista, como o #728 prevê hoje. Decidir no PR que entrar por
último: aceitar (a história anda) ou excluir `comCusto` em `_acao_cumpre_o_marco`. Não resolvido aqui.
