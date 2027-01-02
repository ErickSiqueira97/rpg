# Cartão 299 — Torre-dungeon no Componente Master de Missão (piloto dos andares 1–3)

Branch `caju/cartao299-torre-componente` · Conta 3 · base `ssh/main` `76b57916` (rebase de 01/01 22:26).
Brief: `briefs-fila-01-01/brief-conta3-299-torre-componente.md` + `prompt-conta3-299-retomada-vigia-2226.md`.
NÃO mexe no PR #679 (piloto de botões reprovado). A mesa abre o PR.

## Desenho do Erick (31/12 13:30–13:35, é o que vale)

A Torre é uma campanha infinita DENTRO do componente master de missão (cartão 375): mesma Cena (narrador, PV/PE,
chips, barra de técnicas, Agir); o painel Missão vira a vista da Torre; o Diário guarda os andares vencidos. Cada andar
é uma mini-missão com mecânica própria antes/junto do chefe; o narrador costura a subida.

## Escopo desta entrega (um passo)

1. **Andares 1–3 com mecânica** (dados em `data/torre/provas-piloto.json`, motor em `app/torre_provas.py`):
   - 1º **furtividade**: passar pelas sentinelas sem ser visto. Chegar escondido = o guardião começa desprevenido
     (o herói age primeiro); ser visto = o guardião desperta e rola iniciativa.
   - 2º **rastro/porta**: seguir o rastro e achar a porta escondida do guardião; cada pista falsa custa PV.
   - 3º **chefe com mecânica**: o guardião luta protegido por um selo (+Defesa); um teste para quebrar o selo tira a
     proteção, no meio da luta.
   - Os testes são do motor compartilhado (`resolve_action`, desafios com repetição e "passa com custo" depois de 2
     falhas); o servidor monta a intenção do teste a partir do andar (a IA só narra).
2. **Costura da subida**: abrir o andar grava a cena de chegada (porta, escada, o andar novo) na trilha da narração;
   cumprir a prova grava a passagem para o guardião; o narrador recebe o andar e a etapa a cada turno.
3. **Recompensa por andar vencido** (QA Bambu 01/01 15:35/16:05: andares vencidos sem crédito): cada andar do piloto
   paga Runas na vitória, uma vez por temporada e herói (chave de idempotência na carteira). O caminho marco/recuo
   (pós-#864) continua pagando. Testes nos dois caminhos.
4. **Tela**: a subida monta o componente (`static/missao-tela.js`) em `#torre` (prefixo `torre-`); o painel Missão
   mostra a vista da Torre (andar, etapa, próximos andares, recorde); o Diário guarda os andares vencidos; Seguir /
   Descansar / Recuar entram como opções do painel.

Fora (frente seguinte): andares 4+ com mecânica, ranqueada da Torre, painel público, Torre em grupo no componente,
andar raro de adestrar o guardião.

## Checkpoint (fonte da verdade)

- [x] Rebase na `ssh/main` fresca (76b57916), worktree limpo.
- [x] Leitura: Torre atual (motor/serviço/narração/tela) e componente 375.
- [ ] CSS do componente vale para `#torre` (`:is(#jogo, #grupo-partida)` → `+ #torre`; ids `+ #torre-X`) e os pins dos
      testes acompanham (mesmo contrato, um prefixo a mais). Peso da 1ª tela medido.
- [ ] Dados + `app/torre_provas.py` + motor (abrir_andar/agir) + testes do motor.
- [ ] Recompensa por andar + testes (vitória paga; recuo/marco segue pagando; não paga duas vezes).
- [ ] Serviço/vista + narração com a etapa + testes da API.
- [ ] Tela: torre.js monta o componente; JS test; checador nas 3 telas.
- [ ] Gates: ruff, catraca, pytest focado + vizinhança, JS.
- [ ] Push + relatório `comentarios/299-conta3-20270101.md`.

## Divergências (nomeadas)

- (a preencher)
