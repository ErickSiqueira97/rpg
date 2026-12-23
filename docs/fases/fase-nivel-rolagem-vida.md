# Subida de nível com rolagem de vida do jogador

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/nivel-rolagem-vida`, base `main` `cfc57f97`.
Conta 2. **Sem push**: a mesa publica e abre o PR (título e corpo no fim deste documento).

## Origem

Jogador real subiu para o nível 2 no meio do jogo: PV máximo 11 → 18 (+7), PV atual continuou 5. O dono (23/12)
transformou a subida de vida em mecânica: o momento "Você subiu para o nível N — rode o dado para subir sua vida",
o jogador rola o dado de vida, o valor entra na hora no PV máximo **e** no PV atual (sem passar do máximo), em
qualquer lugar, inclusive no meio da batalha.

## Como o sistema fazia antes (conferido no código, `cfc57f97`)

- **Onde:** `app/engine/sheet.py::grant_xp`, chamado em 6 lugares (conclusão solo e guardião em
  `app/turno_etapas.py`, Chamado do Poço em `app/narrator.py` e `app/rotas_sagas.py`, ato da mesa em
  `app/grupo_narracao.py`).
- **Qual dado:** `hit_die(classe)` = `CLASSES[classe]["dv"]` (d6 a d12, pela classe; a Via não muda o dado).
- **Conta:** `hp_per_level` = **média fixa** `dv // 2 + 1` + modificador de Vigor + Robustez do rochoso (+1 até o
  nível 10), mínimo 1. **Nada era rolado**: o d10 do Espadachim dava sempre 6 + Vigor.
- **Onde aplicava:** só em `sheet["vidaMax"]`. O PV atual vive no mundo de cada missão (`world["vida"]`); o próximo
  turno só copiava o máximo novo (`sincronizar_vida_max`) e cortava a vida nele — por isso o 5/18 do relato.
- Fora da missão não existe PV atual: a missão nova começa cheia com o `vidaMax` da ficha.

## Divergência do plano (nomeada)

O desenho supõe que o sistema já rolava o dado ("se hoje o sistema já rola o dado automaticamente..."). **Não
rolava: era média fixa.** Não dá para ter as duas coisas ao pé da letra (rolagem do jogador e conta igual).
Escolha desta frente: **a conta continua peça por peça** — o mesmo dado da classe, o mesmo modificador de Vigor, a
mesma Robustez, o mesmo mínimo 1 — e **só a parte do dado deixa de ser a média fixa e passa a ser a face rolada**.
Consequência: o valor esperado por nível cai 0,5 PV (d10: média fixa 6, média da rolagem 5,5) e aparece variação
entre heróis. Se o dono preferir manter a média fixa, a troca é uma linha (`ganho_de_vida` em `sheet.py`) e o
momento continua igual. **Gate do dono.**

## Desenho técnico

- Ficha ganha `vidaPendente` (níveis esperando a rolagem, em ordem) e `vidaRolada` (`{"nível": face}`).
- `grant_xp` não soma mais PV: anota o nível em `vidaPendente`. Nada se perde se a tela fechar: a pendência é da
  ficha, no banco.
- `POST /api/personagens/{id}/vida-nivel`: rola **um** nível (o menor pendente), soma no `vidaMax` e no PV atual de
  cada missão solo em andamento do herói (sem passar do novo máximo; herói caído a 0 PV não levanta). Devolve dado,
  face, conta e PV antes/depois. Várias subidas = várias chamadas, uma por nível.
- O dado é **determinístico por herói e nível** (`roller("vida|<herói>|<nível>")`, com o segredo do servidor):
  repetir o pedido (outra aba, turno que regravou a ficha velha) dá a mesma face — não há rerrolagem.
- Recontas da ficha (`apply_sheet_traits`) usam a face guardada; nível sem face (fichas antigas) segue com a média.
- Tela: módulo tardio `static/vida-nivel.js` (+ `.css`), fora da primeira tela. Abre depois do turno, ao entrar na
  missão e no saguão quando a ficha tem pendência. Não trava o turno: o turno não espera a rolagem.

## Passos

- [x] 1. Mapear o sistema de hoje e registrar (acima).
- [ ] 2. Motor: `grant_xp` com pendência, rolagem, recontas com face; testes focados.
- [ ] 3. Rota de rolagem + aplicação no PV atual das missões; testes.
- [ ] 4. Textos (linha de nível, recompensa, ficha) coerentes com a rolagem.
- [ ] 5. Tela: momento da rolagem (missão e saguão), 360×640, 412×892, 1366×768.
- [ ] 6. Provas: ruff, catraca, testes focados, playtest com prints.
- [ ] 7. Mapa do que falta, resumo e corpo do PR.

## Andamento

(atualizado a cada passo)
