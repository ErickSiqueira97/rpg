# Cartão 152 · Sessão
Ao mudar de sala, descartar a conversa não enviada e limpar os avisos da mesa anterior. A Sol vai confirmar quando o campo some.

O chat ignora respostas da sala anterior. Ao trocar a chave da sessão, o HUD limpa o anúncio e cancela os temporizadores dos avisos e das variações de PV e XP.

Verificação local em Chromium com respostas simuladas, em 360×640, 412×892 e 1366×768. Reabrir A preservou o texto. Depois da perda de 2 PV, abrir B deixou o campo vazio e removeu o anúncio e a variação. Passaram 51 testes Python e 5 de JavaScript. Reteste jogado com o trio após o merge.

Após o relato da Sol, reproduzi uma rodada normal sem campo ao entregar a resposta de encerramento de A após abrir B. As respostas de ações agora respeitam a mesa aberta. O teste scripts/ux/checar-sessao-grupo.cjs falhou antes e passou depois nas três larguras. Mais 36 testes de grupo e saguão passaram. A causa do episódio da Sol ainda precisa de confirmação no reteste.

Rebase sobre a main 22e270df (2026-12-28): o único conflito foi em `static/grupo.js`, com o #654 (rascunho por mesa). O `if` da troca de mesa ficou como o #654 deixou: zera `dataset.sujo` e repõe `minhaAcao.texto` só quando a mesa muda. Esta branch só acrescenta, dentro dele, a limpeza do chat do saguão. Gates: ruff, catraca, 34 testes Python focados e 529 JS.
