# Fase: cartão 270 — rolagem sempre em tela cheia com o botão de lançar

Dona: Sasa. Branch `caju/cartao270-rolagem-tela-cheia`, base `main` (`af7f9c70`, #611).
Brief: `~/workspace/orquestracao-claude/brief-rolagem-tela-cheia.md`.

## Defeito (Erick jogando, 26/12 ~11:55)

A mesa de rolagem aparece DENTRO da caixa de texto/narração. O certo: a rolagem já em tela cheia, com o botão de
lançar.

## Passo 1 — mapa dos caminhos de rolagem (feito)

Toda rolagem da tela da missão (solo), da mesa em grupo e do duelo passa por UMA cena:
`static/mesa/mesa-jogo.js` → `jogarPedido`. O palco de tela cheia da Onda 2 (#601) é `static/rolagem-tela-cheia.js` →
`criarTelaCheia`, criado dentro dela. O que decide caixa × tela cheia é o ritmo e o clique, não o fluxo.

| caminho | entra por | ritmo Normal (o "Longa", com clique) | ritmo Rápido (sem clique) |
|---|---|---|---|
| Ação livre com teste (perícia/atributo) | `app.js` evento `dados` → `mostrarMesaDoTurno` → `jogarPedido` | **CAIXA**: a mesa e o "Lançar o d20" no cartão dentro do `#log`; palco só abre depois do clique | tela cheia desde o 1º lance |
| Prova da Guilda (provas e combate com o Boneco) | é missão (`app/engine/prova.py`), mesmo evento `dados` do `app.js` | **CAIXA** (igual) | tela cheia |
| Combate: ataque, dano, ataque do inimigo, iniciativa | mesmo `data.mesa` do turno; passos automáticos dentro de `jogarPedido` | **CAIXA** na espera de cada clique (o palco FECHA antes de cada clique: `if (telaCheia) telaCheia.fechar(); // o Lançar vive no cartão`) e reabre no lance | tela cheia |
| Técnicas e itens que rolam | mesmo `data.mesa` (resumo `tecnica`) | **CAIXA** | tela cheia |
| Mesa em grupo: a sua rolagem | `grupo.js` `encenar` → `jogarPedido` (com clique) | **CAIXA** | tela cheia |
| Mesa em grupo: rolagem dos outros | `grupo.js` → `jogarPedido(semClique)` | tela cheia (não há espera) | tela cheia |
| Duelo: a sua / a do outro | `duelo-tela.js` `encenarRolagem` → `jogarPedido(semClique: !comClique)` | a sua: **CAIXA**; a do outro: tela cheia | tela cheia |
| Prévia da Loja (coleção de mesas) | `mesa/colecao.js` `jogarPedido(telaCheia: false)` | inline de propósito (é vitrine, não rolagem do jogo) | idem |
| Dado de vida da subida de nível | `vida-nivel.js` → `abrirLanceAvulso` | diálogo próprio de subida de nível, fora da caixa da narração; Onda 2 deixou fora "como planejado" | idem |
| Movimento reduzido (sistema) | `criarTelaCheia` devolve `null` | inline (lei 4 do Plano de Animação) | inline |

Causa: na Onda 2 o palco abre só no lance e **fecha antes de qualquer espera de clique** (decisão de implementação
registrada em `docs/fases/fase-animejs-onda2.md`: "o botão de lançar vive no cartão, nunca no palco"). O brief da Onda 2
pedia "sem botões **durante a rolagem**", não proibia o botão antes dela. Resultado: no Normal (o ritmo padrão de quem
não mexeu), toda rolagem com clique mostra a mesa e o "Lançar o d20" dentro da caixa da narração. Foi o que o Erick viu.

Reprodução jogada (app real em modo falso, turno de verdade "Me escondo nas sombras do cais...", teste de
Furtividade): `~/workspace/orquestracao-claude/cartao270-provas/antes/` — 412×892 Normal: Lançar e mesa na caixa em 143
de 168 amostras; palco só depois do clique.

## Passo 2 — correção (em andamento)

- O palco abre já na espera do clique, com a faixa, a mesa do jogo e o "Lançar o d20" (os controles do próprio cartão,
  movidos, sem segundo componente). No clique o botão some e o dado rola no mesmo palco, sem botões. Entre um clique e
  outro o palco não fecha mais. No fim, tudo volta ao cartão (como hoje).
- Na espera, o toque no palco NÃO pula (só o botão lança); Enter/Espaço lançam, Esc não cancela (como no cartão).
- Fora do escopo: regras de rolagem, motor, narração.

## Pendências para a mesa decidir (caminhos inline intencionais)

1. Movimento reduzido: a lei 4 da Onda 2 deixa tudo inline. Se o aparelho do Erick tiver "Remover animações", ele vê a
   mesa na caixa em TODO caminho. Proposta: palco aberto parado (sem animação) também no reduzido. Não mudei.
2. Dado de vida da subida de nível (`abrirLanceAvulso`): diálogo próprio, não é a caixa da narração. Não mudei.
3. Prévia da Loja (`telaCheia: false`): vitrine, não rolagem. Não mudei.

## Checkpoint

- [x] Worktree e branch criados a partir de `ssh/main` `af7f9c70`.
- [x] Mapa dos caminhos (acima) com evidência no código.
- [x] Reprodução jogada do defeito (Normal, 412×892).
- [ ] Prova "antes" nas 3 telas × Normal/Rápido.
- [ ] Correção no palco + gancho em `jogarPedido`.
- [ ] Testes JS (novo comportamento) + suíte JS.
- [ ] Prova "depois" jogada nas 3 telas.
- [ ] Gates: ruff, catraca, pytest focado e vizinhança, peso.
- [ ] Commit, op push+pr na fila, resultado em `cartao270-resultado.md`.
