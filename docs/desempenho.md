# Desempenho da primeira tela

Medição da Fase 3 do plano de melhoria (11/12/2026). Use estes números como base para comparar antes e depois de mudanças no front.

## Como medi

- **Ferramenta:** Lighthouse 12.8.2, perfil de celular padrão. Simula um Moto G Power numa rede 4G lenta, com a CPU 4 vezes mais lenta.
- **Servidor e página:** o servidor do jogo rodou local (`fake=True`), e a página medida foi a tela de entrada (`/`).
- **Repetições:** foram 3 rodadas de cada lado. A tabela mostra a mediana.
- **Peso em bytes:** `tests/test_peso_do_front.py` soma o HTML, o CSS e o JS que o `index.html` carrega, como o servidor manda em produção (minificados e com gzip).

## Antes e depois da minificação (`RPG_MINIFICAR`)

| | Sem minificar | Minificado |
| --- | --- | --- |
| HTML + CSS + JS da primeira tela, gzip | 371 KB | 273 KB |
| Só CSS + JS, gzip | 349 KB | 250 KB |
| Total baixado pela página (com fontes e imagens) | 616 KB | 513 KB |
| Nota de desempenho do Lighthouse | 79 (72 a 80) | 78 (76 a 83) |
| Primeira pintura (FCP) | 3,6 s | 4,0 s |
| Maior pintura (LCP) | 4,2 s | 4,0 s |
| Bloqueio da thread principal (TBT) | 0 ms | 0 ms |

A minificação cortou cerca de 100 KB do que o celular baixa. A nota quase não mudou, porque o que segura a tela hoje não é o peso do JS.

## O que segura a primeira tela

O Lighthouse estima 3,1 s de ganho tirando o que bloqueia a pintura, que está no `<head>`:

1. **O CSS das fontes do Google** (`fonts.googleapis.com`). As 4 fontes somam cerca de 185 KB em `.woff2`.
2. **Os 5 arquivos de CSS do jogo:** `gravura.css` (39 KB gzip) e `ux.css` (28 KB) são os maiores.
3. **O `tema.js`, carregado no `<head>`.**

Ele também acha cerca de 62 KB de CSS e 55 KB de JS que a primeira tela não usa.

## Fontes fora do caminho da primeira pintura (Fase 4, V)

O `<link>` do CSS das fontes do Google saiu do `<head>` do `index.html`, do `admin.html` e do `changelog.html`. Agora o `tema.js` insere esse link por script, e uma folha inserida assim não segura a pintura. O texto aparece na serifa de reserva (Georgia) e troca quando a fonte chega (`display=swap`). O `preconnect` continua no `<head>`.

| | Antes | Depois |
| --- | --- | --- |
| Nota de desempenho do Lighthouse | 83 (79 a 84) | 85 (84 a 85) |
| Primeira pintura (FCP) | 3,3 s | 3,3 s |
| Maior pintura (LCP) | 4,1 s | 3,3 s |
| O CSS das fontes na lista do que bloqueia | sim (cerca de 0,9 s) | não |

Mesma medição de antes: Lighthouse 12.8.2, celular padrão, 3 rodadas e a mediana, com o servidor minificado.

O que ainda aparece como bloqueio:
- os 5 CSS do jogo;
- o `tema.js`, que precisa rodar antes da pintura para o tema não piscar;
- os scripts do fim do `<body>`.


## Fontes no próprio servidor (item 2 do plano de 15/12)

As 4 fontes (EB Garamond, com itálico; IM Fell English, com itálico; e IM Fell English SC) agora saem de `static/fontes/`, sem o Google. São 5 arquivos `.woff2` do recorte latino, que cobre o português, num total de cerca de 240 KB, e um `fontes.css` com as regras `@font-face` (`font-display: swap`). O `tema.js` continua inserindo o CSS por script, então nada muda na primeira pintura. O que melhora: o celular não abre mais conexão com dois domínios do Google, nenhum dado do jogador vai para eles, e o CSP perdeu `fonts.googleapis.com` e `fonts.gstatic.com`. As fontes ficam um dia em cache, como as imagens. O navegador só baixa o arquivo de cada fonte quando a tela usa aquela fonte. As licenças (SIL OFL 1.1) estão em `static/fontes/` e no `LICENSES-ASSETS.md`.

## Primeira pintura sem esperar os scripts (Fase 4, W)

Três mudanças, só no `index.html` e no `tema.js`:
- os 31 scripts do fim do `<body>` ganharam `defer`, na mesma ordem de antes (o `tema.js` continua no `<head>`, sem `defer`, para o tema não piscar);
- a gravura do farol na tela de entrada era o maior elemento da página e estava com `loading="lazy"`; agora carrega com `fetchpriority="high"`;
- `mapa.css` e `mesa.css`, que só servem depois do login, chegam com `media="print"` e o `tema.js` troca para `all` quando carregam. O `<link>` fica no mesmo lugar do `<head>`, então a ordem da cascata não muda. Sem `onload` embutido, porque a CSP não libera script inline.

| | Antes (`main` 189e363) | Depois |
| --- | --- | --- |
| Nota de desempenho do Lighthouse | 86 (84 a 88) | 91 (91 a 95) |
| Primeira pintura (FCP) | 2,6 s | 1,5 s |
| Maior pintura (LCP) | 3,6 s | 3,4 s |
| Bloqueio estimado pelo Lighthouse | 1,8 s | 0,6 s |

Mesma medição de antes (Lighthouse, celular padrão, 3 rodadas, mediana, servidor minificado).

A tela de entrada já aparecia por um instante para quem está logado, porque o `app.js` só a esconde depois de `/api/eu` responder. Medi com o Playwright, CPU 4x mais lenta, 5 cargas: a entrada some entre 0,48 e 1,3 s antes e entre 0,46 e 1,2 s depois. O `defer` não criou piscada nova.

O que ainda bloqueia: `styles.css`, `gravura.css`, `ux.css` e o `tema.js`.

## Próximos passos sugeridos

- **Fontes:** o CSS delas já não bloqueia (Fase 4, V). Hospedar as fontes no próprio servidor, só com os pesos usados, ainda cortaria a ida ao Google.
- **CSS:** a refatoração em uma camada de tokens (item P da Fase 3) deve tirar regras repetidas do `gravura.css` e do `ux.css`.
- **JS sob demanda:** duelos, grupo, amigos e bestiário somam cerca de 28 KB gzip. Hoje o `app.js` chama esses módulos ao abrir o lobby, então tirá-los da primeira tela exige mexer no `app.js`. Isso fica para depois que a outra conversa terminar o HUD do turno.

## Loja sob demanda (plano de 15/12, item 9)

O `loja.js` (4,5 KB gzip) saiu do `index.html`. Ele só baixa quando a Loja abre, como já acontecia com o `tecnicas.js` e o `diamantes.js`. A aba Visuais (`colecao.js`) não depende dele, e as abas de Runas desenham depois que ele chega. A primeira tela caiu de 246,7 para 242,3 KB gzip.

O que ficou de fora, e por quê:
- **Duelos, grupo, amigos e bestiário** (cerca de 29 KB gzip): o lobby chama esses módulos assim que abre, e o bestiário precisa estar carregado no começo de cada combate para avisar o que entrou. Tirá-los daqui exige que o lobby espere por eles, o que vale um PR próprio com o teste de tela do duelo ao vivo.
- **O fim do `ux.css`** (cerca de 5 KB gzip): a primeira tela não usa nada depois da regra da barra no celular (medido com o rastreio de regras do Chromium, em 375 e 1280 px, nos temas claro e escuro). Mas muitos testes leem o `ux.css` procurando regras, algumas desse trecho, e partir o arquivo mexeria em todos eles.

## CSS do hub de Técnicas sob demanda (27/12)

O `tecnicas.js` já baixava só quando o hub abre (PR #216), mas as regras dele continuavam no `gravura.css` e no `ux.css`, que entram na primeira pintura. Elas saíram para o `static/tecnicas.css` (6,3 KB gzip), que o `app.js` baixa junto com o `tecnicas.js`. O hub só monta quando os dois chegam. Na primeira tela saíram 5,3 KB gzip (`gravura.css` −4,0 KB, `ux.css` −1,4 KB, `app.js` +0,1 KB). O teto de 240 KB não baixou, porque o pedido era abrir folga para as telas seguintes.

Para a cascata do hub não mudar, o `tecnicas.css` traz as regras na ordem original e com o mesmo `@media`. Também repete a parte `.tec-*` das regras que ficam na primeira tela por alcançarem outras coisas (como o `tec-voltar`, que a Árvore usa, e os seletores mistos). Sem essa cópia, uma regra movida passaria a ganhar de uma que vinha depois dela. Foi o que a prova achou no link da licença do hub, que caía de 44 para 24 px. A prova compara o estilo calculado inteiro de todos os elementos, base × branch, em 360, 412 e 1366 px. Como rodar está em `docs/fases/fase-folga-primeira-tela.md`.

## Teto no CI

`tests/test_peso_do_front.py` falha se a primeira tela passar de 240 KB gzip (hoje 237,5; era 244 até a tela do duelo e os perfis saírem da primeira tela em `duelo-tela.js` e `perfis.js`, depois que o #263 e o #264 juntos passaram do teto; era 246 até o `loja.js` sair da primeira tela no plano de 15/12, item 9), o peso atual com uma folga pequena (era 275 até a compra de Diamantes passar a baixar só quando a aba abre, e 262 até o `tecnicas.js` sair da primeira tela no plano de 14/12). Desde o PR da primeira pintura (Fase 4, W), `mapa.css` e `mesa.css` chegam com `media="print"` e não seguram a primeira pintura; eles ficam fora dessa conta e têm teto próprio de 10 KB. Baixe o teto sempre que o front ficar mais leve. A meta do plano era 250 KB e foi alcançada.
