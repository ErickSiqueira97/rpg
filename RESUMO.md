# RESUMO — checar-secundarias volta a chegar ao Changelog

Branch local `caju/checar-secundarias-loja` (worktree `rpg-checar-secundarias`), saída de `cfc57f97` (main).
**Sem push e sem PR**: a publicação é da mesa. Checkpoint da fase: `docs/fases/fase-checar-secundarias.md`.

## Estado

**Concluído.** Um commit, um arquivo de código (`scripts/ux/checar-secundarias.mjs`) + este RESUMO + o doc da fase.
Nenhum arquivo do jogo mudou, nenhuma asserção foi afrouxada: as 91 conferências são as mesmas da main,
só o caminho até elas (e as esperas) foi corrigido.

**A quebra era do checador, não do jogo.** Cada causa abaixo foi conferida contra o jogo: em todas, o jogo faz
o que foi desenhado (#444, redesenho de Aventuras, item 4 de missão salva), e o checador é que estava desatualizado.

## Causa raiz

O roteiro do checador era de antes de três mudanças do jogo e esperava por relógio (`waitForTimeout`):

1. **Loja (#444).** A Loja da cidade virou aba da barra (`#tela-tab-loja`) e só monta os filtros de Runas depois
   da resposta do servidor. O checador abria por `window.abrirLoja()`, media `#abrir-loja` e esperava 800 ms:
   "Equipamentos (0px)" falhava e o painel da Aparência era comparado com o botão errado.
2. **Aventuras › Em andamento.** Na main, o `.carta-acao` saía `null` (linha 144, `TypeError ... reading 'click'`)
   e o processo **morria** ali. Por isso nem a Ficha nem o Changelog eram conferidos (o defeito relatado).
3. **Missão salva (item 4, `c06517ef`).** Ao voltar a uma missão salva, o jogo pergunta Continuar/Abandonar
   (`#retomar-dialog`). O checador nunca respondia, então a missão não abria e a Ficha media um diálogo fechado.

## O que o Kiro já tinha achado (diff não commitado, preservado)

- Esperas por condição (`esperar` com `waitForFunction`, prazo de 45 s) no lugar dos `waitForTimeout`, como os irmãos desde o #443.
- Loja pela aba da barra (#444), sair dela tocando noutra aba, esperar os cartões e a `.loja-linha` das Runas.
- `termo: true` no cadastro e o clique em "Li e aceito" se o termo aparecer.
- SRD: o seletor solto pegava o `<details>` escondido da Loja/Bestiário: agora é `footer .credito-srd-dobra`.
- A Aparência mede a aba `#tela-tab-loja`. Receita do cabeçalho com `/tmp/rpg-ci.sqlite`.

Com o diff dele, a Loja já passava nos 4 tamanhos. Faltavam três coisas: a espera de prontidão, a Aparência e a Ficha.

## O que eu terminei

1. **`logado is not defined`.** A espera de prontidão do Kiro usava a variável `logado` do Node **dentro** da
   função serializada para a página. Lá ela não existe, então dava `pageerror` (+1 falha por página) e a espera
   desistia na hora. Isso também derrubava a Aparência: o painel era medido antes do lobby montar. Agora a
   escolha da função é feita no Node. Prova de que não é defeito do jogo: com a espera certa, o painel fica em
   x 1152–1760 e a aba Loja em x 797–891 (1920), sem cruzar; em 360, o painel vai até y 492 e a aba começa em y 579.
2. **Ficha.** O Kiro supôs que o cartão abria a janela de detalhes (`#aventura-janela`) e procurava um
   "Continuar" nela. Não é assim: `.carta-acao` **é** o "Continuar" (entra direto na missão) e "Detalhes" é o
   secundário (`static/carrossel.js:330`). Agora o checador:
   - espera a vista "Em andamento" selecionada (`aria-selected`) e toca o "Continuar" pelo texto. Logo após
     o toque, a lista ainda mostra os cartões da vista anterior;
   - responde "Continuar" no `#retomar-dialog` quando ele abre;
   - só toca "Ficha" com a trilha da ficha preenchida. O botão aparece antes de a missão carregar o herói, e o
     toque antes disso não abre nada (`app.js:5216`, `if (fichaAtual)`).
3. Cabeçalho e comentários: Ficha aberta pelo "Continuar" (não pela janela de detalhes). O `#abrir-loja` do topo
   é o chip de moedas, que existe também no lobby. O comentário do Kiro dizia "só na missão", e isso não confere.

## Provas (servidor falso na 8765, receita do CI, Chrome headless 1243, Playwright 1.63)

| Rodada | Resultado |
|---|---|
| main `cfc57f97` (sem o diff) | 17 conferências, 3 FALHA, **morre** em `TypeError` na Ficha (linha 144): Changelog nunca roda |
| diff do Kiro | 3× `pageerror logado is not defined`, Aparência FALHA, **morre** na Ficha (`#aventura-janela` sem "Continuar") |
| este commit | **91 OK, 0 FALHA, exit 0** ("tudo certo"), 215 s e 230 s em duas rodadas; 8 linhas de Changelog (2 por tamanho) |

Vizinhos do job "testes de tela" do CI, no mesmo servidor, com o arquivo final:

| Checador | Resultado |
|---|---|
| checar-ci (axe) | exit 0, 239 OK, 0 FALHA |
| checar-duelo-ao-vivo | exit 0, 22 OK, 0 FALHA |
| checar-duelo-cabecalho | 3 rodadas: 1ª e 2ª com 0 FALHA mas exit 1 (timeout de screenshot; `Response has been disposed` na linha 73 depois das 130 OK); **3ª: exit 0, 130 OK**. Arquivo intocado nesta branch, ver observações |
| checar-termo-a1 | exit 0, 33 OK, 0 FALHA |
| checar-aventuras | exit 0, 342 OK, 0 FALHA |
| checar-saguao-link | exit 0, 99 OK, 0 FALHA |
| checar-herois-tecnicas | exit 0, 63 OK, 0 FALHA |

`pytest tests/test_ux4_secundarias.py`: 12 passed. `node --check` verde.

## Observações (fora desta frente, não corrigidas)

- O `checar-secundarias` **não está no CI** (`ci.yml` só roda os 7 acima). Por isso a quebra passou despercebida
  desde o #444. Pô-lo no CI é decisão da mesa: custa ~4 min e 4 contas.
- `checar-duelo-cabecalho` tem uma intermitência local. O `p.route` da linha 71–77 faz `r.json()` sem proteção
  contra a resposta descartada quando o contexto fecha, e uma vez o screenshot estourou o prazo. Passou limpo na
  3ª rodada e em duas rodadas de outras sessões (22/12). Se aparecer no CI, a correção é no `route` dele (outra frente).

## Head final

`caju/checar-secundarias-loja` → ver `git log -1` (commit "Checador de secundárias: ..."), sobre `cfc57f97`.
