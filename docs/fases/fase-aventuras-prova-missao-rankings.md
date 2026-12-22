# Aventuras sem os botões: a Prova vira missão no rank E e o Recruta vai pros Rankings

Origem: decisão do Erick de 21/12/2026, 22:04, por opção tocada no chat: **"Tirar os botões: a Prova vira
missão no rank E e o Recruta vai pros Rankings"**. Ele jogava e viu no topo de Aventuras o cartão que o #368
pôs lá ("Sem rank · a Prova abre os contratos", "Fazer a Prova", "Recruta da Guilda II · 1/2",
"Pedir reavaliação") — e mandou tirar os botões.

Branch `caju/aventuras-prova-missao-rankings`, base `main` em `39f1dee` (pós-#368).

## Passos

- [x] 1. Doc da fase
- [x] 2. Cartão inteiro fora do topo de Aventuras (HTML, JS, CSS órfão); Aventuras abre direto nas abas e nos ranks
- [x] 3. A Prova como missão no rank E (conferir o caminho existente: ela já entra em `/api/missoes` no rank E,
      sugerida e liberada pro herói sem rank que descobriu a Guilda; o portão não muda)
- [x] 4. Recruta e "Pedir reavaliação" na aba Rankings (progresso da liga em Minha posição; bloco da Guilda com
      o botão, via pontes do app.js)
- [x] 4b. Item novo do Erick (21/12 22:15): o "Buscar pelo nome" só aparece dentro de um rank aberto — na vista
      dos cartões de rank o campo some (não há lista pra filtrar); com o rank aberto, filtra só a lista dele;
      ao voltar pros ranks, some de novo
- [x] 5. Guardas (pytest e checadores de tela) atualizados para a nova realidade
- [x] 6. Verificação local: pytest focado + vizinhança, JS, ruff, catraca, telas nas 3 resoluções
- [ ] 7. Push, PR pronto, op de merge na fila

## O que sai, o que entra, onde

| Peça do cartão (#368) | Destino nesta fase |
| --- | --- |
| Status "Sem rank · a Prova abre os contratos" | sai de Aventuras; a situação da Guilda do herói aparece no bloco da Guilda em Rankings ("Sem rank · a Prova abre os contratos" / "Rank X") |
| "Fazer a Prova" (botão) | **some o botão**: a Prova é o cartão de missão "A Prova da Guilda" na lista do rank E, pelo caminho de missão de sempre (`abrirGuilda`/detalhe/Iniciar já existentes). Sem etiqueta especial no cartão — régua do Erick: nenhuma diferença entre missões |
| "Recruta da Guilda II · x/y" (pílula) | aba Rankings: Minha posição passa a mostrar `posicaoNome · fragmentos/fragmentosPorDivisao Fragmentos` (o carrossel da liga já mostra os pips; a pílula de Aventuras e o polling dela em `rankings-entrada.js` saem) |
| "Pedir reavaliação" | aba Rankings, no bloco da Guilda, com o mesmo POST de sempre (`/api/personagens/{id}/guilda/reavaliar`, via `window.rpgPedirReavaliacao`); aparece só quando a Balança permite (`reavaliacaoDisponivel`) |

## O portão do jogador novo NÃO muda

Nenhuma lógica de gate nova nem mexida: `app/guilda.py` e `_roteiros_e_sugerida` ficam intocados.
Fatos conferidos no código da base:

- Pré-Farol: `/api/missoes` traz o Farol como sugerida e **a Prova nem aparece** (o herói ainda não descobriu
  a Guilda) — comportamento provado em `tests/test_guilda_prova.py` e no `checar-aventuras` ("só o Farol abre
  e a Prova não aparece"). Mostrar a Prova trancada antes da descoberta estragaria a descoberta e mudaria o
  portão; fora do escopo.
- Pós-Farol, sem rank: a Prova já é o primeiro item de `/api/missoes`, com `rank` **E**
  (`rank_de_roteiro` pelo nível sugerido 1), `sugerida: true` e `liberada: true` pelo `roteiro_id` — ou seja,
  ela já renderiza como cartão normal na lista do rank E, com "Comece por aqui." (a linha da sugerida, igual
  à do Farol antes dela). O que faltava era só tirar o botão que duplicava esse caminho.
- Com rank: a Prova não entra na lista (já feita; a rota responde 409 `prova_feita`) — sem mudança.

`irAGuilda()`/`abrirGuilda()` continuam: são o caminho do cartão "Ir à Prova" das campanhas
(`window.rpgIrAGuilda`) e abrem o detalhe da missão sugerida — agora, a própria missão do rank E.

## Pontes novas (padrão da casa: `window.rpg*`)

- `window.rpgGuildaDoHeroi()` → `cidadeData.guilda` do herói escolhido (`{rank, semRank, rotulo,
  reavaliacaoDisponivel}`) ou `null` sem herói.
- `window.rpgPedirReavaliacao(botao)` → a mesma `pedirReavaliacao` de sempre (que já recarrega a cidade);
  o botão de Rankings se desabilita durante o pedido e o bloco se redesenha ao fim.

`rankings.js` (módulo preguiçoso) lê as pontes ao montar o bloco da Guilda; sem ponte (app.js fora), o bloco
não nasce — nada quebra.

## Placar

- **Pytest focado + vizinhança: 144 verdes** — `test_aventuras_prova_missao` (novo), `test_design_d1`,
  `test_guilda_quadro`, `test_prova_um_aviso`, `test_portao_jogador_novo`, `test_guilda_prova` (o portão,
  ponta a ponta), `test_ajustes_turno_v98`, `test_fase41_aventuras`, `test_cota_estaticos`,
  `test_rankings_api`, `test_guilda_rank`, `test_guilda_subir_cair`, `test_guilda_jornada`.
  JS: `tests/js/rankings.test.mjs` verde. `ruff` limpo; `scripts/catraca.py` sai 0 (mypy 0 erros).
- **`scripts/ux/checar-rankings.mjs`: 177 OK, 0 falhas** (360×640, 412×892, 1280×800, claro e escuro) —
  Recruta em Minha posição, bloco da Guilda, e a reavaliação de ponta a ponta (E → D, botão some).
  Duas correções **pré-existentes** no checador, provadas contra a base `39f1dee`: os cadastros da
  semente não passavam `termo: true` (a conta caía na tela do termo e o lobby ficava escondido) e a
  espera era "7 abas do lobby" quando o lobby tem 5 desde antes desta frente.
- **`scripts/ux/checar-aventuras.mjs`: 318 OK**; as asserções novas desta frente passam nos 3 tamanhos
  (sem o cartão dos botões; busca fora da vista dos ranks, dentro do rank aberto filtrando, some ao
  voltar; cadeado intacto). Restaram 18 falhas **só na seção "rede lenta"** (amostragem de quadros com
  a rede atrasada de propósito: "0 listas observadas") — a máquina estava com load ~3 em 1,5 CPU com
  várias frentes rodando; na 1ª corrida a mesma seção passou e quem falhou foi outra seção de tempo
  (abandonar), que passou na 2ª. Assinatura de ambiente, não do diff (o caminho de desenho da lista
  não mudou); o CI roda este checador em runner próprio e é o portão que vale.
