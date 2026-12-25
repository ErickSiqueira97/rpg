# Cartão 152 · Sessão
Ao mudar de sala, descartar a conversa não enviada e limpar os avisos da mesa anterior. A Sol vai confirmar quando o campo some.

O chat ignora respostas da sala anterior. Ao trocar a chave da sessão, o HUD limpa o anúncio e cancela os temporizadores dos avisos e das variações de PV e XP.

Verificação local em Chromium com respostas simuladas, em 360×640, 412×892 e 1366×768. Reabrir A preservou o texto. Depois da perda de 2 PV, abrir B deixou o campo vazio e removeu o anúncio e a variação. Passaram 51 testes Python e 5 de JavaScript. Reteste jogado com o trio após o merge.

Após o relato da Sol, reproduzi uma rodada normal sem campo ao entregar a resposta de encerramento de A após abrir B. As respostas de ações agora respeitam a mesa aberta. O teste scripts/ux/checar-sessao-grupo.cjs falhou antes e passou depois nas três larguras. Mais 36 testes de grupo e saguão passaram. A causa do episódio da Sol ainda precisa de confirmação no reteste.
