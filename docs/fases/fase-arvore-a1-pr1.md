# Árvore de Habilidades — Lote A1, PR1: dados + migração

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/arvore-a1-pr1-dados-migracao`, base `main`
`2a14344`. Conta 3. Brief: `~/workspace/proactivity/arvore-habilidades-17-12/brief-lote-a1.md` (+ `fase-a-mapa-181.json`,
`economia-e-balanceamento.md`).

Escopo do PR (só isto): tabela de nós gerada do catálogo real, flag, migração pura com relatório e testes. **Nada é
chamado pelo jogo neste PR**: com a flag desligada (o padrão), o comportamento é o de hoje, byte a byte.

Arquivos: `app/arvore.py` (novo), `app/arvore_nos.json` (novo, gerado), `scripts/gerar_arvore.py` (novo),
`tests/test_arvore.py` (novo), este documento. Leitura (sem mudança): `app/techniques.py`, `app/tecnicas_m3.py`,
`app/catalog.py` (`VIAS`), `app/guilda.py` (`RANKS`, `estado`), `app/engine/sheet.py` (`circle_max`).

## Plano

1. [x] Doc da fase (este arquivo) — commit `00dfed5`.
2. [x] Gerador da tabela (`app/arvore.py::gerar_tabela` + `scripts/gerar_arvore.py`) e `app/arvore_nos.json` (209 nós, 73 aberturas de galho, caminho mais longo: 4 passos; 61 KB, fora da primeira tela).
3. [x] Flag `FEATURE_ARVORE` (`app/arvore.py::arvore_ligada`).
4. [~] Migração pura (código escrito, testes a seguir): pontos retroativos, herança + caminho, teto, suspensão, conversão em Runas, herói novo, relatório.
5. [ ] Testes do recorte do PR1 (brief §7) + regressão (técnicas/deck/hub) + `ruff check app` + `scripts/catraca.py`.
6. [ ] Checkpoint final (placar, o que falta, divergências).

## Contagem do catálogo (reconferida na base `2a14344`)

- **209 técnicas** (o mapa de 17/12 tinha 181). **28 novas**, **nenhuma removida/renomeada**: o remapeamento não tem
  "técnica sem nó" hoje. Novas: `aura_pulso_acelerado`, `culinaria_fumaca_panela`, `engenho_descarga_linha`,
  `fe_guardas_lume`, `folego_passo_piscante`, `grimorio_areia_relogio`, `rancor_praga_rogada`, `sangue_servo_osso`,
  `trans_mato_cerrado` e 19 `magia_*` (lotes SRD M4: `circulo_cinza`, `colherada_roda`, `corpo_nevoa`, `desfazer_no`,
  `espiral_prende`, `fio_esperanca`, `forro_isolante`, `marca_armada`, `matilha_chamada`, `nevasca_curta`,
  `nuvem_raios`, `olho_distante`, `palavra_engolida`, `parede_vento`, `pavor_sangue`, `pedra_esconde`, `pes_agua`,
  `sol_bolso`, `sopro_volta`).
- No mapa de 17/12 o galho é **exatamente** o `modo` da técnica (conferido nas 181: 7 pares galho×modo, sem exceção). O
  gerador deriva o galho do `modo`, com os nomes da Fase A (Golpe, Devastação, Domínio, Guarda, Restauração, Ofício,
  Reflexo).

## Decisões fechadas do Erick (registradas, não reabrir)

- **Loadout: nenhum.** O deck como regra de preparação morre no lote; vale tudo que está aceso, o limitador é o PE.
  Neste PR o deck e o motor **não são tocados** — a troca do motor é o PR seguinte.
- **Dip entre Vias:** só depois do 1º Mestre da própria Via, e nunca mais fundo fora do que dentro. Registrado como
  constante em `app/arvore.py` (`REGRA_DIP`); a aplicação na ação de aprender é do PR seguinte.
- **Teto de herança = max(PR + 11, 14)** nós de herança (prevalece sobre o "+8" do brief); o excedente vira
  pergaminho. Nada some.
- **Herói novo:** Árvore apagada + os pontos do nível 1 para escolher (sem kit automático aceso).

## Leituras neutras (pendências não-bloqueantes da §10 e lacunas do brief)

Preenchido à medida que o código entra.
