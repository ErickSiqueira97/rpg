# Tela do herói sem a faixa da Guilda

Origem: ordem do Erick de 21/12/2026, 19:59. Depois do PR #357 ele chamou a faixa da Guilda de "aquela notificação
encima" e marcou a faixa INTEIRA no print. Decisão da mesa: a faixa sai da tela do herói de vez e o que ela fazia ganha
casa em Aventuras. O losango ◆ dourado do herói escolhido em "Seus heróis" também sai (a borda dourada já marca).
Só tela: nenhuma regra, rota, cota ou narração muda.

Branch `caju/heroi-sem-faixa-guilda`, base `main` em `1c6fa4c` (pós-#358).

## Passos

- [x] 1. Doc da fase (PR aberto no passo 8: o conector pedia aprovação na 1ª sessão)
- [x] 2. Inventário da faixa: cada peça e onde ela já tem casa em Aventuras (equivalências)
- [x] 3. Faixa fora da tela do herói (HTML, JS, CSS órfão)
- [x] 4. Cartão "próximo passo" no topo de Aventuras, só pra quem precisa
- [x] 5. Losango ◆ fora do cartão do herói escolhido
- [x] 6. Guardas (pytest e checadores de tela) atualizados para a nova realidade
- [x] 7. Verificação local: pytest focado + vizinhança, ruff, catraca, telas nas 3 resoluções
- [x] 8. Push, PR pronto, op de merge na fila
- [x] 9. Item novo do Erick (21/12 20:38): frisão sob "Seus heróis" fora, no mesmo PR

## Inventário da faixa (passo 2)

A faixa tinha seis peças, não três. Cada uma tem exatamente uma casa depois desta fase:

| Peça da faixa no herói | Quem via | Casa nova |
| --- | --- | --- |
| Status "Sem rank · a Prova abre os contratos" | herói sem rank | cartão "próximo passo" no topo de Aventuras |
| "Fazer a Prova" (`#guilda-ir` sem rank) | herói sem rank | cartão em Aventuras, mesmo `irAGuilda()` → `abrirGuilda()` (abre o detalhe da Prova; sem lógica de missão nova). A Prova também é cartão no rank E, mas "Para jogar" abre sem rank escolhido, então o cartão é o caminho direto e não repete nada que já esteja à vista |
| "Recruta da Guilda II · x/y" (`#hub-liga`) | toda conta com liga | cartão em Aventuras só enquanto a trilha de recruta está ativa (`recrutaProtegido`); nas outras ligas a casa é a aba Rankings (que já mostra a liga) — equivalência |
| "Livro dos Achados" (`#hub-achados`) | todos | **equivalência**: Aventuras já tem `#aventuras-livro` no topo da lista de cada rank. Não entra no cartão |
| "Ir à Guilda" (`#guilda-ir` com rank) | herói com rank | **equivalência**: ele só abria Aventuras no primeiro contrato novo; quem está em Aventuras já está no quadro de contratos. Sai sem substituto |
| "Rank X" (status com rank) | herói com rank | **equivalência**: a Ficha do herói (botão "Ficha", `perfis.js`) já mostra a Guilda com o rank |
| Achado épico "garantido em até N conclusões" (`#hub-achado`) | rank B+ | **equivalência**: o Livro dos Achados já mostra a mesma garantia (`livro.garantia`, `achado_epico.publico`) |
| "Pedir reavaliação" (`#hub-reavaliar`) | só quando a Balança permite subir | cartão em Aventuras (não tinha outra casa) — **divergência do escopo**: a ordem citava três funções; esta é a quarta, e sem ela o jogador perderia o botão de subir de rank |

Efeito colateral cuidado: `rankings-entrada.js` usava a faixa à vista como gatilho do pós-partida (cartão do +1/−1
Fragmento). O gatilho passa a ser a tela do herói (`#hub`) à vista, para não perder o momento.

## Item novo do Erick (21/12 20:38) — o frisão sob "Seus heróis"

Ele desenhou "____*_____" no chat: a divisória com o losango no meio logo abaixo do título "Seus heróis".
É o frisão (`--frisao`) do `h2::after` de `static/gravura.css`. Fatos conferidos por sonda no navegador:

- O frisão só aparecia no **desktop** (≥40rem): no celular o bloco `@media (max-width: 40rem)` já punha
  `display:none` nesse ::after. A queixa era do print de desktop.
- Correção: regra escopada à tela do herói (`#lobby #tela-herois ... > h2::after`) tira o fundo e a
  máscara do frisão; o ::after continua como **espaçador invisível do mesmo tamanho** (0.35 + 0.7rem),
  então o respiro não muda em nenhum layout — conferido por medida: título→cartão 41px (360×640),
  41px (412×892) e 45px (1366×768), **antes e depois, idênticos**. (A alternativa "compensar com
  margem" foi testada e descartada: a margem do h2 não se traduzia em espaço nesse layout.)
- Varredura da mesma tela por outros divisores com ornamento centralizado: só existia esse. Os
  `summary::before` com a mesma máscara são marcadores de expandir/recolher (7–9px ao lado do rótulo),
  não divisórias — classificados fora do escopo e mantidos. Os frisões do log da missão e do duelo
  são de outras telas — fora do escopo ("a mesma tela").
- `gravura.css?v=` sobe 111 → 113 nos três HTML (index, admin, changelog).
- Capturas antes/depois nas 3 resoluções: `~/workspace/orquestracao-claude/telas-faixa/{antes,depois}/`.

## Checkpoint final (21/12, fechamento pela mesa)

Histórico da frente: a sessão da conta 2 bateu o limite de 5h no meio (a conta reseta 1h UTC); a
continuação na conta 3 morreu num restart do serviço; o fecho (verificação repetida, publicação e o
item do frisão) foi concluído pela mesa a partir deste checkpoint, sem perda de código.

Verificação no head final:

- pytest focado da frente (ux5 ×3, design_d1, guilda_quadro, livro_dos_achados, prova_um_aviso,
  sobras_reteste, cota_narrador): **85 passed**. A suíte completa rodou várias vezes nas sessões; a
  única falha vista foi `test_cota_narrador` (teste de prazo do narrador) sob carga da máquina — no
  focado ele passa, e a frente do saguão viu a mesma flutuação na main limpa: **flutuação por carga,
  não regressão desta branch**.
- ruff: **all checks passed**. Catraca: **exit 0** (54 funções acima de 12, mypy 0 — a base conhecida).
- Telas (servidor falso, 3 resoluções): `checar-herois-tecnicas` **Tudo certo** antes e depois do
  frisão; `checar-aventuras` **Tudo certo**.
- Conferência visual/DOM: herói sem a faixa e sem buraco; cartão de próximo passo em Aventuras só
  pra quem precisa; cartão do herói escolhido sem o losango, seleção pela borda; frisão fora com o
  respiro idêntico (medido acima).
- Merge contra a main atual (`02966a1`, pós-#360/#363): `git merge-tree` sem conflitos.

Divergências nomeadas: (1) a faixa tinha **seis** peças, não três — todas com casa única (tabela do
passo 2), incluindo a 4ª função "Pedir reavaliação" realojada no cartão; (2) o frisão entrou neste
mesmo PR por ordem posterior do Erick (20:38), pois o PR ainda não tinha aberto; (3) o fecho trocou
de mãos duas vezes (limite da conta 2, restart) — registrado aqui, sem efeito no código.
