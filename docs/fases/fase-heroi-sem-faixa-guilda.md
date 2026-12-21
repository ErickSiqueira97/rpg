# Tela do herói sem a faixa da Guilda

Origem: ordem do Erick de 21/12/2026, 19:59. Depois do PR #357 ele chamou a faixa da Guilda de "aquela notificação
encima" e marcou a faixa INTEIRA no print. Decisão da mesa: a faixa sai da tela do herói de vez e o que ela fazia ganha
casa em Aventuras. O losango ◆ dourado do herói escolhido em "Seus heróis" também sai (a borda dourada já marca).
Só tela: nenhuma regra, rota, cota ou narração muda.

Branch `caju/heroi-sem-faixa-guilda`, base `main` em `1c6fa4c` (pós-#358).

## Passos

- [ ] 1. Doc da fase + PR aberto
- [x] 2. Inventário da faixa: cada peça e onde ela já tem casa em Aventuras (equivalências)
- [ ] 3. Faixa fora da tela do herói (HTML, JS, CSS órfão)
- [ ] 4. Cartão "próximo passo" no topo de Aventuras, só pra quem precisa
- [ ] 5. Losango ◆ fora do cartão do herói escolhido
- [ ] 6. Guardas (pytest e checadores de tela) atualizados para a nova realidade
- [ ] 7. Verificação local: pytest focado + vizinhança, ruff, catraca, telas nas 3 resoluções
- [ ] 8. Push, PR pronto, op de merge na fila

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

## Checkpoint

Passos 1 e 2 feitos (PR ainda não aberto: o conector do GitHub pediu permissão e o `gh` não tem login — a branch já
está no remoto). Passo 3 em andamento.
