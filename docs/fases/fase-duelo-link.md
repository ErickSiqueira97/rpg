# Fase Duelo por link: sala de duelo amistoso e ranqueado com link, compartilhar ao criar

Branch: `caju/duelo-link`, **empilhada** na ponta de `caju/saguao-link-assentos` (`04ad6b4`, PR #360), que por sua vez
sai de `9c70f4f` (#353). Quem continuar lê este arquivo e segue do "Checkpoint".

Direção do Erick (21/12, 17:49): "Criar sala de combate AMISTOSO e de combate RANQUEADO gera link compartilhável do
mesmo jeito: quem abre o link entra direto na sala do duelo"; e, ao criar a sala (mesa, amistoso ou ranqueado), a tela
já oferece copiar link, WhatsApp e Discord.

## Por que empilhada (divergência do plano, nomeada)

O plano pedia esta branch a partir da main. O link dos duelos **reaproveita** o mecanismo do PR #360
(`app/link_sala.py`: token, validade, `POST /api/salas/entrar`, `LinkErro`, e o `/?sala=` do `static/amigos.js`).
Nascer da main obrigaria a copiar esse mecanismo, ou seja, criar o "segundo sistema paralelo" que o plano proíbe.
Esta branch só pode ser mergeada **depois** do #360; até lá, o diff contra a main mostra os dois.

## Como era

- Amistoso: desafio **pelo nome** do adversário (`POST /api/duelos {adversario}`), convite de 48 h; o duelo nasce com
  os dois assentos.
- Ranqueado: **não há sala**. A fila pareia por divisão e nível e o duelo já nasce ativo (`_create_ranked`).

## Desenho

- **Sala de duelo aberta**: `POST /api/duelos/sala {"tipo": "amistoso"|"ranqueado", "personagemId"}` cria o duelo em
  `convite` só com o assento 0 (quem criou) e um token de link (`link_sala.novo_token()`), numa coluna nova `duels.link`
  (`ALTER TABLE` pelo mesmo caminho das outras colunas, que vale nos dois bancos). A validade é a do link da mesa:
  `expires_at = agora + LINK_SEGUNDOS` (24 h), até o duelo começar ou fechar.
- **Entrar pelo link**: `DuelService.entrar_link` é o segundo resolvedor da mesma rota `POST /api/salas/entrar`. Quem
  abre o link senta no assento 1 e cai na **sala do duelo** (o bloco "Sala de duelo" no topo de Duelos), escolhendo o
  herói para aceitar. Aceitou, o duelo começa e a tela do duelo abre.
  - Link de sala que já tem adversário, que começou, que fechou ou que venceu: aviso claro, sem entrar. Quem criou e
    abre o próprio link vai para a sala. Bloqueio entre os dois: aviso neutro.
  - Amistoso: vale o limite de 5 amistosos abertos para os dois.
  - Ranqueado: um por vez (fila, sala aberta ou duelo ativo contam), e os dois na mesma faixa de nível (5/11/17),
    como a fila exige. A liga conta igual (a regra de "o mesmo par vale 1 vez por dia" já existe).
  - Quem entrou pelo link e "Sai" da sala libera o assento (a sala continua aberta para outro); quem criou e cancela
    fecha a sala.
- **Compartilhar ao criar**: depois de "Criar sala com link" (amistoso) ou "Criar sala ranqueada com link", o bloco
  "Sala de duelo" aparece no topo de Duelos com Copiar link, WhatsApp (só o link) e Discord, e Cancelar sala. Fica lá
  enquanto a sala espera adversário.
- O desafio **pelo nome** do amistoso e a **fila** da ranqueada continuam (o plano não pede para tirar; o link é um
  caminho a mais).

## Checkpoint

- [x] 0. Doc da fase e PR aberto.
- [ ] 1. Backend: `duels.link`, `criar_sala`, `entrar_link`, sair da sala, resumo com `link`/`salaAberta`, rota.
- [ ] 2. Cliente: botões de criar sala, bloco "Sala de duelo" (anfitrião e convidado), `amigos.js` com `sala: "duelo"`.
- [ ] 3. Testes Python (`tests/test_duelo_link.py`) e vizinhança (duelos, pvp, liga).
- [ ] 4. Tela: `scripts/ux/checar-duelo-link.mjs` nas 3 telas; `checar-duelos`/`checar-duelo-ao-vivo` sem regressão.
- [ ] 5. Lint, catraca, JS, placar, push, corpo do PR, fila.
