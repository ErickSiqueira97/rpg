# Cartão 358 · Cogumelos: a narração avança, o estado não

Branch `caju/cartao358-cogumelos`, base main `d080027c`. Conta 2. Sem merge.

## O caso (Bambu, 30/12 13:15–13:19; reteste do trio QA 17:37, pós-#755)

Caverna dos Cogumelos Cantores, solo, rank E, Alexandrina nível 4. A narração entra na câmara da gruta e dá pistas
lá dentro, mas o objetivo "Seguir o canto até a gruta ao pé do morro" fica 0/1, sem recompensa e sem fim alcançável.
Não é a família 316/352 (finalização não atômica): o #755 já estava em produção no reteste.

## Checkpoint (fonte da verdade)

- [x] 1. Leitura do roteiro e do crédito do marco
- [x] 2. Reprodução determinística pela API na main d080027c (commit `537c34fc`)
- [x] 3. Causa raiz nomeada (abaixo)
- [x] 4. Correção na causa: motor (`bdce661c`) e máquina de missão (`f2791185`, `8cd2cd81`)
- [x] 4a. Testes do cartão: 15/15 na branch; na main d080027c, 13 reprovam e os 2 guardas de aceitação passam
- [x] 5. Gates (31/12, head `c0faa041`): suíte inteira `-n 4` = 7838 passed, 127 skipped, **1 failed**:
  `test_carga::test_cem_jogadores_simultaneos` (p95 48,9 s > 30 s, máquina carregada). Flake de carga pré-existente:
  isolado passa 3/3 na branch (29,6 s / 32,8 s / 31,0 s) e passa na base `d080027c` (33,6 s); o diff não toca o
  caminho da carga. (O F a ~29% do log da sessão anterior, morta por falta de memória, não foi identificado; na
  rodada inteira de hoje a única falha é esta.) Focados 358 + vizinhança (27 arquivos: marcos, objetivos, mapas,
  passo da cena, gerador/portão): 584 passed, 12 skipped. `ruff check app tests scripts` verde; `catraca.py` verde
  (54 funções > 12, mypy do motor 0). Sem conflito com a main `eba6095a`.
- [x] 6. Push feito (`827c735a` no remote). PR draft: o conector do GitHub foi negado nesta sessão; título e corpo
  prontos em `conta2-358-resultado.md`, para a mesa abrir.
- [x] 7. Resultado em `conta2-358-resultado.md`

## Causa raiz: duas travas no mesmo passo

1. **O botão do mapa não movia o herói na Caverna inteira.** O importador cria um ponto por marco, com o lugar do
   marco como nome. A Caverna tem dois marcos por lugar ("Primeira câmara da gruta" ×2, "Beira do lago luminoso" ×2,
   "Ilha do lago" ×2). `app/mapas._chaves_dos_pontos` só aceita como chave a palavra que um único ponto tem; com os
   pontos em pares, nenhum ponto tinha chave, `destino_declarado` nunca achava destino e "Sigo para Primeira câmara da
   gruta…" deixava o herói em Brejo Claro. A narração contava a entrada; o estado não saía do lugar.
2. **O crédito `local_alcancado` não era lido pelo motor.** O importador declara "o motor marca quando o herói chega
   ao local do marco no mapa" e o portão exige o ponto, mas nenhum código do motor lia esse crédito. A chegada só
   valia pela heurística do rótulo ("alcançada/chegada"), e "A origem do canto localizada" não casa com ela. Mesmo
   com o herói na câmara e o narrador mandando o marco, o motor recusava (chegar não é teste vencido). E, com
   `bocaDaGruta` aberto, o passo da cena na câmara era ele, não os esporos: o golpe nos esporos (cartão 345) também
   não virava teste.

## Correção

- `app/mapas.py`: pontos com os mesmos nomes são **um lugar só** (`_lugar`): a palavra conta uma vez por lugar na
  chave, e `destino_declarado` aceita achados que são todos do mesmo lugar. Citar dois lugares diferentes segue com a
  narração. A regra virou `chaves_do_mapa(dados)` (pura, sobre o JSON do mapa), para o importador e o portão usarem.
- `app/engine/passo_da_cena.credita_chegada` (chamada em `validate_narrator_patch`, ao lado do `credita_passo` do 345):
  o marco `local_alcancado` aberto dá baixa quando o herói está no ponto dele (o local que o motor ou a narração
  aceita trouxe, pelo mesmo casamento que desenha o herói no mapa). Sem teste, sem o narrador mandar `marcos`. A
  abertura e a Prova da Guilda não creditam.
- **Máquina de missão** (diretiva do Erick, 30/12): o importador (`entrada._nevoa`) e o portão (P2) recusam marco
  `local_alcancado` num ponto sem palavra própria no mapa (o botão não levaria até lá).
- **As duas missões que já tinham nascido assim** (achadas pelo guarda da máquina): o Labirinto dos Espelhos
  ("Poço seco" cabia em "Poço seco da praça", a partida) e as Minas do Rei sem Sombra ("Boca da mina" era a própria
  partida; o importador de hoje já a recusaria, ela é anterior ao #313). Só o lugar do marco de chegada mudou:
  "Fundo do poço seco" e "Poço da descida". O mapa do Labirinto é o que o gerador escreve (teste
  `test_o_mapa_da_missao_02_no_repositorio_e_o_que_o_gerador_escreve`); no das Minas, só o `subtitulo` foi trocado
  à mão, porque regerar também acrescentaria a névoa (outra mudança, fora deste cartão).

## Prova

`tests/test_cartao358_cogumelos.py` (sem rede e sem IA, narrador roteirizado):
- o caso exato (botão do mapa ou frase livre, com e sem o narrador mandar o marco): chegar à câmara cumpre
  "Seguir o canto";
- a Caverna inteira pela API, sem o narrador mandar marco nenhum: chegada → esporos (golpe vira o teste do passo) →
  aldeões (escolha + Persuasão) → nota certa (pistas de Ivo) → Madre acalmada (20 natural) → botão da decisão →
  `concluida`, `xpPago`, Runas e a Ampola de Seiva Cantora;
- toda missão do catálogo com `local_alcancado`: o botão leva ao ponto, chegar dá baixa, a abertura não;
- dois marcos no mesmo lugar: chegar cumpre só o de chegada, e o passo da cena passa aos esporos;
- importador e portão aceitam as três missões do repositório e recusam o ponto sem nome próprio.

## Observações fora do escopo (para a mesa)

- Frase livre "Ajudo o fungo a viver…" não decide o desfecho (sem verbo de decisão); o botão "Decido: …" decide.
- O importador grava `resistencias` do chefe mas não `vulnerabilidades` (a Madre é vulnerável a fogo no YAML).
- Acalmar a Madre pede 20 natural (regra geral do chefe): caminho pacífico quase fechado numa missão rank E.
