# Fase · Cartão 367 — a rolagem do dado para quem joga pelo leitor de tela e pelo teclado

Nota 91 (auditoria jogada de 30/12), frente Telas: "dado 3D, rolagem e acessibilidade". O texto do cartão não está no
repositório; o escopo abaixo saiu da leitura do código da mesa (`static/mesa/`) e da tela cheia
(`static/rolagem-tela-cheia.js`). A mesa revisa se é isso que a auditoria apontou.

## O que estava errado

1. **O resultado não chegava ao leitor de tela.** O seu placar (`mesa-jogo-resumo`) e o "Você começa." nasciam já com
   `role=status` e com o texto dentro. Região viva que entra pronta no DOM não é anunciada (NVDA e VoiceOver só leem o
   que muda depois que ela existe). O ataque do inimigo e os dados de dano não tinham papel nenhum. O destaque sobre a
   mesa é `aria-hidden` (é só para o olho), então quem não vê a tela não ouvia nenhum número.
2. **O foco caía no começo da página depois da rolagem.** Na espera, o foco vai para o "Lançar o d20"; no clique o botão
   some, e no fim da cena a barra (com o Pular) e os controles saem do cartão. Quem joga pelo teclado ou pelo leitor
   voltava ao topo da página.
3. **O palco da tela cheia se chamava "Toque para ver o resultado" também na espera**, quando tocar no fundo não faz
   nada (cartão 320) e quem decide é o Lançar.
4. **O dado 3D e o dado 2D eram lidos.** O canvas do 3D não tinha nome nem `aria-hidden`. O dado 2D (sem WebGL ou com
   "reduzir movimento") troca de número ao acaso a cada 60 ms enquanto gira, e o leitor lia esses números.

## O que mudou

- `static/mesa/mesa-jogo.js`: uma região viva só (`mesa-jogo-aviso`, `role=status`, `aria-live=polite`), criada vazia
  com a caixa. Cada resultado entra como uma frase nova, na ordem em que aconteceu: o seu placar
  (`fraseDoPlacar`: "Seu ataque: d20 14, 14 + 5 = 19, contra a defesa 15, Acerto, Dano 9, Força +3 · Proficiência +2."),
  cada dado de dano, o ataque do inimigo e quem começa. O resumo e o veredito deixam de ser regiões vivas (uma voz só).
  Oito segundos depois do fim da cena a região sai do cartão, para a crônica não ler o resultado duas vezes.
- No fim da cena, se o foco estava na cena (Lançar, Pular) ou se perdeu, ele vai para a caixa da rolagem
  (`tabIndex=-1`, nome "Mesa de dados: …"). Se estava em outro lugar (o lance que rola sozinho no Rápido ou no duelo),
  fica onde está.
- `static/rolagem-tela-cheia.js`: o nome do palco segue o momento ("Use o botão Lançar para rolar." na espera;
  "Toque, ou aperte Enter, para ver o resultado." no lance).
- `static/mesa/render3d.js` e `static/mesa/mesa.js`: o canvas 3D e a raiz do dado 2D ficam `aria-hidden`. O número que
  vale continua na lista do cartão (e no texto da subida de nível, em `vida-nivel.js`).
- `static/mesa/mesa.css`: a região viva usa o mesmo recorte fora da vista do item em espera (`.mesa-placar-espera`).

Nenhuma regra, número ou tempo de animação mudou. A versão `?v=` dos módulos sai do conteúdo (`app/estaticos.py`).

## Checkpoint

- [x] Leitura do código (base main 89deea3). Nenhum PR aberto mexe em `static/mesa/` nem em `rolagem-tela-cheia.js`.
- [x] Teste novo `tests/js/cartao367-mesa-leitor-de-tela.test.mjs` (9 casos, DOM de mentira com foco, `isConnected` e
  tela cheia aberta): frase do placar, região viva vazia na abertura e uma frase por resultado, veredito, foco no fim
  (Lançar e Pular), foco que fica no campo no lance que rola sozinho, nome do palco, canvas e dado 2D fora do leitor.
  Os casos da região viva e do foco falham na base.
- [x] `node --test tests/js/*.test.mjs`: 645/645.
- [x] pytest dos testes de fonte que leem a mesa (`test_mesa_tela`, `test_ux5_celular`): 16/16. Os que sobem a API
  (FastAPI, rcssmin) ficam para o CI: o ambiente desta sessão não tem as dependências e não instalei nada.
- [ ] axe nas telas (`scripts/ux/checar-ci.mjs`) e leitor de tela de verdade (NVDA ou VoiceOver no celular): não rodei
  aqui, fica para o CI e para a mesa.

## Fora deste cartão

- O palco da tela cheia não prende o foco nem torna o resto da página inerte: com Shift+Tab dá para sair dele para a
  página de trás. Prender o foco mexe na tela cheia inteira (e na Loja, que abre dentro de um `dialog`); vale um cartão
  próprio se a mesa quiser.
- A base do axe da tela da mesa (`docs/acessibilidade.json`: `color-contrast` e `label-content-name-mismatch`) não
  mudou. Pelo registro do PR #215 elas são o nome do botão do topo e o contraste no tema escuro, comuns a várias telas;
  não as conferi aqui, sem o axe rodando.
