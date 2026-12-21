# Aventuras por rank: uma lista só, sem separar por tipo

Origem: correção ao vivo do Erick (20/12), com o #307 em produção: "agora todas as missões são praticamente iguais" e
"não quero diferença entre missões". A navegação por tipo (Missões, Contratos, Sagas, Campanhas em grupo) sai de
Aventuras e dá lugar ao rank. Só navegação e tela: motor, recompensas e dados de conteúdo não mudam.

## Passos

- [x] Painel único: quatro visões (Para jogar, Em andamento, Histórico, Todas) e, logo abaixo, os ranks E a S
- [x] Uma lista por rank, com missões, contratos, sagas e campanhas juntos, cada conteúdo uma vez só
- [x] Cartão igual para todos, sem rótulo de tipo
- [x] Detalhe no lugar: mapa, objetivos e o botão de ação embaixo do mapa; sem dificuldade
- [x] Livro dos Achados dentro de cada rank
- [x] Cadeado por rank (gancho visual, padrão "liberado")
- [x] Testes de tela, JS e Python; peso, paleta, ruff e catraca
- [x] Adendos 1 a 4 do Erick (prints de produção, 20/12)

## Aceite do redesenho

Provado por `scripts/ux/checar-aventuras.mjs` em 360×640, 412×892 e 1366×768 (193 conferências verdes).

- [x] Aventuras abre com os 6 ranks no topo, visíveis sem rolar no 360×640
- [x] Rank S mostra todas as aventuras S numa lista única; nenhuma seção por tipo em nenhuma das 4 visões
- [x] Nenhum conteúdo aparece duas vezes na mesma visão
- [x] Cartão sem rótulo de tipo nem selo "em grupo"
- [x] Livro dos Achados acessível dentro de cada rank
- [x] Rank bloqueado com cadeado, sem abrir o conteúdo; E sempre acessível; tudo liberado = sem cadeado
- [x] Detalhe: mapa, objetivos e botão embaixo do mapa; sem dificuldade
- [x] `checar-aventuras.mjs` e `checar-ci.mjs` verdes
- [x] Primeira tela ≤ 240 KB; paleta sem subir teto; `ruff check app` limpo; catraca exit 0
- [x] Testes JS verdes

## Adendos do Erick

### 1. Imagem do cartão em cover

- [x] A arte enche a capa em qualquer proporção, sem faixa vazia e sem esticar, nos três tamanhos.
- **Causa:** o banner era um `<svg>` com a pintura num `<image>`. A Cripta e o Labirinto são arquivos SVG de 936×410 com a
  arte dentro; o navegador ignora o recorte pedido para um SVG dentro de outro e centraliza a arte inteira. As laterais
  eram a gravura gerada de trás.
- **Correção:** a pintura virou um `<img>` com `object-fit: cover`. No celular a capa é 3:1 (a proporção das pinturas).
- **Prova:** Cripta, arte 936×410 numa capa de 326×109 (360×640) e 378×126 (412×892); 4 cartões por rank e a Cripta.

### 2. Botões nunca cinza

- [x] "Detalhes", "Abandonar" e "Entrar na sala" com cor da paleta, no tema claro e no escuro.
- **Causa:** o `.botao-contorno` misturava 35% de branco ao papel. No tema escuro isso dá cinza, com contraste de 1,8:1.
- **Correção:** o fundo mistura `--carmim` a `--papel`. Menor contraste agora: 5,6:1 no claro e 4,7:1 no escuro.
- **Alcance:** a regra é do botão secundário do sistema inteiro, então ele muda em todas as telas, não só em Aventuras.

### 3. Abandonar visível

- [x] Botão no cartão em andamento e em cada linha de partida do detalhe, com confirmação; a aventura volta para Para jogar.
- O `POST /api/sagas/{id}/abandonar` de dentro da missão já existia, mas registra o abandono na Guilda (3 em 10 contratos
  derrubam uma letra). Como o pedido é "sem custo nem punição", nasceu o `POST /api/sagas/{id}/abandonar-da-lista`: usa o mesmo
  encerramento (vida cheia, mochila de volta para a ficha), não registra nada na Guilda e arquiva a corrida.
- **Mesas:** o botão usa o sair que já existia. Na sala de espera, o anfitrião fecha a sala.
- **Testes:** `tests/test_guilda_subir_cair.py` (três contratos descartados não derrubam o rank; aventura de outra conta e
  concluída são recusadas), `tests/js/banner-pintura.test.mjs` e o checador de telas.

### 4. Sem flash de conteúdo velho

- [x] A frio, a quente (recarregar) e na volta da partida: espera limpa e depois a lista final, sem troca visível.

**Causa encontrada: três, somadas. Não há service worker nem cópia da lista em localStorage.**

1. **A gravura antiga era o fundo de espera de toda pintura** (`static/banner.js`). É o "banner antigo" do relato: o cartão
   desenhava a gravura gerada, usada antes das pinturas, e a pintura entrava por cima quando baixava.
2. **A tela desenhava com dados pela metade** (`static/aventuras.js`). São seis respostas do servidor e cada uma redesenhava
   tudo: as contagens mudavam (12 → 15 no rank E) e cada redesenho refazia as imagens, repetindo a troca do item 1.
3. **A URL da pintura não tinha versão.** O servidor manda guardar por 1 dia e servir a cópia velha por mais 7 enquanto
   confere (`stale-while-revalidate`). Arte trocada, como a da Cripta, aparecia na versão antiga.

**Correção:** a gravura só entra quando não há pintura ou ela falhou; a tela espera as seis respostas do herói escolhido
("Abrindo as aventuras…") e desenha uma vez; cartão que não mudou é reaproveitado; a URL leva o hash do arquivo
(`versao`, em `app/banners.py`). Carga que falha também libera a tela, com o erro no aviso.

**Prova:** o checador atrasa a rede e grava a tela quadro a quadro. No código anterior (`7a937da`) ele fica vermelho nos
três tamanhos, com duas listas diferentes e a gravura à mostra; agora passa.

## Resultados

| Verificação | Resultado |
|---|---|
| Etapa "testes de tela" do CI | `checar-ci` 175, `duelo-ao-vivo` 15, `termo-a1` 30, `aventuras` 193, `herois-tecnicas` 35: todas verdes |
| Testes JS | 266 verdes |
| Testes Python (suíte inteira) | ver "Fechamento" abaixo: 3486 verdes, 22 pulados, 1 vermelho só por tempo (`test_carga`), verde ao rodar sozinho |
| Primeira tela | 225,0 KB (teto 240); CSS tardio 10,0 KB (teto 10) |
| Paleta | gravura.css 52 (teto 52), ux.css 18 (teto 18); um token sem uso saiu |
| `ruff check app` | limpo |
| Catraca | exit 0, sem mexer em `docs/catraca.json` |

Não rodados aqui: PostgreSQL 16, imagem Docker, Python 3.13 e cobertura. Ficam para o CI do PR.

## Fechamento (20/12, outra conta, depois da queda da conta 3 no limite de 5h)

Ponto de partida: o diff herdado que não foi commitado (`app/rotas_sagas.py` + `static/app.js`) renomeia a rota do
Abandonar da lista.

- **Causa da renomeação:** no `7a937da`/`b68071d` havia **duas** rotas `POST /api/sagas/{saga_id}/descartar` (a do
  Abandonar da lista e a de jogar fora item da mochila na missão). O FastAPI usa a primeira registrada, então o descartar
  item na missão caía no Abandonar. A rota do Abandonar virou `POST /api/sagas/{id}/abandonar-da-lista`
  (`abandonar_da_lista`) e o `descartarSaga` do `app.js` chama a nova.
- **Faltava na renomeação, corrigido aqui:** `tests/test_guilda_subir_cair.py` ainda chamava a rota antiga em 4 lugares
  (os dois testes do Abandonar da lista) e o adendo 3 deste documento ainda citava `/descartar`. Busca no repo inteiro
  (app/, static/, tests/, scripts/, docs/): o único `/api/sagas/{id}/descartar` que sobra é o da mochila
  (`_rota_descartar_na_missao`, coberto por `tests/test_inventario.py::test_usar_e_descartar_na_missao`), e o único
  chamador JS dele é o `acaoMissao("/descartar")` do inventário da missão.

| Verificação (rodada do fechamento) | Resultado |
|---|---|
| Testes do Abandonar e da mochila (`test_guilda_subir_cair`, `test_inventario`, `test_ux3_saguao`, `test_banners`, `test_fase41_aventuras`) | 62 verdes |
| Peso, paleta e design (`test_peso_do_front`, `test_paleta_fixa`, `test_design_d1`, `_d3`, `_jogo`) | 35 verdes |
| Primeira tela | 225,0 KB (teto 240); CSS tardio 9,98 KB (teto 10) |
| Testes JS (`node --test tests/js/*.test.mjs`) | 266 verdes |
| `checar-aventuras.mjs` (360, 412, 1366) | 193 OK, 0 falhas |
| `checar-ci.mjs` | 175 OK, 0 falhas |
| `checar-duelo-ao-vivo` / `checar-termo-a1` / `checar-herois-tecnicas` | 21 / 30 / 35 OK, todos com exit 0 |
| `ruff check app` | limpo |
| Catraca | exit 0 (complexidade: 55 funções acima de 12; mypy no motor: 0) |
| Suíte Python inteira (`pytest -n 3`, Python 3.12, SQLite) | 3486 verdes, 22 pulados, 1 vermelho: `test_carga::test_cem_jogadores_simultaneos` (p95 de 39,7 s contra teto de 30 s, com a máquina dividida com a suíte de outra sessão). Sozinho: verde em 33 s. É tempo de máquina, não regressão. |

Avisos que melhoraram e **não** foram travados neste PR (fica para o coordenador decidir):
- a catraca diz "1 item melhorou: rode `--gravar`";
- o `checar-ci` diz que o `color-contrast` já não aparece em herois, mochila, aventuras, duelos e mesa: dá para tirar
  esses itens de `docs/acessibilidade.json`. É efeito do adendo 2 (botão secundário com carmim).

Não rodados nesta rodada: PostgreSQL 16, imagem Docker, Python 3.13 e o portão de cobertura. Ficam para o CI do PR.

## Desvios e achados

- **48 testes Python estavam vermelhos no commit herdado** (`7a937da`): procuravam por texto funções que o redesenho tirou.
  Cada um foi reescrito para cobrar a mesma garantia no código novo; nenhum foi apagado. Os que mudaram de sentido, porque
  a regra mudou: filtro de rank virou navegação, linha única com "Ver todas" saiu, dificuldade saiu da tela.
- **Regressão achada por um deles e corrigida:** "Recomeçar" no fim de uma missão Implacável voltava como Normal.
- **Abandonar dentro da missão continua contando na Guilda.** Só o da lista é livre. Com isso dá para fugir da queda de rank
  abandonando pela lista: decisão do Erick se os dois devem ficar iguais.
- **Mesa ranqueada:** sair no meio segue tirando 1 Fragmento, regra da Liga. A confirmação avisa. Não mudei a regra.
- **A abandonada sai da lista.** Antes ficava em Em andamento com "Recomeçar"; agora o caminho é Para jogar › Iniciar.
  "Arquivar", das sem turnos, virou Abandonar.
- **Fora deste PR:**
  - os mapas usam `?v=1` fixo em `data/mapas/*.json`, com cache de um ano: mapa trocado não chega a quem já abriu;
  - a Cripta aparece no rank E, mas exige rank D: já está no plano da frente de re-ranqueamento;
  - os `-768.webp` da Cripta e do Labirinto são SVG com extensão trocada; o cartão baixa o `.svg` de ~120 KB;
  - `static/historias.js` ainda baixa na primeira tela, sem uso.

## Arquivos tocados (verificações e adendos)

- Servidor: `app/banners.py`, `app/rotas_sagas.py`
- Tela: `static/aventuras.js`, `app.js`, `banner.js`, `carrossel.js`, `grupo.js`, `index.html`, `styles.css`, `ux.css`
- Checador: `scripts/ux/checar-aventuras.mjs`
- Testes: `tests/js/banner-pintura.test.mjs` (novo), `tests/js/dom-minimo.mjs` e 25 arquivos `tests/test_*.py`

## Atualização com a main (20/12, fechamento)

A main avançou durante a frente (merges #308–#320). A branch foi atualizada por merge de verdade:
entrou tudo o que a main ganhou (mesa única, ficha com atributo efetivo, pista que não é marco, o
salvamento do #275 e o resto). Conflitos em dois arquivos, resolvidos assim:

- `static/ux.css`: o redesenho venceu na estrutura — nada de `#aventuras-historico` como painel
  separado nem do bloco `.aventuras-mais`, que o painel único substitui.
- `scripts/ux/checar-aventuras.mjs`: as conferências do #311 (Histórico no mesmo desenho de
  Em andamento; Livro dos Achados rolando até o fim) foram mantidas e adaptadas ao painel único;
  o teste `test_historico_ocupa_a_mesma_largura_de_em_andamento` agora cobra a lista única
  `#aventuras-lista` com a grade nova — a garantia é a mesma, na estrutura nova.
- A etapa `semSobreposicao` do #314 está no `checar-ci.mjs` fundido.
- O #319 (entrada sempre no saguão) mergeou depois dessa atualização e mexia em dois arquivos
  desta frente: a reconciliação manteve o boot dele (pousa no saguão, missão só reabre por toque),
  o `cartaoAventura` antigo e o `escolherSaga` órfão saíram do `app.js` (os cartões moram no painel
  novo), e o teste dele passou a cobrar o "Continuar" onde ele mora agora (`static/aventuras.js`).
  Os testes do #319 (`test_api.py` e `entrada-saguao.test.mjs`, conferidos da main) passam nesta
  árvore, e os checadores de tela foram rodados de novo depois da reconciliação: tudo verde.

## Decisões

- A visão "Todas" não existia no #307 (eram três). O brief conta quatro, então ela nasce aqui.
- Para jogar: tudo do rank que o herói escolhido ainda não concluiu. Todas: inclui o concluído.
- Em andamento e Histórico seguem valendo para todos os heróis da conta. O cartão é do conteúdo: duas partidas da mesma
  aventura (outro herói, ou uma mesa) são um cartão só, e o detalhe lista cada partida.
