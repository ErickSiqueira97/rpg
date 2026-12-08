# Sistema de design (Fase D1)

As 9 regras valem para todas as telas, no celular (360×640 e 412×892) e no computador. A implementação comum fica na seção "Fase D1" do fim de `static/ux.css`, que é carregado por último. Os acertos de cada tela vêm nas fases D2 (lobby, hub, criação) e D3 (saga, aventuras, campanha, missão e o resto).

## As regras

1. **Um primário e um secundário.** O primário é `.botao-selo` (carmim cheio, filete duplo) e o secundário é `.botao-contorno` (carmim contornado). Os dois têm a mesma altura (`--botao-altura`, 44 px), o mesmo raio (`--botao-raio`) e a mesma fonte (IM Fell SC, 1rem). Num mesmo grupo nunca se mistura botão grande com link sublinhado ou link itálico.
2. **Uma ação secundária só.** É sempre "Detalhes", com o estilo secundário. O "Ver detalhes" e o link sublinhado saíram do cartão do carrossel.
3. **Uma grade de espaçamento.** `--espaco` (0.75rem) separa blocos e `--espaco-grupo` (0.5rem) separa elementos do mesmo grupo. As margens laterais são as mesmas dos dois lados (`--respiro`).
4. **Uma linha de base comum.** Elementos do mesmo grupo ficam na mesma linha e com a mesma altura. O par do cartão (Jogar + Detalhes) divide a largura meio a meio, com `align-items: stretch`.
5. **Nenhum texto cortado.** Nenhum rótulo some com reticências ou sai da tela por falta de largura. As sugestões da cena viram uma coluna de largura total no celular.
6. **Nenhum vazio morto.** Nenhuma tela termina com um terço vazio: o conteúdo fica centralizado ou vai até o rodapé.
7. **Zero redundância.** Nenhuma informação ou ação aparece duas vezes com a mesma função. Por exemplo, o selo "Escolhida para a preparação" saiu, porque a preparação já segue o cartão à vista, e a faixa da Guilda diz só o rank, porque o título já diz "Guilda do Arremate".
8. **Folga no fim da página.** Nada fica escondido atrás do rodapé fixo, que no celular é a barra de abas.
9. **Números consistentes.** O nível é sempre em algarismo arábico, e o mesmo dado sai sempre no mesmo formato. A EB Garamond desenha por padrão o "1" antigo, parecido com um "I", então o corpo usa `font-variant-numeric: lining-nums`. A IM Fell só tem algarismos antigos, então onde há número dentro de texto IM Fell (como o "nível" no cartão do herói) o texto vai em EB Garamond.

## Bloqueio único

Uma saga, um ato ou uma missão bloqueados pelo rank da Guilda **nunca** mostram um Jogar ativo: nem no cartão, nem nos detalhes, nem no mapa. O servidor continua sendo o juiz e recusa o pedido (`409 rank_insuficiente`). A tela só deixa de oferecer o que ele recusaria.

- **Cartão:** no lugar de Jogar, aparece "Ir à Prova" quando o que falta é a Prova. Quando falta outra coisa, fica só "Detalhes".
- **Detalhes da saga:** o ato aparece como "Bloqueado", com o que falta.
- **Mapa:** o servidor marca o ato como `bloqueado` e tira a ação de abrir (`app/mapas.travar_atos_pelo_rank`). Os lugares que abriam esse ato também perdem a ação.
- **Preparação da missão:** mostra o objetivo da missão à vista e o motivo do bloqueio, e "Preparar e iniciar" fica desligado.

## Caminho até a Guilda

A faixa "Guilda do Arremate" fica no hub do herói, logo abaixo do cabeçalho. Ela mostra o rank e um botão:

- **Sem rank:** o botão é "Fazer a Prova" e abre Herói → Missão no cartão da Prova.
- **Com rank:** o botão é "Ir à Guilda" e abre Herói → Missão no primeiro contrato liberado.

Do lobby até a Guilda é 1 toque. "Pedir reavaliação" fica na mesma faixa.
