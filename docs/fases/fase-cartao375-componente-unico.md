# Cartão 375: componente ÚNICO de missão (etapas 1–2)

Base: `main` `55a35887` (#771). Branch `caju/cartao375-componente-unico`. Sessão Sasa (perfil padrão); a Conta 3
continua deste checkpoint. Sem merge.

Brief: `~/workspace/orquestracao-claude/brief-componente-unico-missao.md` (decisão do Erick, 30/12 21:54; desenho
refinado 22:13: solo e sala = O MESMO componente, a sala só acrescenta a PRESENÇA dos jogadores).

Escopo desta sessão: etapa 1 (inventário) e etapa 2 (componente). Etapas 3 (roteamento total, apagar o caminho
antigo, prints nas 3 telas) e 4 (dados do catálogo contra o contrato) ficam para a próxima sessão.

## Checkpoint

- [x] Doc da fase (este arquivo).
- [x] Etapa 1: inventário dos caminhos em `docs/componente-missao-inventario.md` (solo×grupo primeiro).
- [x] Etapa 2: `static/missao-tela.js` (o componente) + `tests/js/missao-tela.test.mjs` (20 testes).
- [x] Gates: JS 607/607 (`node --test tests/js/*.test.mjs`), vizinhança Python 1177 ok (49 arquivos: CSP, peso do
  front, estáticos, anti-IA, 318, HUD, mesa, grupo, mapas, tela de jogo...), `ruff check` ok, `catraca.py` exit 0.
- [x] Push da branch + relatório `~/workspace/orquestracao-claude/sasa-375-resultado.md`.
- [ ] Etapa 3 (próxima sessão, Conta 3): roteamento total — ver "Plano da etapa 3" abaixo.
- [ ] Etapa 4: dados do catálogo contra o contrato (cartão 358).

## O que o componente cobre (etapa 2)

`static/missao-tela.js`, ES module sem import absoluto (roda no Node dos testes), sem `window`, sem `#jogo`/`#grupo-mesa`:

- **Contrato:** `CONTRATO` (campos do `mundo_publico` que ele lê) e `conferirContrato` (espelho do cartão 359:
  objetivo, marcos, um final e ele por último, sem repetidos).
- **Modelo puro:** `modeloDaMissao({ mundo, presenca, desfecho, heroi, extras, xp, faltas, linhaDoTempo, ecos })`
  → cena (lugar, linha de direção 318, PV/PE/XP + condições, chips Ação·Bônus·Reação, alvo), opções (golpes na Cena
  em combate, "O que fazer agora" no painel fora dele; rascunho/mochila/encerrar/rumo/viagem/voto), missão (objetivo,
  marcos com pulado e "falta"), Diário (pergunta, pessoas, pistas, ecos, linha do tempo), ação (Agir ou Pronto).
- **Presença:** `PRESENCA` (lista fechada, cada item com a classe a/b do inventário) e `presencaDaSala(d)`, que
  traduz o GET `/api/grupos/{id}` só para essas chaves.
- **Marcação única:** `montarTelaMissao(host, { prefixo, sala })` + `desenharTelaMissao(raiz, modelo, eventos)`.
  Nós de presença nascem com `data-presenca`; o único nó comum que a presença toca é o rótulo do botão de envio
  (`data-rotulo-envio`: Agir × Marcar pronto, classe b). A barra 348/360 entra por `eventos.tecnicas(barra, campo)`
  (a `barraDeTecnicas` de `tela-jogo.js`).
- **Prova central (teste):** com o mesmo mundo, a árvore do solo e a da sala são idênticas depois de tirar os nós
  de presença, fora e dentro de combate; e um teste prova que a comparação não é vazia.

## Plano da etapa 3 (onde a Conta 3 continua)

1. CSS: criar `static/missao-tela.css` (ou levar ao `hud-missao.css`) trocando os seletores `#jogo …` e
   `#grupo-mesa …` das regras de tela de missão (inventário R2: gravura 195/48, ux 188/112, hud-missao 69/44) por
   `.missao-tela …`. Medir peso da 1ª tela (≤ 240 KB; o componente é baixado só quando a partida abre, como o
   `tela-jogo.js`).
2. Solo: `app.js` monta o componente em `#jogo .mesa` e troca `atualizarCena`/`atualizarAtalhos`/`hudSolo`/painel por
   `modeloDaMissao` + `desenharTelaMissao`; ligações (`envioDeAcao`, `rpgDesfecho`, `rpgPontos.ideiaRumo`,
   `rpgSombras.ideias`, `rpgChamado.ideiaRestaurar`, `rpgMapa`, `rpgInventario`, Árvore) entram por `eventos`/`extras`.
   O que ainda não está no componente e precisa entrar antes de apagar o caminho velho: bússola e "Até aqui" (C3),
   avisos acima do campo (C10: dado, caído, aviso), Bestiário (C11), mapa embutido no painel, NPCs/loja do painel,
   Poço (M3), fim com Recomeçar/gancho/revelação da recompensa (F1), "Ver todas" das pistas, Ficha no painel.
3. Sala: `grupo.js` passa a montar o mesmo componente com `sala: true` e `presencaDaSala(d)`; as ideias deixam de
   enviar (A3), ganham chips (C5) e barra (C8). Saguão (`#grupo-preparo`) fica fora.
4. Apagar o caminho antigo: marcação `#jogo`/`#grupo-mesa` de dentro da `.mesa`, `grupo-ferramentas.desenharIdeias`
   e `ideiasDaCena`, `atualizarAtalhos`, o CSS por id. Aceite: busca pelos layouts antigos = zero.
5. Torre: decisão da mesa/Erick (inventário, item 4 do fim).
6. Testes que fixam a marcação antiga (ids `#cena-objetivo`, `#grupo-atalhos`, `#tecnicas-cena`...) mudam de contrato
   junto — nomear cada um no corpo do PR (nunca afrouxar).
7. Prints nas 3 telas (360×640, 412×892, 1366×768): Krampus, uma comum e uma S, solo e grupo.

## Notas

- `docs/mapa-do-que-falta.md` não tem item deste cartão; nada a marcar.
