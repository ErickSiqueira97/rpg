# Fase · Cartão 350 — um botão "Copiar link" por tela

Achado do Erick (30/12): dois botões "Copiar link" na mesma tela da sala. Nota do QA (Bambu): o saguão puro tem
um só; o defeito aparece com a camada de retorno (`static/retorno.js`) sobre uma sala em andamento.

## Checkpoint vivo

- [x] 1. Leitura do código (base ssh/main 663957c9).
  - Botão A: `#saguao-copiar-link` (static/index.html, dentro de `#grupo-mesa`), lógica em static/grupo.js: copia o
    **link da sala**.
  - Botão B: criado por static/retorno.js:51 dentro de `#retorno-diario` (no `#lobby`, aba Heróis): copia o
    **link de convite de amigo** (`/api/convite`), não o da sala.
  - No HTML eles estão em telas irmãs (`#lobby` × `#grupo-mesa`); `grupo.js` esconde o lobby ao abrir a mesa.
- [x] 2. Reprodução no navegador real (servidor falso próprio, porta 8935, banco em `~/tmp-sasa350/`; sonda
  `playtest-518-tools/s350/sonda.mjs`, conta os "Copiar link" com `checkVisibility()` e amostra a cada 80 ms nas
  transições). Cenários em 412×892 e 1366×768: anfitrião no lobby; no saguão; sai pelo Início e volta; convidada pelo
  `/?sala=`; mesa rolando; lobby com o banner "Sua mesa em grupo está rolando"; volta pelo banner; convidada no lobby
  com a mesa rolando; mesa pausada (lobby e reabrir); convite pendente por nome (lobby e sala).
  **Resultado: nunca há dois "Copiar link" visíveis ao mesmo tempo na main 663957c9.** O do retorno só aparece no
  lobby (aba Heróis); o do saguão só na sala. A premissa do diagnóstico (camada de retorno sobre a sala) não se
  confirma no código atual: `grupo.js` `abrir()` esconde `#lobby` e `mostrarLobby()` esconde `#grupo-mesa`.
- [x] 3. Correção (rota escolhida): o botão do retorno passa a dizer **"Copiar convite"**. Motivo:
  - "aposentar o do retorno" apagaria o convite de amigo (link e recompensa próprios, `/api/convite`); o do saguão
    copia o link da sala e não cobre esse caso;
  - "esconder o do saguão enquanto o retorno estiver visível" é código morto: as duas camadas nunca coexistem;
  - o que existia de fato eram dois botões com o MESMO rótulo copiando links diferentes. Com o rótulo novo, o jogo tem
    um "Copiar link" só (o da sala) e nenhuma tela pode mostrar dois.
- [x] 4. Teste de regressão `tests/js/copiar-link-unico.test.mjs` (roda o retorno.js real com DOM de mentira): o
  convite diz "Copiar convite" e copia o link do convite; ">Copiar link<" existe uma vez no index.html (o do saguão);
  `#retorno-diario` mora no `#lobby` e `#saguao-copiar-link` no `#grupo-mesa`, e cada tela esconde a outra.
  Vermelho na base (3 de 4), verde com a correção.
- [x] 5. Gates: `node --test tests/js/*.test.mjs` 591/591; pytest (`-n 3 --dist loadfile`, fora do tmpfs) da vizinhança
  58/58 (herois_tecnicas_redesenho, link_convidado, raio_unico, saguao, sala_espera, ux5_visual, peso_do_front) + 35/35
  dos que varrem todo o static (arte, arte_ia, csp_estilo, emblemas_ligas, fontes_locais, seguranca_conta);
  `ruff check .` limpo; `python scripts/catraca.py` rc=0.
- [x] 6. Prova nos 3 tamanhos (`playtest-518-tools/s350/prova.mjs`, 33/33 OK, prints em
  `~/workspace/orquestracao-claude/sasa-350-provas/`): lobby sem "Copiar link" e com 1 "Copiar convite" que copia
  `/?convite=…`; saguão do anfitrião e da convidada com 1 botão, que copia `/?sala=<token>`; lobby com a mesa rolando
  com 1 botão (o convite); na volta pela faixa "Voltar para a mesa", pico de 1 botão (amostra a cada 80 ms);
  "Copiar convite" cabe numa linha no 360; sem erro de JS.
- [x] 7. Push + relatório (`sasa-350-resultado.md`).
