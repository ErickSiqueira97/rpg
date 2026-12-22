# Família de checadores quebrados pelo portão do jogador novo

Fonte da verdade do andamento. Worktree `rpg-checadores-familia`, base `59c3473` (main). Irmã de
`caju/checador-combate` (não importada: esta frente é só os outros cinco).

## Como foi provado

Servidor local deste worktree, `DATABASE_PATH=../tmp-testes/fam/rpg-fam.sqlite RPG_LLM_FAKE=1 PORT=8797 CADASTRO_MAX_POR_IP=2000`
(no começo, `/tmp` e porta 8791; mudou pelo `ENOSPC` do tmpfs e porque a 8791 é de outra sessão),
Playwright 1.63.0 fora do repositório (o mesmo do CI). Cada checador original rodou sem mudança (o `checar-celular`
fixa a porta 8765 no código: rodou uma cópia com a porta trocada, nada mais).

## Vereditos crus (antes do conserto)

| Checador | Veredito | Onde quebra |
|---|---|---|
| `checar-celular` | quebrado (e falso verde) | 15 FALHA; e as telas "OK" com conta logada mediam o **diálogo do termo** aberto por cima de tudo (cadastro sem `termo: true`). Abas Saga/Campanha/Missão do herói não existem mais; "jogo" sem aventura (turnos 403 termo), "grupo-mesa" sem sala (portão de rank), "jogo-combate" sem Prova (portão), "tecnicas" com `goto` estourando 6 s. |
| `checar-campanha-rank` | quebrado | morre na linha 45: `GET /api/grupos` não traz mais `historias`; a aba Campanha (`#tela-tab-grupo`) virou parte de Aventuras (#306/#322); Prova pedida sem o Farol; sem termo. |
| `checar-caixas-vazias` | quebrado em silêncio | passa quase tudo, mas a semente da sala cai no portão (`409 rank_insuficiente`, Prova sem o Farol) e o saguão é **pulado com um "aviso"**, sem FALHA. Telas finais "não abriram" na corrida concorrente (espera fixa de 1,5 s): reavaliar sozinho. |
| `checar-prova-aviso` | quebrado | 1 FALHA e morre: `#hub-tab-missao` (aba Missão do herói) não existe mais; a faixa da Guilda saiu (#368); Prova sem o Farol; sem termo. |
| `checar-sobras` | quebrado | morre no primeiro passo: `#hub-tab-missao` não existe mais; Saga e Campanha também saíram. |

## Regra do conserto

- Entrada pelo caminho do jogador novo: cadastro com `termo: true` → herói → Farol → conclusão do Farol (padrão de
  `checar-aventuras.mjs`: `conclusoesXp` direto no banco do servidor local) → Prova quando o roteiro precisa.
- Toda semente conferida contra o servidor; semente que falha para o roteiro (não vira "aviso").
- Playwright pelo padrão da casa (`createRequire` + `NODE_PATH=/tmp/pw/node_modules`).
- Asserção nenhuma sai. Tela que não existe mais: a asserção é **repinada** para o lugar onde a mesma coisa mora hoje
  (com o PR que mudou o mundo citado no RESUMO) ou para a decisão que a substituiu.

## Passos

- [x] 1. Vereditos crus dos 5 (acima).
- [x] 2. `checar-caixas-vazias`: semente pelo Farol → Prova → rank E → sala, conferida; o pulo silencioso do saguão
  saiu; espera pelo saguão, pela aba e pela prova da tela em vez de 1,2–1,5 s fixos (a 2ª corrida antiga perdeu
  `rankings-poder` sob carga: espera fixa + `?.click()`). Com o saguão medido de novo apareceu `span.avatar-status`
  (bolinha de status do avatar, 12×12): entrou em `INTENCIONAIS` com o porquê. **Duas corridas seguidas: 968 OK / 0
  FALHA** (`76d6937`).
- [x] 3. `checar-celular`: 4 contas pelo caminho novo (termo no cadastro; Farol; dona da sala e conta do combate com
  Farol concluído e Prova); saga/grupo/missao repinados para Aventuras; falha se o termo cobre a tela; tela repinada
  precisa abrir. O `grupo` mede o "Abrir mesa" numa 2ª campanha de rank E (`grupo-provas-dos-novatos`): na de entrada a
  dona já tem sala e a janela mostra "Ir para a sala". **Duas corridas: 107 OK / 2 FALHA, idênticas.** As 2 FALHAs são
  defeito real do produto, revelado porque o saguão voltou a ser medido: `grupo-mesa` em 360×640 e 412×892 corta
  `span.saguao-estado` ("✓ Pronto · a…", "Convite pen…"; `static/ux.css:1855`, `nowrap` + reticências). Fica acusado
  (não se afrouxa); o conserto do CSS é outra frente.
- [x] 4. `checar-campanha-rank`: reescrito com o repin (ver o cabeçalho do arquivo). **Duas corridas seguidas: 74 OK /
  0 FALHA** (`f03f56e`).
- [x] 5. `checar-prova-aviso`: reescrito pelo caminho novo (A: Prova só com a abertura; B: Prova com um turno; C: herói
  novo) e repinado: "um botão da Prova por tela" → nenhum botão/aviso da Prova fora do cartão dela e a Prova num cartão só
  no rank E (#368/#379); CTA "Continuar missão"/"Preparar e iniciar" → `#prep-iniciar` da janela ("Continuar"/"Iniciar",
  #357); "Detalhes acima do CTA fixo" → corpo da janela acima do rodapé preso e CTA à vista sem rolar; "Enquanto isso" →
  cartão em Em andamento com os 7 títulos (título agora inteiro, sem corte). Achado no conserto: o `api()` que espalha o
  JSON num objeto zerava a contagem de `GET /api/sagas` (lista) e "Agora não não cria" passava por acaso; corrigido, e a
  contagem exige a lista. **Duas corridas: 70 OK / 0 FALHA** (a 2ª refeita em sequência: as do commit rodaram em
  paralelo).
- [x] 6. `checar-sobras`: reescrito pelo caminho novo e repinado para Aventuras (#306/#322/#357): entrada ≤ 2 telas com
  visões e ranks na 1ª tela; bloqueadas juntas no fim e com cadeado; o rank abre a lista inteira (sem "Ver mais",
  decisão de 20/12); a janela não repete o herói (#375); nenhum botão/aviso da Prova (#368/#379); o que fica fixo (a
  barra de navegação) não cobre "Detalhes"; Treino/Arena sem XP (c81a3a2); Campanha = visões de Aventuras + cartão no
  rank. Técnicas: o voltar foi **endurecido** (o original aceitava `null`; hoje é um voltar só e sempre com rótulo) e a
  grade normalizada para exatamente 15 técnicas, como a meta diz (o catálogo de hoje tem 29; com 29 a tela mede 2,01
  telas em 1440×900, informado no RESUMO). **Duas corridas: 81 OK / 0 FALHA** (a 2ª refeita em sequência, idem).
- [x] 7. Bateria final: os cinco em sequência, um servidor só — campanha-rank 74/0 (83 s), celular 107/2 (as 2 do saguão; 466 s),
  caixas-vazias 968/0 (976 s), prova-aviso 70/0 (77 s), sobras 81/0 (72 s). Mesmo placar de todas as corridas anteriores.
- [x] 8. `RESUMO.md` com a tabela, os placares, o defeito do saguão como achado para a mesa e a nota das Técnicas.
  Sem push e sem PR: a publicação é da mesa.
