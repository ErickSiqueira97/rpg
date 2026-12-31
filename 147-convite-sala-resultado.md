# Cartão 147, parte 1: o convite da própria sala no bloco da sala (conta 3)

Branch `caju/147-convite-sala`, base `2e2c05d6`, **sem push**. Documento da fase: `docs/fases/fase-147-convite-sala.md`.

Commits (do mais antigo ao mais novo):

| Commit | O quê |
|---|---|
| `4b249dc1` | documento da fase |
| `8c53318a` | servidor: quem abre a sala nasce convidado dela e entra pelo `aceitar()` |
| `8e705c38` | tela: o próprio convite no bloco da sala |
| `99c4d19b` | "Agora não" do anfitrião segue barrado (409); o atalho da mesa atual vê a sala própria |
| `db33873f` | testes que abriam a sala e já começavam passam pelo próprio convite |
| `1ace014a` | testes novos (`tests/test_convite_propria_sala.py`) |
| `c12e3e51` | scripts de tela que abriam a sala e já começavam passam pelo próprio convite |

## (a) Desenho adotado

- **Como o convite nasce:** `criar()` grava o criador no assento 0 com estado `"convidado"`, o herói escolhido na
  criação em `character_id` e `visto_at = agora` (ele já está no saguão, então para os outros a linha dele não aparece
  como "Convite pendente"). Os convidados chamados na criação nascem exatamente como antes.
- **Onde aparece:** é a linha dele no saguão (`static/grupo.js`, `saguao(d)`). Quem tem `eu.estado === "convidado"`
  vê o mesmo bloco do convidado, seja anfitrião ou não: "Escolha o herói que vai levar para entrar na mesa.",
  "Qual herói você leva?", o seletor, "Entrar com este herói" e "Recusar". Não há aviso flutuante: `convites_novos()`
  e o contador `convites_pendentes()` excluem a sala da qual a pessoa é anfitriã. Em Aventuras, a sala própria segue
  como a mesa dele ("Na sala de espera", "Ir para a sala", "Abandonar"), e não como "Convite de …".
- **O aceite reusa o fluxo comum:** o botão chama o mesmo `POST /aceitar` → `aceitar()`. Não existe um segundo
  caminho: o teste estático confere uma única chamada `post("/aceitar"` no saguão. No `aceitar()`, o anfitrião passa
  pela régua de herói de quem abre a mesa (`abrindo=True`), a mesma que o `criar()` já aplicava, então a régua de herói
  não muda.
- **Herói, item 2: leitura (a).** O herói escolhido na criação fica guardado no convite (`character_id` do membro
  convidado) e vem pré-selecionado no seletor. O aceite comum o confirma, ou troca por outro, igual ao convidado.
  Escolhi (a) porque a criação já pede e valida o herói (a API e a porta "Abrir a mesa" não mudam) e porque o
  `aceitar()` é usado sem nenhuma bifurcação.
- **Sem anfitrião dentro, a partida não começa:** `iniciar()` agora exige o anfitrião entre os aceitos (409
  `anfitriao_fora`: "Entre na mesa com o seu herói antes de começar a campanha/missão."). Na base, o código
  permitiria começar com o anfitrião pendente, então a correção faz parte desta frente. Na tela, "Começar" fica
  desligado com o aviso "Entre na mesa com o seu herói para começar.". O "pronto" da rodada já exigia `aceito`.
- **Recusar o próprio convite:** o "Recusar" do anfitrião dispara o "Fechar a sala" que já existe (a mesma pergunta,
  `sair()` → `_cancelar_sala_sem_lock`). Não gera pausa nenhuma.
- **"Agora não" (`/adiar`) pelo anfitrião:** continua com 409, como na base (o teste `test_so_o_convidado_adia` segue
  intacto), com a mensagem "O convite da sua sala não tem “Agora não”: para desistir, feche a sala.". A tela não
  oferece esse botão para a sala própria.

## (b) Decisões de interpretação (onde o brief mandou seguir a régua atual)

1. **Uma mesa por vez: o `_exigir_mesa_unica()` ganhou uma cláusula. É divergência do brief, nomeada aqui.** O brief
   parte da premissa de que "a sala própria ainda não aceita já conta como a mesa dele pelas regras atuais". Pelas
   regras atuais, ela não contaria: só conta membro `aceito`, e convite pendente não bloqueia. Sem mexer, o criador
   pendente poderia abrir N salas e aceitar convite de outra mesa, o que quebraria
   `test_anfitriao_com_sala_aberta_nao_cria_outra`. Para que **a régua não mude no efeito**, a consulta conta também
   `m.state = 'convidado' AND g.state = 'lobby' AND g.host_user_id = m.user_id`. O resto (o que é mesa ativa,
   mensagem, exceção da própria mesa) ficou igual. Se a mesa preferir outra saída, é só essa linha.
2. **A sala não fecha enquanto o anfitrião olha:** `ver()` mantém a sala viva (o "toque" de 1 min) quando quem olha
   é o anfitrião, mesmo pendente. Antes ele era `aceito` e tocava. Sem isso, o anfitrião esperando os amigos no saguão
   teria a sala fechada em 30 min, o que mudaria um comportamento de hoje.
3. **O próprio convite não vence:** `_expirar()` (48 h) ignora o anfitrião. Sem isso, uma sala muito movimentada
   poderia ficar sem anfitrião, porque `_membro()` recusa quem está `recusado`. Na prática, a sala fecha antes por
   inatividade.
4. **Recusar = "Fechar a sala" com a pergunta de confirmação:** reusei o botão e o diálogo existentes, em vez de
   fechar sem perguntar. Fechar desfaz a sala também para os convidados, e esse é o fluxo que já existe.

## (c) O que ficou fora, e por quê

- **Link copiável pelo convidado (parte 2 do 147):** as 9 decisões ainda estão em consolidação com o Duet da Saya.
  Nenhuma linha de link mudou e `app/link_sala.py` está intocado.
- **Coexistência do próprio convite com o convite de outra mesa** (teste deliberado do Quati): não redesenhei nada.
  Efeito do desenho, registrado para o Quati: com a sala própria pendente, ele **não** aceita o convite de outra mesa
  (409 `mesas_abertas`, "esperando jogadores"), exatamente como na base, quando era `aceito`. O convite da outra mesa
  continua chegando pelo aviso flutuante, como antes.
- **Ponto que pede decisão de produto, não mexido:** se o anfitrião, ainda pendente, passa o papel a um aceito
  (`passar_anfitriao`), ele vira um convidado comum da sala. Se depois recusar, o novo anfitrião ganha a pausa
  "recusou" de 5 min contra ele (régua atual do `sair()` de convidado). O caso é raro e fica para a mesa decidir.
- **O que mudou fora das âncoras** (necessário para o fluxo e para a CI, sem tela nova):
  - `app/grupo.py` (`_expirar`) e `app/grupo_rodada.py` (`iniciar`);
  - `static/aventuras.js` (a sala própria segue "Ir para a sala"/"Abandonar"; sem isso, o anfitrião veria "Convite de
    <o próprio herói>" e o atalho "Ir para minha sala aberta" sumiria);
  - os ajudantes de 19 arquivos de teste e 10 scripts (`scripts/ux/checar-{aventuras,saguao-link,caixa-acao,hud-missao,mesa-encerrar,mesa-topo,sala-espera,sala-fecha}.mjs`,
    `medir-licenca.mjs`, `scripts/rolagem/semear.py`). Todos ganharam o passo "o anfitrião aceita o próprio convite"
    antes de começar. Nenhuma asserção foi afrouxada.
- **Scripts não tocados que só abrem a sala para fotografar o saguão** (`checar-caixas-vazias`, `checar-celular`,
  `checar-hud`, `checar-raio`, `checar-ux5-icones`, `checar-ux5-listagens`, `checar-campanha-rank`): não quebram, mas
  o saguão deles agora mostra o próprio convite. Nenhum roda no CI.
- **`?v=`:** não precisou subir pin. O servidor troca o `?v=` pelo hash do arquivo (`app/estaticos.py`).
- **Pré-existente em `scripts/rolagem/semear.py`:** a conta `a` abre uma sala e logo tenta abrir outra mesa, que a
  régua de uma mesa por vez barra (na base também). Não corrigi.

## (d) Testes

- **Linha de base** (cópia limpa de `2e2c05d6`, os 26 arquivos que criam sala + `test_mesa_servico`,
  `test_sala_espera`, `test_ux3_saguao`, `test_mesa_espelho_topo`): **283 passed, 2 skipped**.
- **Depois do servidor, antes de ajustar os testes:** 76 falhas e 4 erros, todos de teste que criava a sala e começava
  sem o anfitrião aceitar. Depois dos ajudantes corrigidos, a vizinhança ampliada (os mesmos + `test_fase2_inspiracao_oferta`,
  `test_grupo_limite_ia`, `test_pergaminho_uso_unico`, `test_tela_jogo`, `test_modulos_divididos`): **449 passed, 2 skipped**.
  Isso inclui todos os focados do brief: `test_convite_mesa`, `test_mesa_unica`, `test_mesa_servico`, `test_grupo`,
  `test_sala_espera`, `test_sala_fecha_pra_todos`, `test_bambu_fechamento_sala`.
- **Novos (`tests/test_convite_propria_sala.py`): 9 passed.** Na base, 7 deles falham. Os 2 que passam na base são
  guardas de regressão: sem pausa ao recusar, e fora do aviso flutuante.
  - sala só com o criador mostra o próprio convite (estado, herói guardado, assento 0, link, lista);
  - o próprio convite não vai ao aviso flutuante nem ao contador;
  - aceitar pelo fluxo comum (trocando o herói no aceite) → `aceito`; aceitar de novo → 409;
  - anfitrião pendente não começa (409 `anfitriao_fora`), mesmo com o mínimo de aceitos; aceitou → começa;
  - recusar o próprio convite fecha a sala sem pausa; `/adiar` do anfitrião → 409 sem pausa; abre outra na hora;
  - convidado chamado na criação segue o fluxo de hoje (pendente → aceito; o anfitrião segue pendente);
  - sala própria pendente conta como a mesa dele (não abre outra nem aceita convite de outra mesa; a própria nunca
    bloqueia);
  - anfitrião olhando o saguão com o convite aberto mantém a sala aberta (75 min);
  - estático: saguão com o próprio convite, um só `/aceitar`, Recusar = Fechar a sala, Começar espera o anfitrião,
    Aventuras e aviso flutuante.
- **JS:** `node --test tests/js/*.test.mjs` → **356/356**, incluindo `mesa.test.mjs` e `sala-espera-heroi.test.mjs`.
- **`ruff check app tests`:** limpo. **`python scripts/catraca.py`:** exit 0 ("54 funções acima de 12; mypy no motor:
  0 erros", sem piora).
- **Checadores do CI tocados, contra o servidor falso:** `checar-saguao-link.mjs` → "Tudo certo" nas 3 telas, com os
  dois passos novos ("o anfitrião vê o próprio convite no bloco da sala" e "aceita o próprio convite e senta como os
  convidados"); `checar-aventuras.mjs` → "Tudo certo", 345 OK.
- **Não rodados:** a suíte completa (só no CI); Vale/LanguageTool. Textos novos de tela: "Entre na mesa com o seu
  herói para começar.", "Entre na mesa com o seu herói antes de começar a {campanha|missão}." e "O convite da sua sala
  não tem “Agora não”: para desistir, feche a sala." Stylelint não se aplica, porque nenhum CSS foi tocado.

## (e) Peso da primeira tela (`tests/test_peso_do_front.py` passa)

| | gzip |
|---|---|
| antes (`2e2c05d6`) | 244.448 B = 238,72 KB |
| depois | 244.528 B = 238,80 KB (+80 B, todos no `grupo.js`; `aventuras.js` é tardio) |
| teto | 240 KB (folga de 1,20 KB) |

## (f) Prints da prova nas 3 telas

Servidor falso (`RPG_LLM_FAKE=1`, banco próprio em `tmp-testes/147-ci.sqlite`, porta 8781). Fluxo pela tela: Aventuras
→ "Abrir a mesa" → saguão com o próprio convite → "Entrar com este herói" → dentro. Ferramenta:
`~/workspace/orquestracao-claude/tmp-testes/147-ferramentas/capturar.mjs` ("Tudo certo", sem erro de JS, nada vaza).

- Convite no bloco: `~/workspace/orquestracao-claude/tmp-testes/147-prova/fluxo/1-convite-{360x640,412x892,1366x768}.png`
  (e `1-convite-inteira-*.png`, página inteira)
- Dentro da sala: `~/workspace/orquestracao-claude/tmp-testes/147-prova/fluxo/2-dentro-{360x640,412x892,1366x768}.png`
  (e `2-dentro-inteira-*.png`)
- Capturas dos checadores: `~/workspace/orquestracao-claude/tmp-testes/147-prova/saguao-link/` e `…/147-prova/aventuras/`

O convite do anfitrião usa o mesmo bloco do convidado, sem componente novo e sem caixa dentro de caixa. Enquanto o
convite está aberto, o assento dele mostra "Escolhendo · anfitrião" com o avatar genérico, igual ao convidado que
escolhe. Depois do aceite, mostra "Pronto · anfitrião" com o retrato.

## (g) Critérios do documento do Duet (https://claude.ai/artifact/W2FacS614rTrJ6PAcSxEAN)

- **Conferidos:** nenhum. Tentei ler pelo conector Claude Docs (`read`), mas a permissão da ferramenta não foi
  concedida nesta sessão, e não insisti.
- **Sem conferência:** os 10 itens e os 20 casos de borda, todos. Não inventei critério: o escopo seguido foi o do
  brief, itens 1 a 6, cada um atendido como descrito em (a) e (b). A mesa precisa cruzar com o documento antes de
  publicar.
