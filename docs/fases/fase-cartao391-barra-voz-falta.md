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
3. **"Falta:" cortado no meio da palavra, e no lugar errado.** Decisão final do Erick (18:42): a linha sai da Cena e
   mora no painel Missão (Missão = futuro; Cena = só o presente). `static/hud-missao.css` desenhava `.cena-objetivo` com
   `white-space: nowrap; text-overflow: ellipsis` numa linha de 28px. O JS (`linhaDeDirecao`) já mandava a frase inteira.

## O que mudou

- [x] `missao-tela.js`: a barra só se esvazia com a missão encerrada; com o Agir travado ela fica (a técnica só escreve
      o rascunho; `envio.ocupado` continua barrando o clique no envio).
- [x] `hud-missao.css`: sai a regra que escondia a barra com o d20 esperando. **Fica** o `data-mesa-rolando`: enquanto o
      dado rola, a área de ação inteira (campo, atalhos, botões) cede lugar ao dado (`test_design_d3`, `test_grupo`),
      e a barra vai junto.
- [x] `app.js`: o aviso de ligar/desligar a voz é passageiro (4 s, só limpa se ainda for o mesmo texto). O estado que
      fica é o do botão de voz: carmim + ícone de onda (já existia), `aria-pressed`, `aria-label` e agora o `title`.
- [x] `missao-tela.js`: a linha de direção (`#missao-falta`, `.mt-direcao`) saiu da Cena e foi para o painel Missão,
      antes de "O que fazer agora". Só aparece com passo pendente ("Falta: ..."); sem ele o painel já mostra o objetivo.
      Sai o `#cena-objetivo` e o toque que abria a aba (`abrirMissao`, morto em `app.js`/`grupo.js`).
- [x] `hud-missao.css`: a linha no painel é plana e quebra em quantas linhas precisar; nada de reticências.
- [x] Testes que fixavam a linha na Cena atualizados para a decisão nova (`test_aventura_tela`, `test_cartao378_cena`,
      `test_combate_celular_campo`, lista de ids do componente) e `checar-teclado.mjs` sem a peça `direcao`.
- [x] Teste JS `391: a linha 'Falta:' mora no painel Missão` (solo e sala).
- [x] Teste JS `391: a barra de técnicas não some com o Agir travado` (falha na main, passa aqui).
- [x] Checador `scripts/ux/checar-391-componente.mjs`: solo e mesa em 360×640, 412×892 e 1366×768.

## Gates

- [x] `node --test tests/js/*.test.mjs`
- [x] `ruff check` + `python scripts/catraca.py`
- [x] pytest da vizinhança (HUD, componente, voz, peso da primeira tela)
- [x] `node --test`: 716 ok · pytest da vizinhança: 1700 ok
- [x] checador 391 no app real: 45 OK, 0 falha (capturas fora do repo)

## CI vermelho do #837 (retomada 01/01)

- [x] Causa: `testes de tela (ci)` falhava 3× em `checar-378-cena.mjs` ("C-12: o objetivo não está à vista na abertura
      do solo", 360/412/1366). O checador ainda exigia o `#cena-objetivo` que este cartão tirou. Defeito do cartão, não da
      main: na main a968dd19 o mesmo checador passa.
- [x] Correção: o C-12 virou a regra do 391 com dados reais (sem "Falta:" na Cena; `#missao-falta` no painel Missão com
      texto, solo e mesa). Na main ela falha 9× (a regressão que o Erick reapontou); aqui passa.
- [x] Rebase na main a968dd19. Gates: ruff ok · catraca ok · node 723 ok · pytest da vizinhança 562 ok ·
      checar-ci, checar-carregando e checar-378-cena com 0 falha.

## Checkpoint

- Passo atual: C-12 trocado no checador, rebase na main a968dd19, gates verdes, push feito na mesma branch. Falta o CI do #837
  ficar verde.
