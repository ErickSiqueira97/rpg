# Fase: sistema de eventos mínimo (piloto Grimdale, Natal)

Branch `caju/sistema-eventos`, base `main` `2a14344`. Pedido do Erick (desenho fechado em 20/12, frente aberta em
21/12): evento = portal sazonal no mapa da Guilda + chamada no topo + ranking próprio + recompensas próprias. Piloto:
**Grimdale** (Natal, 25/12). Esta fase entrega o **sistema mínimo**; a missão do Grimdale vem no PR empilhado
`caju/grimdale-missao` (`docs/fases/fase-grimdale-natal.md`).

## Checkpoint (fonte da verdade)

- [x] 0. Diagnóstico: onde o "mapa da Guilda" é montado e por onde o portal e a chamada entram (abaixo).
- [x] **Retomada pós-restart (21/12), diff herdado revisado.** A sessão anterior morreu com os passos 1–4 e os testes
  escritos mas não commitados. Revisão: tudo coerente com o desenho, FICA. Faltava/corrigido na retomada:
  (a) **`data/eventos/` estava ignorado pelo git** (`data/*` no `.gitignore`): o registro nunca chegaria ao CI nem ao
  servidor — exceção `!data/eventos/` + teste de guarda; (b) arquivo de evento inválido derrubaria `/api/topo` e
  `/api/aventuras` com 500 — agora fica de fora com erro no log (o teste do registro real ainda o pega no CI).
  Testes focados: 14/14 verdes.
- [x] 1. Registro de eventos orientado a dados (`data/eventos/*.json` → `app/eventos.py`), janela em horário de Brasília.
- [x] 2. Liga/desliga sem deploy: `RPG_EVENTOS` em `app/config.py` (variável de ambiente, sem commit).
- [x] 3. Portal no catálogo da Guilda (`/api/aventuras` → campo `evento`), só no ar; fora do ar o payload é idêntico.
- [x] 4. Chamada no topo (`/api/topo` → campo `evento`) + faixa plana no saguão e portal na tela de Aventuras.
- [x] 5. Testes (registro, janela, liga/desliga, portal só no ar, payload intacto) + vizinhança + JS + lint + catraca.
  `tests/test_eventos.py` 14/14; vizinhança (mapas, aventuras, saguão, topo, estáticos, missões geradas, UX) 254/254;
  `node --test tests/js` 285/285; `ruff check app` (0.16.9) exit 0; `scripts/catraca.py` exit 0.
- [x] 6. Telas 360×640, 412×892 e 1366×768 (portal e chamada visíveis, simétricos, sem caixa dentro de caixa).
  `scripts/ux/checar-evento.mjs` 34/34 OK: sem o campo nenhuma faixa; com o campo (injetado na resposta real, já que
  hoje está fora da janela) faixa inteira na 1ª tela, mesma coluna do saguão (16|16, 16|16, 23|23), sem borda nos 4
  lados nem ancestral em caixa, botão 44px que leva ao detalhe da missão em Aventuras.
- [x] 7. Corpo do PR (`pr-sistema-eventos-corpo.md`) + operação `merge-sistema-eventos` na fila. Push via SSH. **PR1 no checkpoint final; não abrir nem mergear (é da mesa/vigia).**

## 0. Diagnóstico

- **Não existe um mapa-múndi da Guilda no código.** `app/mapas.py` monta dois níveis: o mapa da **saga**
  (`mapa_da_saga`, atos como nós) e o da **missão** (`mapa_da_missao`, marcos). `POS_NO_MUNDO` só posiciona duas
  missões avulsas dentro do mapa da saga 1 e ninguém desenha isso como mapa-múndi. Nada em `static/` desenha um
  mundo com as missões como portais.
- **O que o jogador chama de "Guilda" hoje** é o painel Aventuras (`/api/aventuras`, `app/aventuras.py::catalogo`),
  aberto pela faixa "Ir à Guilda" do saguão (`static/app.js` → `aventuras.js::abrirGuilda`). Esse é o "lugar onde as
  missões moram" que o front já busca.
- **Topo**: `/api/topo` (`app/rotas_conta.py::topo_do_jogador`) já é buscado pelo front a cada volta à aba
  (`static/app.js::atualizarTopo` → `aplicarTopo`). Mecanismo existente: a chamada cabe aqui sem sistema novo.

**Decisão (divergência do plano, nomeada no PR):** o portal entra como **nó de mapa no mesmo contrato de
`docs/mapas/MAPA-SCHEMA.md`** (`app/mapas.py::portal_do_evento`, `tipo: "portal"`, ação `abrirMissao`), servido
dentro do catálogo da Guilda (`/api/aventuras`, campo `evento`). Quando o mapa-múndi da Guilda existir, ele consome o
mesmo nó sem mudar o servidor. Até lá, o portal aparece na tela de Aventuras como uma faixa plana acima das visões.
Fora do ar, `/api/aventuras` e `/api/topo` saem **byte a byte iguais** aos de hoje (teste de guarda).

## Contrato do evento

`data/eventos/<id>.json`:

```json
{
  "id": "grimdale-natal",
  "titulo": "Grimdale",
  "chamada": "Participe do evento de Natal",
  "inicio": "2026-12-24",
  "fim": "2027-01-06",
  "missoes": ["<id da missão>"],
  "portal": {"titulo": "...", "subtitulo": "..."}
}
```

- `inicio` e `fim` são **dias inclusivos em horário de Brasília** (de 00:00 do início a 23:59:59 do fim).
- `missoes`: ids do catálogo (`app/missions.CATALOG`). **A missão não declara o evento: o registro lista a missão.**
  Missão que não existe no catálogo não vira portal (o evento pode estar registrado antes da missão chegar).
- A missão continua jogável fora do evento (fase beta): o portal é destaque sazonal, não trava de acesso.
- No ar = **ligado** (id em `RPG_EVENTOS`) **E** agora dentro da janela **E** ao menos uma missão no catálogo.

## Como o Erick liga e desliga (sem deploy)

1. Easypanel → serviço do jogo → **Environment** → `RPG_EVENTOS=grimdale-natal` → salvar e **reiniciar** o serviço.
   Desligar: apagar a variável (ou deixá-la vazia) e reiniciar. Nenhum commit, nenhum deploy de código.
2. Mudar a janela sem deploy: `RPG_EVENTOS=grimdale-natal@2026-12-25..2027-01-10` (início..fim, inclusivos, Brasília).
   Sem o `@`, vale a janela do arquivo.
3. Vários eventos: separar por vírgula (`RPG_EVENTOS=grimdale-natal,outro`).

## Próximos passos desenhados (fora desta frente)

- **Ranking do evento**: falta o registro de conclusões por evento (tabela/linha `evento_conclusoes(evento_id,
  personagem_id, missao_id, quando, pontos)` gravada pelo motor na conclusão de uma missão listada pelo evento
  enquanto ele está no ar) e um recorte novo em `app/liga.py`/rankings lendo só essa tabela. Nada disso existe hoje.
- **Recompensa própria do evento** fora da missão (moldura/título do evento por participação): depende do registro acima.
- **Mapa-múndi da Guilda**: quando existir, consome `evento.portal` (nó no contrato do mapa) direto.
