# Cartão 391 — tela do componente: barra de técnicas, aviso da voz e linha "Falta:"

Defeitos achados pelo Erick jogando a mesa (Praia dos Ossos), 31/12 18:11. Dona: Sasa (Componente Master, 375).
Branch `caju/cartao391-barra-voz`. Checkpoint vivo: este documento é a fonte da verdade.

## Causas

1. **A barra de técnicas sumia.** Duas condições no componente compartilhado:
   - `static/missao-tela.js` (`desenharTelaMissao`) esvaziava a barra sempre que `modelo.acao.habilitado` era falso.
     Na mesa em grupo isso acontece **toda rodada** enquanto o mestre narra (`d.narrando`), na pausa e no limite de IA
     (`presencaDaSala`/`estadoDoPronto`). A barra sumia a cada narração e voltava no desenho seguinte.
   - `static/hud-missao.css` escondia só a barra enquanto o d20 esperava o toque (`#acao-dado` à vista), com o campo
     ainda na tela (solo e mesa).
2. **"Voz do narrador ligada. Ela lê a narração..." ficava fixo no topo da Cena.** `alternarVoz` (`static/app.js`)
   escrevia o aviso no `#status`, que só limpa quando outra mensagem o substitui. Na missão o `#status` mora logo acima
   da Cena, grudado no objetivo.
3. **"Falta:" cortado no meio da palavra.** `static/hud-missao.css` desenhava `.cena-objetivo` com
   `white-space: nowrap; text-overflow: ellipsis` numa linha de 28px. O JS (`linhaDeDirecao`) já mandava a frase inteira.

## O que mudou

- [x] `missao-tela.js`: a barra só se esvazia com a missão encerrada; com o Agir travado ela fica (a técnica só escreve
      o rascunho; `envio.ocupado` continua barrando o clique no envio).
- [x] `hud-missao.css`: sai a regra que escondia a barra com o d20 esperando. **Fica** o `data-mesa-rolando`: enquanto o
      dado rola, a área de ação inteira (campo, atalhos, botões) cede lugar ao dado (`test_design_d3`, `test_grupo`),
      e a barra vai junto.
- [x] `app.js`: o aviso de ligar/desligar a voz é passageiro (4 s, só limpa se ainda for o mesmo texto). O estado que
      fica é o do botão de voz: carmim + ícone de onda (já existia), `aria-pressed`, `aria-label` e agora o `title`.
- [x] `hud-missao.css`: a linha de direção quebra em quantas linhas precisar (flex centrado na altura de 28px quando é
      uma só); nada de reticências.
- [x] Teste JS `391: a barra de técnicas não some com o Agir travado` (falha na main, passa aqui).
- [x] Checador `scripts/ux/checar-391-componente.mjs`: solo e mesa em 360×640, 412×892 e 1366×768.

## Gates

- [x] `node --test tests/js/*.test.mjs`
- [x] `ruff check` + `python scripts/catraca.py`
- [x] pytest da vizinhança (HUD, componente, voz, peso da primeira tela)
- [x] checador 391 no app real: 39 OK, 0 falha (capturas fora do repo)

## Checkpoint

- Passo atual: PR aberto; aguardando o CI e a mesa.
