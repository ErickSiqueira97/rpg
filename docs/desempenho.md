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

## Próximos passos sugeridos

- **Fontes:** hospedar as fontes no próprio servidor, só com os pesos usados e com `font-display: swap`, ou pré-carregar a principal. É o maior ganho previsto.
- **CSS:** a refatoração em uma camada de tokens (item P da Fase 3) deve tirar regras repetidas do `gravura.css` e do `ux.css`.
- **JS sob demanda:** duelos, grupo, amigos e bestiário somam cerca de 28 KB gzip. Hoje o `app.js` chama esses módulos ao abrir o lobby, então tirá-los da primeira tela exige mexer no `app.js`. Isso fica para depois que a outra conversa terminar o HUD do turno.

## Teto no CI

`tests/test_peso_do_front.py` falha se a primeira tela passar de 275 KB gzip, o peso atual com uma folga pequena. Baixe o teto sempre que o front ficar mais leve. A meta do plano é 250 KB.
