# Cartão 75 — plugar os ícones de técnicas prontos que faltam na Árvore

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/cartao75-icones-plugue`, base `main` `f9d24c2`
(#781). Sasa (conta padrão), ordem da mesa (Caju). A mesa abre o PR pela branch.

## Escopo

- Fonte: `~/workspace/your_files/icones-arvore-23-12/tecnicas/<via>/<id>.webp` (1024×1024, família FLUX.2).
- Destino: `static/img/tecnicas/<id>.webp`, pasta plana, **256×256, WebP q80, PIL LANCZOS** (o mesmo tratamento do
  #580), arte como está: a borda de pedra é a borda (#645/#646), sem círculo nem moldura. `bordas.json` regerado por
  `scripts/arte/medir_borda_icones.py`.
- **Fora desta leva:** os 6 de Aura do lote de 30/12 (`aura_brado_racha`, `aura_couraca`, `aura_estalo`,
  `aura_onda_choque`, `aura_onda_sismica`, `aura_pulso_acelerado`): aguardam a palavra do Erick.

## Plano

1. [x] Doc da fase (este arquivo): `72fa293`.
2. [x] Reconciliação fonte × jogo (abaixo).
3. [x] Plugar os que faltam + `bordas.json`: `12e2160` (Fôlego 20), `1d7442a` (Aura 6), `1be82af` (`energia_barreira`).
4. [x] Trocar os 8 plugados que tinham versão final mais nova (commit separado, ver Divergências).
5. [x] Gates (abaixo).
6. [x] Push (`ssh`) + relatório `~/workspace/orquestracao-claude/sasa-icones-resultado.md`.

## Reconciliação (31/12)

- Fonte: **116** ícones (Aura 12, Energia 5, Fé 28, Fôlego 21, Grimório 26, Rancor 24).
- Já plugados: **83** (todos com o mesmo id na fonte). Os do Hub antigo (`grimorio-*-{64,128,256}.webp`) não contam.
- Faltavam **33**; menos os 6 de Aura de 30/12 = **27 plugados**, todos com id em `app/arvore_nos.json`:
  - Fôlego Interior (20, fecha a Via): `folego_corpo_turvo`, `folego_dragao_trovao`, `folego_lamina_vendaval`,
    `folego_passo_piscante`, `folego_respiracao_calma`, `folego_selo_brasa`, `folego_selo_fogo`, `folego_selo_golpe`,
    `folego_selo_sol`, `folego_selo_tempestade`, `magia_corpo_nevoa`, `magia_folego_nevoa`, `magia_halito_fera`,
    `magia_invisibilidade`, `magia_lamina_brasa`, `magia_leque_fogo`, `magia_nuvem_raios`, `magia_passo_sem_rastro`,
    `magia_pe_no_ar`, `magia_teleporte_curto`.
  - Aura (6): `aura_impacto`, `aura_onda`, `aura_pele_ferro`, `aura_punho`, `aura_punho_partemuros`, `magia_gravidade`.
  - Energia (1): `energia_barreira` (antes no selo desenhado).
- Comparando cada plugado com a fonte reduzida a 256 (diferença média por pixel), **8 estavam desatualizados**:
  `energia_golpe`, `energia_explosao`, `energia_rajada`, `energia_torrente` (o casamento provisório do piloto, #580) e
  `magia_parar_tempo`, `magia_esfera_furta_cor`, `magia_bicho_companheiro`, `magia_voz_doce` (correções refeitas em
  24/12, segundo o LEIA-ME da pasta). Os outros 75 batem (diferença ≤ 3,3, só a recompressão).
- Resultado: **110 ícones** na Árvore; **99 nós** seguem no selo desenhado.

## Gates (31/12)

- `tests/test_arvore_icones.py`: 6/6 (id de nó, 256×256, ≤ 40 KB, `bordas.json` igual à medida, URL versionada).
- pytest de vizinhança (arte, `test_arvore*`, bug05, 114a, cota de estáticos, hub/técnicas, mesa/entrega, peso do
  front, `test_tecnicas*`, heróis/técnicas, catálogo 1d): **282 passaram**. TMPDIR fora do tmpfs.
- `node --test tests/js/*.test.mjs`: **627/627**.
- Checador de cobertura de ícones: não há um próprio; o mais próximo é `scripts/ux/checar-arvore.mjs` (marca = ícone
  ou selo em todo nó, ícones `image/webp`). Servidor falso na 8847, banco próprio: **102/102 OK**, "208 marcas, nenhuma
  repetida; 109 com ícone", "109/109 image/webp" em 360×640, 412×892 e 1366×768 (109 = 110 menos o caminho de herança,
  que fica sem gravura de propósito).
- Conferência visual: folha com o círculo medido (pedra/gemas) sobre os 35 ícones novos/trocados. As medidas
  acompanham a pedra. Em `energia_explosao` a explosão passa por cima da pedra e o medidor dá gemas = pedra (0,405):
  a ponta das gemas pode ficar um fio aparada. Fica para a revisão do Erick.

## Divergências do brief (para o corpo do PR)

- **8 trocas além dos 27 que faltavam.** O brief pedia para plugar os que faltavam. A reconciliação achou 8 plugados
  com versão final mais nova na pasta de prontos, e o #580 previa essa troca ("correção de arte = trocar o arquivo com
  o mesmo nome"). Elas estão num commit à parte (`Cartão 75: 8 ícones plugados trocados…`): a mesa pode deixá-lo
  de fora sem mexer nos 27.
- **Teste ajustado junto com a troca:** `test_a_borda_inclui_o_contorno_escuro_de_fora_da_pedra` exigia
  `energia_golpe` pedra ≥ 0,395, número da arte provisória antiga (0,402). Na arte final a pedra é mais estreita: o
  contorno escuro de fora termina em 0,38 (perfil de brilho e imagem conferidos) e a medida certa é 0,382. O medidor
  com o defeito do #671 dá **0,351** nessa arte. O limite passou para ≥ 0,375: a guarda continua reprovando o defeito
  e a guarda do Raio em Linha (≥ 0,41) não mudou.
