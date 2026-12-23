# Fase — matar a "cara de IA" nos textos do jogo (auditoria de UX, frente de texto/servidor)

Branch `caju/textos-cara-de-ia` (worktree `rpg-textos-ia`), saída de `40a13f00` (main).
Base: `~/workspace/proactivity/auditoria-ux-completa-23-12/auditoria.md`, achados A02, A03, A04, A05, A10, A11, A12, A13.
Fora: A01 (frase dos Diamantes, decisão do Erick), layout/CSS, demais achados. **Sem push e sem PR**: a mesa publica.

## Checkpoint

- [x] A02 — "motor" some das telas do jogador
- [x] A03 — servidor tira o parêntese de escolha da narração; nome próprio com maiúscula
- [x] A04 — sem emoji em texto narrado/capitular; glifo de escolha consequente; botão de som
- [ ] A05 — origem de "A névoa se move e a cena espera a sua próxima ação." (veredito)
- [ ] A10 — login cru nunca no lugar do nome do herói
- [ ] A11/A12 — plural e formato dos textos de sistema; objetivo do Diário
- [ ] A13 — ideias da cena nascem do contexto; genérica some
- [ ] Provas: testes focados + vizinhos, ruff, catraca, roteiro no servidor falso antes/depois
- [ ] RESUMO.md

## Notas por passo

(atualizado a cada passo concluído)

- **A03/A04 (commit 1).** Causa única: `app/escolhas.py` escrevia `⚖️ Escolha: <pergunta> (<rótulos em minúsculas>)`;
  o ⚖️ não estava na lista de glifos do front, a linha caía na prosa e o emoji virava a capitular. Agora a linha é
  só `⚖️ Escolha: <pergunta>` (a pergunta já diz as duas saídas), o front reconhece **qualquer** linha que abre com
  emoji como linha do motor (eram ~70 emoji de motor sem glifo: 📦 🤝 ⛓ 🔔…) e troca o emoji pelo glifo
  tipográfico (⚖︎; os sem glifo próprio viram ◆). O `.glifo` da linha do motor já era `var(--ouro-texto)` = #CFA94A:
  nenhum CSS novo. Prosa do narrador: `app/prosa_limpa.py` (sem emoji + sem menu entre parênteses) no solo
  (`texto_da_cena`), na mesa (`grupo_narracao`) e no duelo (só emoji). Front: `semEmoji` tira emoji solto da prosa,
  avisos e crônica da mesa. Som da mesa de dados: o mesmo SVG do alto-falante da voz (atributos no SVG, sem CSS).
  Irmãos achados na varredura: "🔥 Em Fúria" (mesa e duelo), chips 🧠 🧱 🌑 🪨 do turno, 🔒 (pontos, rankings), ⚠ (treino).
- **A02 (commit 2).** 22 textos de tela trocados (missão solo, mesa, duelo, criação, HUD, dicas, Novidades) +
  2 do servidor que chegam ao jogador (descrição de "Folhear o Amanhã" e a linha ✨ de habilidade sem teste).
  "o motor decide se há teste" → "o Mestre decide se há teste"; revisão do herói → "Os números já seguem as regras
  da Guilda"; aria-label "Resultado do motor" → "Resultado da jogada". Ficaram de fora, de propósito: comentários,
  prompts do narrador (o jogador não vê), admin, `/api/voz/motores` (rota) e a trava interna da Torre em grupo
  (`torre_motor.py`, "PR 07": não chega ao jogador, o teste a prende). A01 (Diamantes) intocado e protegido por teste.
