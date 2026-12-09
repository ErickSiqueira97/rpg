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

## Fase D2: lobby, hub, Mochila e criação

- **Barra de cima:** Feedback, Loja e Aparência têm o mesmo losango (0,6rem), a mesma altura (44 px) e vãos iguais, alinhados à margem direita.
- **Topo do lobby:** o título aparece inteiro. Perfil, Sair e Changelog usam o secundário, com a mesma altura e, no celular, a mesma largura (três colunas).
- **Seus heróis:** Perfil do herói e ⋯ usam o secundário e têm a mesma altura. "Novo personagem" aparece inteiro, em largura total, no fim da fila.
- **Cartão do herói:** a barra de XP ocupa a largura do texto, o losango fica no meio da linha do nome e o nível sai como "nível 1".
- **Ações pendentes:** o título quebra linha em vez de virar reticências, e a barra e o botão têm a mesma largura.
- **Abas do hub:** os vãos entre os rótulos são iguais e o sublinhado tem a largura do texto. O selo da barra de baixo é redondo, com o número no meio.
- **Mochila:**
  - as caixas da grade e os espaços do boneco têm a mesma altura, com o ícone e o rótulo no meio;
  - o rótulo quebra linha em vez de cortar;
  - na grade 3×3 do celular só aparece o fio do espaço escolhido (os outros cruzavam as caixas);
  - "Ampliar" fica abaixo do retrato, na largura dele.
- **Criação:**
  - o rodapé tem um secundário (Detalhar/Voltar) e um primário (Criar herói/Continuar), com a mesma largura. O "Cancelar" saiu, porque repetia o × do topo;
  - as etapas são numeradas de 1 a 5;
  - as descrições de arquétipo e classe aparecem inteiras, e o Conceito tem 3 linhas;
  - depois de escolher o arquétipo, uma linha diz a raça, a classe e a origem que ele trouxe.
- **Nomes:** quebram entre palavras, nunca no meio de uma.
- **Lobby sem herói:** a carta "?" fica no meio do quadro.

A conferência em 360×640 e 412×892 é feita por `scripts/ux/checar-d2.mjs`.
