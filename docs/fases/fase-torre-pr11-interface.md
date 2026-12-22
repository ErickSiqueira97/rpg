# Torre Infinita — PR 11: a interface (serviço, telas e painel público)

Documento vivo da frente (fonte da verdade do andamento). Branch `caju/torre-pr11-interface`, empilhada no head do
PR 10 (`774fa09`, com a pilha 01–10 inteira). Passo 11 do checklist do Astra (Missão 9). Commits locais, **sem push
e sem PR**: a publicação é da mesa. O checkpoint de cada etapa também fica em `ANDAMENTO.md` na raiz.

## Fontes

- Desenho aprovado (`desenho-torre-infinita.md`) e o GOAL (entrada no **menu inferior, canto esquerdo**, 19/12).
- Checklist do Astra, item 11 (`static/torre.js`/`torre.css`: andar/chefe, PV/PE reais, poções, marcos, votação,
  retomada, rankings, validado no celular).
- Ganchos nomeados nos RESUMOs 03–10 (lista abaixo).

## Ganchos dos PRs 03–10 que este PR fecha

| Gancho | De | Como fica aqui |
| --- | --- | --- |
| Abrir a subida grava `temporada_corrente(liga)` | PR 10, leitura 3 | O serviço lê a temporada da liga e grava o mesmo id |
| Equipamento travado no 1º andar; trocar entre abrir e o 1º andar | PR 04, item 6 | Abrir a subida já abre o andar 1 |
| Botão "Usar" de poção passa por `agir` | PR 04, item 8 | O botão manda o texto pela rota `agir` |
| Rota usa `torre_saida.*` (queda/recuo/conclusão) | PR 06 | Solo: derrota aplica `cair` na hora; recuo por `recuar` |
| `aplicar_quedas` depois de cada rodada com caídos | PR 08 | O serviço chama no fechamento da rodada |
| Linha "🕳️ O Poço chama" é ruído | PR 07/08 | Filtrada no serviço (nada é pago na Torre) |
| Restauração do Poço recusada | PR 08 | Segue recusada pelo motor; a tela mostra a recusa |
| Aventura própria da Torre no saguão | PR 07 | `torre-infinita` no catálogo de mesas, 2–8 |
| Travar `iniciar` de mesa com subida ativa | PR 07 | `GrupoService.iniciar` recusa (409) |
| Sala parada fecha (`SALA_INATIVA_SEGUNDOS`) | PR 07 | Régua da casa intacta; a subida não depende da sala |
| Botão de descanso do grupo chama `votar` | PR 09 | Rota `votar`; a tela mostra quem falta e o resultado |
| Rota do ranking no molde de `app/rankings.py` | PR 10 | `GET /api/torre/painel`, autenticada, `no-store` |
| Título «Vigia do 10º Andar» e troféu do 20 | PR 05 | Conquista derivada (`profiles.ACHIEVEMENTS`) |

## Plano (etapas com commit próprio)

1. **Serviço e rotas** — `app/torre_servico.py` (`TorreService`) + `app/rotas_torre.py`:
   - `GET /api/torre?personagem=` (estado: subida ativa, última saída, direitos, catálogo), `POST /api/torre/subir`
     (solo), `POST /api/torre/mesa/{mesa}/subir` (grupo), `POST /api/torre/subidas/{id}/{agir|seguir|descansar|
     votar|recuar}`, `GET /api/torre/painel`.
   - Testes do serviço/rotas: fluxo solo completo pela API (abrir → vencer → intervalo → descansar → recuar, recorde
     no quadro) e o do grupo até a votação.
2. **Solo na tela** — `static/torre-entrada.js` (sempre carregado, pequeno) + `static/torre.js`/`torre.css` (sob
   demanda), aba no menu inferior, canto esquerdo.
3. **Grupo** — aventura `torre-infinita` no saguão, trava do `iniciar`, a tela da mesa na Torre (ação por herói,
   votação).
4. **Painel público** — quadros Solo e Grupo, temporada e histórico, direitos (conquista derivada).
5. **Checador** — `scripts/ux/checar-torre.mjs` em 360×640, 412×892 e 1366×768.

## Andamento

- [x] Leitura dos RESUMOs 03–10, do desenho, do GOAL e do checklist.
- [ ] Etapa 1: serviço e rotas + testes.
- [ ] Etapa 2: solo na tela.
- [ ] Etapa 3: grupo.
- [ ] Etapa 4: painel.
- [ ] Etapa 5: checador nos 3 tamanhos.
- [ ] RESUMO.md.

## Divergências e leituras (nomeadas)

(preenchidas a cada etapa)
