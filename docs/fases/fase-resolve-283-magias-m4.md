# Reaplicação do Lote M4 das magias do SRD 5.2.1 (origem: PR #283)

Documento da fase e fonte da verdade da frente. Quem continuar lê este arquivo e segue do checkpoint.

- **Branch:** `caju/srd-m4-reaplicacao`, criada da main `d0783e46` (#276).
- **A branch precisa de update posterior pelo Caju:** a main anda durante este trabalho (trem de merges). Nada aqui
  tenta acompanhar a main; push, PR e update são do Caju.

## Contexto

O PR #283 (36 arquivos, +1697/−70) leva as 39 magias de círculo 3 para o jogo: 9 técnicas na trilha do nível 5,
19 pergaminhos (4 só de cena), 3 magias ligadas a técnicas existentes e 5 juntadas a técnicas parecidas, mais a
Azagaia do Relâmpago. O conteúdo é íntegro; parou só pela base antiga (`5f14c302`).

**Base real do drift:** `5f14c302` já contém a Fase 2 (#287). O que a main ganhou depois dela são 8 commits
(#298 a #306 e #276), e só três arquivos do lote mudaram nesse intervalo: `acao_fontes.py` (cena de fuga),
`sheet.py` (teto do ASI) e `grupo_comum.py` (mesa de 8, `fugaHeroi`/`caca` em `VITAIS`, auxílio `fuga_ajuda`).

**Fonte dos desvios:** o texto do Doc aprovado do lote não está no repositório nem nos arquivos desta tarefa. Os
vereditos usam a descrição dos 7 desvios no prompt e em `resolve-prs/analise.md`, o SRD 5.2.1, os lotes M1 a M3 já
mergeados e as regras do motor.

## Plano por arquivo

| Área | Arquivos | Como |
| --- | --- | --- |
| Técnicas e motor novo | `app/tecnicas_m4.py`, `app/engine/magias_m4.py`, `app/techniques.py` | aplica limpo |
| Condições, reação e concentração | `condicoes.py`, `reacoes.py`, `concentracao.py` | aplica limpo |
| Ganchos do motor | `acao_*.py`, `magias_srd.py`, `magias_m3.py`, `maestria.py`, `fontes.py`, `itens_golpe.py`, `sheet.py`, `narrator.py` | aplica limpo; conferir `acao_fontes.py` e `sheet.py` |
| Grupo | `app/grupo_comum.py` | conflito em `VITAIS`: à mão, mantendo `fugaHeroi` e `caca` |
| Itens | `items.py`, `itens_srd_armas.py`, `equipment.py` | aplica limpo |
| Manifesto e front | `manifesto_tecnicas.py`, `manifesto.json`, `static/app.js`, `static/tecnicas.js` | aplica limpo; peso e paleta |
| Testes | `test_srd52_magias_m4.py` e os 4 ajustados | aplica limpo |
| Docs | `srd52-comparacao.md`, `mapa-do-que-falta.md`, `TODO-arte-tecnicas.md` | aplica limpo |

## Os 7 desvios do Doc do Lote M4

| # | Desvio | Veredito | Justificativa |
| --- | --- | --- | --- |
| 1 | Guardas do Lume, Nuvem de Raios e Parede de Vento somam o modificador ao dano | **Mantido** | Regra da casa nos lotes mergeados: área com salvaguarda soma o mod (Facho Pálido e Brasa Rolante no M3, Bola de Brasa); só a área sem salvaguarda fica com `fixo: 0` (Chão de Espinhos). As três têm salvaguarda. As descrições já dizem "+ mod". |
| 2 | Pulso Acelerado só dá defesa, e o +2 de CA fica no teto do bônus temporário | **Mantido** | O turno do motor é uma ação por rodada; a ação extra do *Haste* dobraria o dano por 10 rodadas. O teto de +2 vale para Halo de Guarda, Casca de Cerne e Laço de Guarda: furá-lo só aqui quebraria a regra. |
| 3 | Servo de Osso não pede concentração | **Mantido** | É a regra do SRD: *Animate Dead* não tem concentração. O limite é outro: 1 vez por missão, só com inimigo derrubado, e acaba com a luta. |
| 4 | Palavra Engolida só corta a ação especial de quem usa técnicas; essas ações contam como mágicas | **Mantido** | *Counterspell* só corta magia, não sopro nem mordida. Contar como mágica a condição posta por quem usa técnicas é coerente com a anti-magia e faz o Desfazer o Nó e o Corte que Desfaz valerem. Tem um ponto parado, abaixo. |
| 5 | No grupo, Forro Isolante, Desfazer o Nó e Sopro de Volta chegam como auxílio; ali o Forro não pede concentração | **Mantido, com uma correção** | O auxílio é o único caminho do motor para mexer em outro herói (igual à Roda de Cura e ao Laço de Guarda). A concentração na mesa é um campo do mundo comum, não de cada herói, e não consegue sustentar um efeito no aliado. Correção: no #283, lançar o Forro no grupo derrubava a concentração que você já tinha, sem começar outra; agora não mexe nela. |
| 6 | Quando a concentração acaba, os estados da frente não saem dos aliados | **Mantido** | Precedente escrito do M2: na Bênção do Lume "os aliados guardam a bênção mesmo se a concentração cair". O efeito no aliado tem prazo próprio (10 rodadas). Corrigir pede concentração por herói, que muda também M1 a M3 (ponto parado). A tabela da comparação passa a dizer isso. |
| 7 | Fio de Esperança só maximiza curas de técnica e de auxílio | **Corrigido** | *Beacon of Hope* vale para qualquer cura. Passa a valer também para poção, item com uso, Segundo Fôlego e Retomar Fôlego. Fica fora o descanso curto, que dura mais que as 10 rodadas, e o dreno, que não rola dado de cura. |

## Pontos parados para decisão do Caju

1. **Palavra Engolida não tem alvo nos dados de hoje.** Nenhum inimigo de `data/` tem `usaTecnicas`. O #276, que entrou
   depois do lote, trouxe 5 conjuradores com magia como ação especial (Fanático, Druida, Sacerdote, Mago e Arquimago),
   mas sem a marca, e `app/cacada.py::CAMPOS_DE_LUTA` nem leva o campo para a luta. Marcar esses 5 também liga o
   Corte que Desfaz (+1d6) e as reações contra técnicas neles, ou seja, muda o bestiário que acabou de entrar.
2. **A concentração na campanha em grupo é uma só para a mesa** (vem de antes do lote): `concentracao` não está em
   `VITAIS`, então na vez do próximo herói a concentração de estado próprio some e o efeito fica sem custo. Pôr o campo
   em `VITAIS` permitiria corrigir os desvios 5 e 6, mas muda M1 a M3 e pede migração das mesas em jogo.

## Checkpoint

- [x] Leitura, baseline (ruff limpo, catraca exit 0, balanceamento exit 0) e vereditos
- [x] Técnicas e motor novo
- [x] Condições, reação e concentração
- [x] Ganchos do motor e grupo
- [x] Item
- [x] Manifesto e front
- [x] Testes do lote
- [x] Correções (desvios 5 e 7, `condicaoMagica` no grupo)
- [x] Docs do lote
- [x] Verificações finais (abaixo; conferência e fechamento pelo Caju após a sessão cair por SIGTERM)

## Fechamento (conferência do Caju, 20/12)

Commits da branch (da base `d0783e46`): `66e8186` documento da fase · `9d36a38` condições e reação ·
`f935ee1` técnicas e módulo do motor · `91c59b5` ganchos e concentração · `4e8e8f1` grupo ·
`21ca9f3` Azagaia do Relâmpago · `a301408` manifesto · `47f9451` testes · `625b161` docs ·
`04164c0` correções dos desvios. Diff total: 39 arquivos, +1898/−81 (4 novos, 35 modificados, 0 apagados).

Verificações refeitas na conferência:

- **Focados** (M4 + magias + M2/M3 ajustados + peso + paleta): 124 verdes.
- **Suíte completa:** 3491 verdes, 22 pulados, 1 falha — `test_carga.py::test_cem_jogadores_simultaneos`
  estourou o p95 (54,7s > 30s) com 100/100 requisições ok. Rodado isolado, o mesmo teste **passa na
  branch (30,6s) e na base `d0783e46` (34,2s)**: é contenção da VM durante a suíte (trem de merges +
  despacho da conta 2 em paralelo), não regressão do lote.
- **Cobertura:** 91% (portão ≥ 90%).
- **JS:** 258/258. **Ruff:** limpo. **Catraca:** exit 0, sem tocar `docs/catraca.json` (1 item melhorou).
- **Balanceamento:** exit 0, nenhuma classe/raça fora da faixa nem piora.
- **Peso da primeira tela e paleta:** dentro dos tetos (nos focados acima).

Pendências que NÃO são deste PR: os 2 pontos parados acima (alvos da Palavra Engolida; concentração por
herói no grupo) e o update desta branch quando o trem de merges #307–#314 pousar.
