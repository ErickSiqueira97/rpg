# Fase F3 — tokens de CSS: `gravura.css`, bloco 1

Frente F3 do plano anti-cara-de-IA (`refatoracao-sem-cara-de-ia-23-12/plano.md`, seção F3, ordem 11; cartão 108).
Ordem do Erick de 24/12 09:06: todos na varredura até fechar. O plano divide o `gravura.css` em 3 PRs por seção; este é o
**bloco 1**.

Branch: `caju/f3-gravura-css` (worktree `rpg-f3-sasa-gravura`, base `main` e6eb36cc, pós-#504). Sem push e sem PR: a
mesa publica. Só `static/gravura.css`, este doc e o `RESUMO.md` mudam. Provas em
`~/workspace/orquestracao-claude/f3-gravura-provas/bloco1/` (o `bloco2/` ao lado é da conta3).

## Mapa de blocos (fronteiras pela seção, não pelo número)

| Bloco | Seções | Linhas na base e6eb36cc | Stylelint hoje |
|---|---|---|--:|
| **1 (este)** | Folha, Frontispício, Fólios, Campos, Botões, Detalhes, Atributos, Colofão, Telas maiores, Aventura (#jogo), Ficha do personagem, Elementos comuns, Login (#auth), Lobby (#lobby), Changelog, Retrato, Painel da aventura, Duelos (cartões), Perfis, PADRÕES DE COMPONENTE, CRIAÇÃO EM ETAPAS (Missão 2) | 1–1337 | 291 |
| 2–3 (outras frentes) | de "AVENTURA (Missão 2)" (l. 1338) até o fim: Duelo M2, Raridades, Mochila/Baú, Loja, Saga, Inventário, Loja em Runas, Lobby como telas de jogo, acabamento, auditorias, Hub de Técnicas, Novato, Amigos, Responsividade, UX5-03 | 1338–3864 | 720 |

## Regras da migração (as mesmas das frentes F3 aprovadas)

1. Espaço (padding/margin/gap) vai para o passo mais próximo da escala F3.0: 0,25 `--espaco-minimo`, 0,375
   `--espaco-compacto`, 0,5 `--espaco-grupo`, 0,75 `--espaco`, 1 `--espaco-amplo`, 1,5rem `--espaco-largo`.
   Negativo = `calc(-1 * var(--token))`. Ficam literais e listados: abaixo de 0,15rem, acima de 1,5rem, equidistantes
   (1,25rem), `em`, px ≠ 16, `var()` dentro de `calc()`.
2. Fonte: `font-size` para `--fs-*`; `font-family` literal para `--titulo`/`--texto`. (No bloco 1 só há `0.8em`: fica.)
3. Raio: `50%` é círculo (falso positivo F3.1) e não muda.
4. Cor: só S6 e S22 migram — **as duas moram fora do bloco 1** (l. ~2966 e ~2451). O único aviso de cor do bloco é um
   `color-mix()` só de `var()` (falso positivo).
5. Papel pautado (F4f) fica; F4a/F4d/F4e/F4g já na main não se refazem; seletores intocados (ARV1 incluído).

## Checkpoint

- [x] Passo 1 — stylelint antes: arquivo **1.011** (896 espaço, 42 raio, 58 cor, 15 fonte); bloco 1 **291** (286
  espaço, 2 raio, 1 cor, 2 fonte). `bloco1/stylelint-antes.{json,txt}`.
- [x] Passo 2 — migração do espaço: 255 declarações / 335 valores, 21 commits (um por seção, até `a7d2d611`); capa do
  cartão de duelo com largura casada ao padding novo (commit da seção Duelos).
- [x] Passo 3 — stylelint depois: arquivo 1.011 → **782**; bloco 1 291 → **62** (57 espaço literal listado, 2 raio 50%,
  2 fonte em, 1 color-mix só de var). Blocos 2–3 intactos (720). (Era 781/61 antes de devolver o `0.9rem` do `details`.)
- [x] Passo 4 — prints A/B: recaptura final com o CSS do HEAD (`bloco1/logs/capturar-3.log`): 50/50/50 (antes, depois,
  lado a lado), deriva máx. 3,2 px, 0 vazamento horizontal, só padding/margin/gap mudam. Estáveis 48/50: o
  `07-duelos-cartoes` (412 e 1366) muda só pela rolagem; a sonda `ferramentas/sonda-07.mjs` mostra A' = A em coordenada
  de documento (`logs/sonda-07.log`).
- [x] Passo 5 — testes focados **758 passed**; peso 243.649 → 243.648 B; checadores: criação 104/0, duelos 114/0,
  hierarquia 19/0, caixas-vazias 332/0 (estourou tempo); `secundarias` pegou regressão da loja (60,4 → 62 px) →
  `0.9rem` do `details` devolvido (commit próprio). **Rodada final ramo × base** (servidores falsos novos, 18881/18882,
  `CADASTRO_MAX_POR_IP` alto; a 1ª tentativa bateu no limite de 5 cadastros por IP e ficou em
  `bloco1/checadores-*-final-invalida-429/`): criação 104/0 = 104/0, duelos 114/0 = 114/0, hierarquia 19/0 = 19/0,
  secundarias 90/1 = 90/1, paineis 80/3 = 80/3 (mesmas 3 falhas), jogo/saguao/ux5-layout falham igual (já existiam).
  `caixas-vazias` (estourou 1500 s nos dois lados, completado com `ferramentas/caixas-vazias-resto.sh`): conta teste
  244/0 × 243/1 (falha intermitente da base, 3× repetida: 20/0 nos dois lados), conta Pro 244/0 = 244/0. **Nenhum
  checador diverge por causa da migração.**
- [x] Passo 6 — `RESUMO.md` final, sem marcadores. Merge da main (`5cc62fe0`) e pin v123 (`c2c8b3ef`) entraram na
  branch por outra sessão às 16:11, depois de todas as provas (16:10:41); o bloco 1 (l. 1–1337) ficou idêntico ao
  medido. Nomeado na Divergência 5 do RESUMO.

**Estado: fechado (provas completas). Sem push e sem PR: a mesa publica.**
