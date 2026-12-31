# Cartão 268 (reteste) — os ícones das técnicas da Árvore cortados

Frente Conta 2. Branch `conta2/268-icones-tecnicas-cortados`, worktree `conta2-268-wt`, da `ssh/main` `073f53a3`.
PR em draft.

## Pedido

Veredito FALHA do Bambu no lote (desktop): na Árvore, os ícones das técnicas aparecem cortados. Conferir se a correção
do #645/#646 cobriu as Vias e não as técnicas, ou se é outro corte. Reproduzir em 360×640, 412×892 e 1366×768, provar a
causa, corrigir.

## Diagnóstico (provado)

- **Não é o mesmo corte do #628/#645.** As Vias (selos do centro) usam outra arte e outro recorte (`-roda`, círculo da
  caixa) e saem inteiras. O corte está só nas técnicas, que desde o #645 recortam a arte na borda de pedra **medida
  por arte** em `static/img/tecnicas/bordas.json` (`scripts/arte/medir_borda_icones.py`).
- **A medida da pedra cai para dentro da borda.** O medidor pega a maior queda de brilho no perfil radial, que é o fim
  do aro claro da pedra, não a borda de fora: depois dele vem o contorno escuro da pedra (mais escuro que o fundo) e,
  em várias artes, um trecho de pedra escura. Medido nas 83 artes, a borda de fora fica 0,008 a 0,07 da largura além
  da medida (67 artes com contorno escuro detectável).
  - Pior caso, `magia_raio_linha` (Raio em Linha): medida 0,351, que é a borda **de dentro** do anel; o recorte tirava
    o anel de pedra inteiro e cortava as gemas ao meio (provas `raio-linha-antes/depois.png`).
  - Caso típico, `energia_golpe` (Golpe de Energia): 0,374 → 0,402; o contorno de fora da pedra e a base das gemas
    sumiam (`golpe-energia-antes/depois.png`).
- Vale nas 3 larguras (o mesmo recorte, só a escala muda); no desktop os nós ficam maiores (44–54 px contra 26–38 px no
  celular) e o corte aparece, por isso o veredito saiu no desktop.
- Reprodução: script de tela em 360/412/1366 (nós visíveis, `getBBox` do recorte × tamanho da arte, captura 2×) e
  sobreposição do contorno do `arvore.js` sobre cada arte crua (`tmp-conta2/rpg-ux-268/contorno.py`): pixels claros da
  pedra/gemas fora do recorte, soma das 25 piores artes **25 813 → 13 224** (o que sobra é raio/brilho da pintura
  saindo do medalhão, que o recorte de pedra corta de propósito desde o #645).
- Descartado: a opacidade baixa de outros nós no desktop é o foco do ramo (`.arvore[data-ramo]`, 0,28), de propósito;
  a carta (pergaminho) usa a mesma medida e melhora junto, sem corte de ancestral.

## O que foi feito

- [x] `scripts/arte/medir_borda_icones.py`: depois da queda, procura o contorno escuro de fora (raio 0,34–0,47 com
  brilho abaixo do fundo); se existe, a pedra vai até o fim dele. Nunca encolhe a medida antiga.
- [x] `static/img/tecnicas/bordas.json` regerado pelo script (pedra 0,355–0,445; teto do teste é 0,45).
- [x] `tests/test_arvore_icones.py`: teste novo, falha na base e passa aqui (Raio em Linha ≥ 0,41, Golpe de Energia
  ≥ 0,395). O teste que refaz a medida de toda arte segue igual.
- [x] Sem mudar JS nem CSS (o servidor manda `iconeBorda`); sem pin `?v=` novo.

## Gates (fora do tmpfs)

- [x] `ruff check .` limpo; `python scripts/catraca.py` exit 0 (os mesmos "3 melhoraram" da base)
- [x] pytest focado (`test_arvore*.py` + os que citam bordas/medalhão): **290 passed**
- [x] JS `tests/js/arvore-medalhao-pedra.test.mjs`: 5/5
- [x] Tela depois em 360×640, 412×892 e 1366×768 (servidor falso reiniciado, herói novo): `provas-cartao268-pedra/`
- [x] `checar-arvore.mjs` com herói novo no servidor reiniciado: **102 OK, 0 FALHA** ("Tudo certo.")
- [ ] CI 16/16 → merge pelo vigia (PR em draft)

## Divergências e observações

1. **16 artes sem contorno escuro** (a pedra só é um pouco mais clara que o fundo, com degradê) ficam com a medida do
   #645. Testei "último raio mais claro que o fundo": estoura no fundo com brilho (Amparo, Bola de Brasa até 0,46) e
   devolve o anel preto que o Erick tirou no 288. Ficou de fora de propósito.
2. A largura do triângulo das gemas (`GEMA_MEIA_BASE`) não mudou: 0,05 → 0,09 quase não muda os pixels de fora.
3. A borda fica alguns px maior em cada nó (o contorno escuro da própria arte volta). É a arte inteira, não o fundo.
