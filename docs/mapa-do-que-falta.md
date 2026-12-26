# Mapa do que ainda falta no universo — para o Claude usar como direcionamento

O Claude deve ler este arquivo no início de cada fase nova, antes de propor conteúdo, e atualizá-lo no mesmo PR em que entregar algo — marcando o item como feito e apontando o PR.

Última atualização: 2026-12-10, com base no `main` até o PR #127 (`4de44e9`). As contagens abaixo vêm dos registros do código (`SAGAS`, `HISTORIAS`, `CATALOG`, `app/rotina.py`, `app/bestiario.py`) e do `docs/referencias/mapeamento.json`.

## O que já existe (não recriar, não duplicar)

- **278 obras** em `docs/referencias/obras.json` (122 animes, 78 filmes, 71 jogos, 7 séries de livros), mais 25 obras de curadoria citadas nos arcos. Triagem no `mapeamento.json`: 98 já têm arco, 102 rendem arco, 29 duplicatas, 70 só tropo e 4 fora (aposta, cassino ou só monetização).
- **75 arcos** em `docs/referencias/arcos-*.json` (38 de anime, 19 de livros/filmes, 18 de jogos). Pela leitura dos comentários dos roteiros: **69 viraram conteúdo jogável**, 2 foram usados só em parte (um item, uma fonte, um nome), 3 nunca foram usados e 1 é ideia de sistema. O status de cada um está no `docs/referencias/mapeamento.json`.
- **Mapeamento das referências** (`docs/referencias/mapeamento.json`, Fase 1): os 75 arcos, as obras triadas, 15 peças planejadas com universo, personagens, itens e criaturas, e a distribuição por rank "hoje x alvo". O motor não lê esse arquivo.
- **15 sagas** de 6 atos: A Cicatriz do Multiverso, A Colmeia de Bronze, A Cidade Sem Retrato, O Cerco de Urdume, A Coroa de Ferrugem, O Herdeiro da Areia Lenta, As Seis Eras de Véspera, O Avesso da Costura, As Fendas do Chamado (PR #132), Os Herdeiros do Inverno Parado (PR #136) e, no plano de 15/12, Os Quatro Mestres Antes do Ocaso (PR #234), A Companhia que Bebe a Terra (PR #235), O Dia em que Véspera Caiu (PR #236), O Pacto das Lanternas Acesas (PR #238) e A Legião que Ninguém Conta (PR #239).
- **20 campanhas em grupo** (44 noites): O naufrágio do Corvo-Marinho, A Grande Contenção, O Leilão da Casa Ponteiro, A Caçada do Cervo de Vidro, O Cerco do Bastião Cinzento, O Resgate da Ré, A Escadaria das Doze Horas, A Caravana do Sono Lento, A Feira que Virou Pedra, A Serpe Debaixo da Prata, O Viveiro que Apagou o Vale, As Seis Lentes do Rasgo, As Provas dos Novatos (PR #133), O Festival das Academias (PR #137) e, no plano de 15/12, A Torre das Cartas Vivas, A Semente que Cobra, Os Salões do Avesso de Alguém, As Horas Vazias do Areal, A Rachadura na Bigorna de Mundos e A Fiandeira Atrás das Linhas.
- **22 missões solo** (as 2 iniciais, 3 da Fase C6, 3 travessias, 5 da Fase C10 e 9 dos ranks A e S do plano de 15/12) e **14 contratos da Guilda**.
- **120 contratos de rotina** (4 modelos × 5 lugares × 6 ranks) e a Prova da Guilda.
- **Bestiário com 210 entradas**: 190 criaturas montadas a partir dos roteiros (eram 32 no PR #78) e 20 espécies comuns da rotina (PR #130).
- **Poderes no motor:** 14 fontes de poder, 17 habilidades, as técnicas e magias dos círculos 0 a 5, os 12 itens arquetípicos e as armas do SRD 5.2 com maestria (`docs/poderes.md`).
- **Criação livre completa** (PRs #52–#55): poderes editáveis, arma inicial por classe, arquétipos Olhos do Limiar e Quebra-Encanto, anti-magia no motor, tela de celular corrigida.
- **Combate polido** (PR #50): ação, bônus, reação, cobertura, concentração e Inspiração Heroica.
- **Marcos de classe** nos níveis 3, 5, 7, 9, 11, 14 e 20 (`app/marcos_classe.py`).
- **Guilda do Arremate** (PR #58 em diante): rank de E a S, Pontos de Aferição, travas por nível (D 3, C 5, B 8, A 11, S 17) e por feitos, tela e Prova.
- **Pastor de Sombras** (PR #126) e **Chamado do Poço com o traço Sistema** (PR #127), do pronto Ascendente Solitário.

### Conteúdo por tipo e rank (hoje x alvo)

Alvo proporcional aos níveis que cada rank cobre (E 1–2, D 3–4, C 5–7, B 8–10, A 11–16, S 17–20); a regra e o planejado estão em `distribuicao` no `mapeamento.json`. O S+ só vale se a Ascensão for aprovada.

| Tipo | E | D | C | B | A | S | S+ |
|---|---|---|---|---|---|---|---|
| Saga | 3 / 3 | 1 / 1 | 2 / 2 | 2 / 2 | 4 / 4 | 3 / 3 | 0 / 1 |
| Campanha em grupo | 2 / 2 | 3 / 3 | 3 / 3 | 3 / 3 | 5 / 5 | 4 / 4 | 0 / 1 |
| Missão solo | 4 / 4 | 2 / 2 | 3 / 3 | 3 / 3 | 7 / 7 | 4 / 4 | 0 / 2 |
| Contrato da Guilda | 2 / 2 | 2 / 2 | 2 / 3 | 4 / 4 | 3 / 6 | 1 / 4 | 0 / 2 |

(hoje / alvo; A Cicatriz não tem rank mínimo no código e conta como E. O sinal do farol tem rank mínimo E desde o portão do jogador novo, PR1.)

## O que ainda falta — lista fechada

### 1. Conteúdo para chegar ao nível 20 e ao rank S (plano de progressão aprovado)
- [x] XP e Runas pelo rank da missão, com freio de nível (25%) e de repetição (50%, depois 10%), em `app/progressao.py` — PR #62.
- [x] 5 sagas novas, puxando os fios que a Saga 1 deixou (até o "A." do plano) — PRs #81 a #85.
  - [x] Saga 4 "O Cerco de Urdume" (rank C, níveis 5 a 8) — PR #81.
  - [x] Saga 5 "A Coroa de Ferrugem" (rank B, níveis 8 a 11) — PR #82.
  - [x] Saga 6 "O Herdeiro da Areia Lenta" (rank A, níveis 11 a 14) — PR #83.
  - [x] Saga 7 "As Seis Eras de Véspera" (rank A, níveis 14 a 17) — PR #84.
  - [x] Saga 8 "O Avesso da Costura" (rank S, níveis 17 a 20; fecha o arco do "A.") — PR #85.
- [x] 3 campanhas em grupo novas — PRs #86 a #88.
  - [x] "O Leilão da Casa Ponteiro" (rank C, nível 6, 2 noites) — PR #86.
  - [x] "A Caçada do Cervo de Vidro" (rank B, nível 9, 2 noites) — PR #87.
  - [x] "O Cerco do Bastião Cinzento" (rank A, nível 13, 3 noites) — PR #88.
- [x] 14 contratos novos da Guilda, além dos contratos de rotina: 9 no PR #65 (de E até A) e 5 no PR #79 (2 B, 2 A e 1 S). O rank S ficou alcançável.
- [x] Contratos de rotina: 120 contratos (4 modelos × 5 lugares × 6 ranks) em `app/rotina.py`, 3 por dia no quadro de cada herói, meio XP e meias Runas, só os 3 primeiros do dia pagam, sem contar para o rank — PR #64.
- [x] Técnicas dos círculos altos: 3, 4 e 5 em cada Via e na Energia (30 técnicas; o teto do jogo é o círculo 5, não o 9) — PR #67.
- [x] Marcos de classe nos níveis 5 e 9 (30 marcos, efeito aplicado pelo motor) — PR #69.
- [x] Marcos de classe nos níveis 11, 14 e 20 (45 marcos, efeito aplicado pelo motor) — PR #80.
- [ ] Balanceamento final das classes (plano em 3 fases: régua pelo motor, arena justa, ajuste fino).
  - [x] Fase 1: régua pelo motor das missões, `scripts/balanceamento_motor.py`, no resumo do CI só como aviso; leitura em `docs/balanceamento-motor.md` — PR #181.
  - [x] Fase 2: arena e Professor com o golpe principal de cada classe (técnica, fúria, golpe oculto e marcos), base da catraca gravada de novo e régua do motor entrando em fúria e se escondendo — PR #182.
  - [x] Fase 3: ajuste fino (atributo sem Via, Olho na Brecha, Golpe Temperado, marcos do nível 9 do Espadachim e do Furioso, Fúria pelo SRD) — PR #183.
  - [x] Fase 4: todas as classes na faixa (dano das técnicas por círculo, truques que crescem, Proteção Arcana, Rajada de Golpes, Olho na Brecha inteiro no 5, Fúria sem bônus de dano, Golpe Temperado maior e marcos refeitos) — PR #184.

### 2. Fases do prompt de Referências que ainda não viraram código
- [x] Fase 2: 3 missões solo novas e 2 campanhas em grupo novas, distintas das Fases C2, C4 e C5 — PR #89.
  - Missões solo: "A urna da velha companhia" (D), "A família de Rufino Arado" (C) e "A hora que se repete" (B), em `app/missoes_c6.py`.
  - Campanhas em grupo: "O Resgate da Ré" (D, 2 noites) e "A Escadaria das Doze Horas" (S, 2 noites), em `app/grupo_c6.py`.
- [x] Fase 3: itens para preencher armadura, acessório, material e livro, mais 6 habilidades e 6 poderes/spells novos — PR #90.
  - Armaduras: acolchoada, brunea, cota de anéis e talas (SRD 5.2). Acessórios: 6, um efeito cada. Materiais: 6, pagam a Forja do Preço. Livros: os 6 pergaminhos das magias novas.
  - Habilidades: Esquiva por Instinto, Segundo Fôlego, Teimosia do Vivo, Faro de Rastro, Golpe no Fôlego, Mira Paciente.
  - Magias: Clarão do Lume, Badalada, Canção de Ninar, Sopro de Peste, Voz Doce, Sede do Avesso. Amedrontado, atordoado, cego, enfeitiçado e incapacitado ganham o efeito do SRD.
- [x] Fase 4: dados, tabuleiros e animações do motor (maestrias de arma, dados de vida, terreno, cobertura e luz como regras) — PR #92.

### 3. Pendências mapeadas nas fichas por obra
- [x] **Dom da Forma** (One Piece) — PR #91. Fonte `dom_forma`: forma elástica, de brasa ou de areia (resistência e vantagem numa perícia); molhado o Dom dorme e na água funda o herói afunda. Vem da travessia "O fruto que não apodrece".
- [x] **Marca de Ambição** (One Piece) — PR #91. Fonte `ambicao`: Vontade = proficiência por descanso longo; Ambição de Ver, de Ferro e de Coroa (nível 9+). Vem da travessia "O imediato partido" e da Capitã Benedita (instrutora).
- [x] **Navio/viagem como sistema** (O Corvo-Marinho como navio: tempo de viagem, encontros no caminho, tripulação como NPCs) — PR #91. `app/engine/viagem.py`: dias de rota, encontros sorteados pelo motor, tripulação de 4 NPCs que ajuda uma vez cada, chegada marcada só pelo motor. Fora da campanha: 3 travessias solo (E, C e B) em `app/travessias.py`.
- [x] **Anti-magia** — FEITO no PR #54 (`app/engine/antimagia.py`, Quebra-Encanto, Corte que Desfaz). Não recriar.
- [x] **Montante (arma de duas mãos)** — PR #91. Espada grande do SRD 5.2 (2d6 cortante, duas mãos, pesada), 50 Runas, opção de arma inicial do Furioso e da Sentinela. O motor passou a rolar mais de um dado por arma (`qtdDados`).

### 4. Guilda do Arremate e rank (Fase 0 aprovada, motor do rank no `main` pelo PR #58)
- [x] Fase 0: inventário, nome da Guilda, cronologia e tabela de rank aprovados.
- [x] Fase 1: motor do rank (E, D, C, B, A, S; teto inicial B; A só após missões B; S só após missões A e chefe A) — PR #58.
- [x] Fase 2: quadro de missões por rank (`rank_minimo` em toda missão) — PR #60.
- [x] Fase 3: a Prova da Guilda como primeira missão — PR #63.
- [x] Fase 2b: 9 contratos da Guilda (2 E, 2 D, 2 C, 2 B, 1 A; nenhum S ainda) — PR #65.
- [x] Fase 4: subir e cair de rank (reavaliação no balcão, queda por derrotas, abandonos e inatividade, histórico) — PR #71.
- [x] Fase 5: balanceamento e playtest de E até A (jornada pela API, nenhum número mudou, bug da Prova corrigido; ver docs/guilda-balanceamento.md) — PR #72.
- [x] Amarrar rank a faixa de nível: travas D 3, C 5, B 8, A 11, S 17 (faixas do SRD 5.2) — PR #58.

### 5. Carrossel de missões, campanhas e sagas (Fases 1 a 3 nos PRs #61, #66 e #68; Fase 4 no #70)
- [x] Fase 0: inventário de onde vivem as 3 listas e desenho do cartão aprovado (plano aprovado em 07/12; regras em docs/ux/carrossel.md, PR #61).
- [x] Fase 1: carrossel de sagas (PR #61).
- [x] Fase 2: carrossel de missões e contratos (PR #66).
- [x] Fase 3: carrossel de campanhas em grupo (PR #68).
- [x] Fase 4: polimento e playtest em 360×640 e 412×892 (playtest local no PR #70; staging aprovado em 08/12 nas duas telas: Jogar, Em andamento, Missão salva e Continuar).

### 5b. Design: simetria no desktop e no celular (plano completo de 08/12, Parte A)
- [x] Fase D1: sistema de design (9 regras em `docs/ux/sistema-de-design.md`), sugestões da cena inteiras no celular, cada missão com o próprio objetivo na preparação, bloqueio único (saga, ato ou missão bloqueada nunca mostra Jogar, nem no mapa) e a faixa "Guilda do Arremate" a 1 toque do lobby — PR #74.
- [x] Fase D2: simetria do lobby, hub, Mochila e criação livre — PR #75:
  - topo e barra de cima no padrão único, "Novo personagem" inteiro;
  - Mochila com caixas iguais;
  - criação com etapas 1–5, descrições inteiras e a raça e a classe do arquétipo à vista.
  - Gravura de raça para o outro corpo: 6 de 18 entraram na D4 (PR #77): Humano, Marcado Abissal, Meio-Gigante, Miúdo, Noturno e Sangue de Dragão. Sem a gravura, o retrato cai no estudo neutro.
  - As outras 12 (Estelar, Feral, Licantropo, Longevo, Oni, Pequenino, Receptáculo, Rochoso, Sangue de Colosso, Espírito Amaldiçoado, Iluminado e Morto Andante) foram refeitas no PR #134, com os traços de cada raça escritos no pedido da edição (`TRACOS` em `scripts/arte/racas_d4.py`). Agora as 17 raças com corpo têm as duas gravuras.
- [x] Fase D3: simetria de Saga, Aventuras, Campanha, missão, mapa, Duelos, Amigos e Perfil — PR #76:
  - Aventuras virou carrossel, e as setas saíram de cima dos cartões;
  - atos em algarismos arábicos;
  - na missão, o dado fica à vista do lance ao fim;
  - o mapa em pé ocupa a altura da tela.
- [x] Fase D4: imagem própria para cada missão da Guilda, sem repetir arquivo — PR #77:
  - a Prova e os 9 contratos têm pintura própria;
  - as rotinas têm uma pintura por tipo e mundo (20), a mesma para todos os ranks;
  - `scripts/ux/checar-d4.mjs` confere 360×640, 412×892 e desktop.
  - Pinturas das Fases C2 a C10 (contratos, sagas, campanhas em grupo, travessias e missões solo): 77 de 82 entraram no PR #109; as 5 que faltavam (atos 2 a 6 de O Avesso da Costura) e 7 refeitas, com o pedido ajustado onde o modelo pintava letreiro ou imagem clara demais, entraram no PR #134. Todas as 82 estão prontas.
- [x] Cartão 200 · F1 (varredura da Loja, cartão 272): a Loja ocupa a tela cheia. No celular, busca, filtros e grade começam no mesmo recuo do título e das abas (antes 16 px a mais); em missão e duelo, no computador, a Loja deixa a caixa de 1056×704 e cobre a tela — branch `caju/cartao200-f1-loja-tela-cheia` (trocar pelo número do PR ao abrir).
- [x] Cartão 200 · F2 (varredura da Loja, cartão 272): textos da Loja com concordância de verdade. "Falta 1 Runa" / "Faltam 2 Runas" no botão de compra da Loja e nas aulas das Técnicas; a contagem da grade numa frase só ("214 de 271 itens servem para a sua classe."); "+600 Runas (rank S)" com a unidade — PR #625.
- [x] Cartão 200 · F4 (varredura da Loja, cartão 272): grade de Runas alinhada e plana. Cartões da mesma linha com a mesma altura e o preço no pé; cartão, selo de conjunto e detalhe sem caixa dentro de caixa (regra 10); busca na medida de um nome; tipos de equipamento todos à vista no computador — PR #626.

### 5d. Auditoria de UX de 09/12 (UX5): seis PRs, nesta ordem
- [x] UX5-01: bloqueio único na Campanha, status sem vazar entre telas, Saga e Aventuras vazias com caminho, Loja sem "Comprar" ativo sem saldo e o Pro sem "turnos sem teto" — PR #98.
- [x] UX5-02: redundâncias e navegação (atalhos, Treino, CTA único da missão, menu do avatar, sino, card de retomada, folha do jogo, duelo, Loja, Campanha, títulos) — PR #99.
- [x] UX5-03: ícones, contadores redondos, aba ativa em pílula, avatares e um só botão de fechar — PR #100.
- [x] UX5-04: listagens em grade, carrossel e seletor (Perfil, Bestiário, Técnicas, Duelos, Campanha, saguão, Loja, Ficha) — PR #102.
- [x] UX5-05: layout do desktop e espaços (HUD compacto, grade a partir de 1024 px, tela do Herói, login em 2 colunas) — PR #108.
- [x] UX5-06: botões e visual de jogo (botões do sistema, primário com relevo, cores de rank, abas em pílula, microanimação) — PR #110.

### 5e. Reteste de 10/12: pendências (um PR por prompt)
- [x] 01: HUD sem chips sobrepostos no celular (só o nome do herói cede espaço; até 336 px os turnos vão para o menu do avatar; um HUD só no lobby, no saguão e na aventura) — PR #111.
- [x] 02: campo de texto e Agir sempre inteiros na tela do celular, também em combate e com o teclado aberto (Gustavo #1) — PR #112.
- [x] 03: trava de rank da Campanha pelo resumo da Guilda que o servidor manda em cada herói; aviso único "Faça a Prova"; herói antigo documentado — PR #113.
- [x] 04: Missão no computador (uma linha, chips de rank, bloqueadas recolhidas) e sobras (preparação sem repetição, Treinar/Arena, Campanha com seletor e uma linha, Saga com "Enquanto isso", nome abre o herói, voltar das Técnicas, mão numa linha) — PR #114.

### 5f. Reteste do ajuste de 10/12 (main 8ebd844)
- [x] 01: Técnicas no computador com a coluna dos heróis ao lado (como Mochila e Missão), cartão do herói inteiro e menos de 2 telas com 15 técnicas; no celular, uma seta de voltar só — PR #115.
- [x] 02: Prova da Guilda com um aviso só por tela (o "Fazer a Prova" da faixa da Guilda; a aba Missão só remete a ele e o "Próximo passo" sai no computador), "Detalhes" acima do CTA fixo no celular, "Continuar: …" em 1 linha e "Continuar missão" quando a mesma missão já começou (mesmo só com a abertura) — PR #116.

### 5g. Reteste do staging e53992b (10/12)
- [x] 01: Saga no celular: "Continuar aventura" sempre dentro do "Enquanto isso" (o título vai numa linha pequena com reticências; vazava a partir de 24 letras em 360 px) — PR #117.
- [x] 02: Duelos no computador em 3 colunas (Desafiar, Ranqueada, Treino) sem vão, até 1,15 tela em 1440 e 1920; Treinar e Arena lado a lado também no celular, com a diferença numa linha curta ("Arena não dá XP") e o texto inteiro no "?" — PR #118. Desde o plano de 15/12, nenhum dos dois dá XP ("Nenhum dá XP"): só simulam a luta para balancear a ficha — PR #267.
- [x] 03: "Seus heróis" com o mesmo tamanho e a mesma altura nas abas Mochila, Técnicas e Missão no computador (era 46 px, 24 px e 46 px), pelo token `--fs-titulo-secao` (1,45rem) — PR #119.
- [x] 04: Missão: no celular o aviso da Prova fica a 21 px do "Fazer a Prova" (eram ~59); no computador o CTA fixo reserva a própria altura na rolagem e não cobre mais os "Detalhes"; "Preparar e iniciar" confirma ("Começar agora? Isso gasta 1 turno com IA"), "Continuar missão" não — PR #120; a confirmação vale toda vez que a missão ainda não tem aventura, e os 7 títulos da Saga entraram no script de sobras — PR #121.

### 5h. Reteste do staging 14c5fb7 (10/12) · polimentos opcionais
- [x] Saga no celular: o herói vem primeiro na linha pequena do "Continuar aventura" ("Taro · A Cicatriz do…"), e as reticências não o escondem mais; Duelos no computador com cada cartão na altura do próprio conteúdo ("Desafiar" tinha ~45% vazio); a confirmação de "Preparar e iniciar" diz quantos turnos restam hoje ("Restam 37 de 40 turnos hoje") — PR #122.
- [x] Concordância da confirmação: "Resta 1 de 40 turno hoje." com 1, "Restam N de 40 turnos hoje." com 2+ e "Não restam turnos hoje (0 de 40)." com 0; sem limite, nada (reteste do staging 3ea285e) — PR #123.

### 5i. Feedback do Gustavo (10/12): um PR por prompt, nesta ordem
- [x] 02: fim de missão sem palavra mágica (Gustavo #3). Fase de desfecho no motor; qualquer verbo de decisão fecha quando só falta a decisão final; saídas em chips com aviso fixo; "Encerrar a missão agora" a partir do 3º turno parado (sem IA, sem turno do dia, XP normal); recusa do encerramento vira recado ao narrador; marco narrativo citado numa ação sem teste ganha o teste da perícia — PR #124.
- [x] 03: pontos de interesse e rumo (Gustavo #2). Pontos declarados no roteiro ou derivados das pistas dos NPCs (oculto/visto/achado, com equivalentes); narrador focado nos pendentes, com aceno na ficção depois de 3 turnos parados; "Pedir um rumo" grátis (sem IA, sem turno, 1 a cada 3 turnos); Diário com "Pistas achadas" e "Em aberto"; pontos vistos no mapa — PR #125.
- [x] 04: sombras do Ascendente Solitário, refeito para o Pastor de Sombras (Gustavo #4a). Erguer a sombra de inimigo derrotado (3 PE), guardar por nível (1 no 3, 2 no 7, + menores no 11), chamar no começo da luta (2 PE), alvo escolhido ou o de menos PV, crítico, guarda; dano equilibrado (1d6, mod só na primeira, 1,0x a 1,4x uma técnica); painel, chips, aba Técnicas e narrador — PR #126.
- [x] 05: Chamado do Poço e traço Sistema (Gustavo #4b). XP pelo rank do herói (10% de um contrato por objetivo), 3 de 8 objetivos sorteados por data + herói, Restauração do Poço no 3/3 (PV, PE e condições; 1 por missão; 7 dias), Sistema com Inspiração no 3/3 e Exaustão só para quem jogou e fez 0/3; HUD, card na aba Técnicas e chip — PR #127.
- [x] Relato do Wendel (13/12): objetivo narrativo marca quando a pista o responde. O motor reconhece a ação pelas palavras do objetivo da tela (não só do rótulo interno) e, com teste vencido e pista nova, marca o objetivo mesmo sem o narrador mandar o campo — PR #185.
- [x] Relato do Wendel, parte 2 (13/12): objetivo ligado a NPC com segredo ("Descobrir o que a avó queria de verdade") marca quando a pista do narrador já entrega a verdade (todas as palavras de um termo secreto, com teste vencido); o motor revela o NPC — PR #188.
- [x] Relato do Wendel, parte 3 (13/12): loop na decisão final da Urna. "Sigo/espero o Joaquim" não leva mais o herói à cena antiga pelo local velho do NPC; o motor aceita, na segunda insistência do narrador, o marco de NPC com segredo (revela o NPC) e o do inimigo que a história contornou; o recado da recusa não manda voltar a cenas antigas; "espalho/sepulto" decidem no desfecho — PR #194.
- [x] Fim liberado (14/12, relato do Wendel nos Herdeiros, Ato 1): regra geral para qualquer missão. Duas recusas de encerramento, duas decisões antes da hora, decisão sem volta parada ou 8 turnos sem marco (fora de combate e de viagem) liberam o fim; os marcos do meio que faltam ficam "contornados pela história" e a decisão fecha a missão. Chips da decisão saem do próprio roteiro; mesa em grupo passa a ter desfecho — PR #222.
- [x] XP pelo que foi jogado (15/12, relato do Wendel no cerco de Pedralva, rank B fechado com 4 testes e uma conversa): passo do meio "contornado pela história" pelo fim liberado não paga XP. Cada passo narrativo contornado tira 25%, com piso de 25%; Runas não mudam. O chefe nunca é pulado: o fim liberado fecha só os passos de história e traz o chefe cara a cara. Convencer o chefe só com 20 natural (fora da luta ou negociando na luta); se a conversa fora da luta falha, ele começa a iniciativa e ataca. Convencer fora da luta tira 25% do XP; matar ou render na luta paga cheio (save antigo com chefe contornado: 50%). Vale no solo e na mesa em grupo — PR #227.
- [x] Teto diário de XP (15/12, decisão do Erick: Wendel no nível 10 jogando um ato a cada ~25 minutos): cada conclusão paga o mesmo, mas a partir do nível 5 o herói sobe no máximo um nível por dia; o excedente paga 10%. Solo e mesa em grupo; Runas não mudam — PR #232.
- [x] Sugestão só cita quem a narração apresentou (23/12, relato do Rizzo no Krampus): "Falar com Gerlo Cardo" surgia sem o texto nunca ter falado dele. O motor guarda quem o jogador já leu (`app/engine/apresentacao.py`) e "Falar com X", "Pedir ajuda a X", o rumo e o painel de NPCs só citam essas pessoas, no solo e na mesa, em toda missão — PR #466.
- [x] O mapa também só cita quem a narração apresentou (23/12, ponta do #466): "Quem está aqui" lista só NPC que o jogador já leu, e o ponto de interesse com nome de pessoa fica como "Algo a descobrir" até a apresentação, como a névoa faz com os lugares — PR #467.
- [x] Trava de nomes do narrador (23/12, investigação do Duet, cartão 103: o narrador chamou o Gerlo Cardo de "Rimo-Pardo", o chefe da Longa Geada): o `SYSTEM_PROMPT` trava o nome de NPC e inimigo como o do protagonista; no `format_world()` a linha do inimigo diz espécie, papel, lugar e se é ou não um NPC, e a do NPC traz o nome do ator — PR (a mesa publica; branch `caju/rimo-nomes`).
- [ ] Juiz do servidor para nomes na prosa (item 3 do memorando do Duet, depois da frente da Geada): NPC do `<estado>` com nome de inimigo não ligado a ator, e falante da prosa com nome de inimigo longe da cena (`docs/fases/fase-rimo-nomes.md`).
- [x] Caixa rastreada, dano no alvo certo e iniciativa explicada (21/12, playtest de produção do Farol, achados 6 a 9): a caixa de Maíra é objeto do motor (quem está com ela, turno a turno) e a prosa não a muda de mãos; atacar um ator ligado ao inimigo pelo codinome ou pelo nome real fere a ficha dele, não uma cópia de 11 PV (o Guardião seguia 8/8; numa rotina, o chefe de 92 PV seguia inteiro); a conversa que falha com o chefe diz por que ele ataca antes e quem começa pela ordem rolada; nome colado em quem carrega o objeto e no resumo — PR #355.
- [x] "Observar a cena" não é atalho (15/12, relato do Wendel, "muito roubada"): o olhar geral da cena (o lugar, em volta, "o que pode me ajudar") rola o teste, mas não conta como progresso da missão: não fecha passo, não marca objetivo pela pista nem encerra. Ainda libera a pista de observar do NPC presente; no crítico, só mais uma de observar. Ação com alvo segue igual — PR #231.
- [x] Atalho e Percepção isolada não fecham marco (20/12, relato do Wendel): ir até o lugar repetindo o objetivo ("Sigo para X para examinar Y") ou só olhar e escutar não cumpre passo da missão, mesmo com teste vencido; fecha a ação jogada (examinar, interrogar, vasculhar). Marcos em que andar ou ver é o feito seguem iguais (`app/marco_acao.py`) — PR da branch `caju/wendel-acoes-rapidas` (trocar pelo número ao abrir).
- [x] Pista "validada" não é marco (20/12, relato do Wendel no relicário perdido): o motor estava certo; a pista perde o selo de conclusão e não entra se repetir um marco aberto, o prompt proíbe dizer que marcou, a pista sem crédito de marco aparece neutra e o que falta no objetivo pendente fica no painel Missão e no mapa — branch `caju/pista-marco-comunicacao` (trocar pelo número do PR ao abrir).
- [x] Chegar ao local final não toma a decisão (21/12, playtest de produção do Farol): o botão do mapa ("Sigo para X para decidir Y") concluía a missão sem apresentar as saídas, nos 366 roteiros com decisão final. Agora a chegada apresenta a escolha e só a saída dita conclui; nome de lugar e "ainda não decidi" também não decidem — PR #346.
- [x] Rota social com valor mecânico (Classe 4 da auditoria do Duet, 21/12, primeiro corte): a `superacao` do ator ligado ao chefe declara o que o herói precisa saber (`exige`: ator revelado, marco cumprido, pistas do ator, inclusive a do `pistaDoAtor` de uma escolha) e `rotas` extras com perícia e CD próprias; vale a menor CD cumprida, e sem declaração segue o 20 natural. No Farol, descobrir que o Guardião é Elói Varela passa a valer no convencer (Persuasão CD 13). O importador valida a declaração — PR #353.
- [x] O Farol conclui (22/12, relato do Bambu, conta nova em produção, preso em "Falta: passar pelo Guardião"): dois defeitos do motor, para todo roteiro. Falar com o chefe cara a cara, quando ele é o passo da vez, vira o teste social contra ele mesmo que o narrador não peça teste (ou peça Intuição); a dica diz como passar. A escolha final marcada pelo narrador junto com a frase do jogador agora conclui (antes ficava 3/3 e "ativa"), e o mundo já preso assim fecha no turno seguinte — PR #421.
- [x] Cluster do Farol coberto por teste (22/12, reteste do Bambu 15:11–15:22, NO-GO; o Farol **não** está declarado concluído: o playtest é do Caju/Bambu): marcos pelo ponto citado e passagem barrada pelo Guardião; conversa que falha vira luta pela iniciativa rolada (empate, a heroína age) e o golpe do chefe sai na mesa como dele; a rerrolagem com Inspiração que vence desfaz a luta e convence o chefe; a regra do 20 natural aparece antes e depois da rolagem (linha, mesa, voz, sugestão de negociar); entregar a caixa nunca a larga no chão e ela só abre quando o jogador abre; técnica acesa na Árvore e citada pelo nome conjura fora do deck (Fagulha da Vigília); a heroína no feminino na ficha, no roteiro do narrador, nas linhas do motor e na prosa — branch `caju/farol-cluster` (trocar pelo número do PR ao abrir).
- [x] O Farol conclui (22/12, relato do Bambu, conta nova em produção, preso em "Falta: passar pelo Guardião"): dois defeitos do motor, para todo roteiro. Falar com o chefe cara a cara, quando ele é o passo da vez, vira o teste social contra ele mesmo que o narrador não peça teste (ou peça Intuição); a dica diz como passar. A escolha final marcada pelo narrador junto com a frase do jogador agora conclui (antes ficava 3/3 e "ativa"), e o mundo já preso assim fecha no turno seguinte — branch `caju/farol-conclusao` (trocar pelo número do PR ao abrir).
- [x] As 5 rotinas pagam (23/12, bateria do Bambu, contas bambu1–6: caçada, recado, escolta, praga e achado sem recompensa). O mapa da rotina dava aos 3 objetivos o lugar = a região inteira, que o motor nunca trata como ponto: o herói ficava no Balcão da Guilda e o marco do lugar, a pista de rastro e o ator do lugar nunca valiam. Cada objetivo ganha lugar próprio por molde; a Caçada ganha as saídas do covil (oferecia as do confronto); no desfecho, "levo … para a Guilda", "leio … antes" e "deixo … como está" decidem. Teste que joga as 5 pela API até XP e Runas — branch `caju/rotinas-recompensa` (trocar pelo número do PR ao abrir).
- [x] Krampus, Elos do Egoísmo (22/12, desenho do Erick): 7 pedidos de ajuda na Vila (5 moradores, um pede duas vezes); cada recusa ou "seguir em frente" é um elo a mais com o nome do ato, contado por ato e sem teto; bondade depois não apaga; o elo do egoísmo só parte no sino assumido; no clímax o Krampus chega arrastando a corrente do tamanho dela e recita os atos e o autor; o mapa mostra quantos elos faltam depois da observação — branch `caju/krampus-elos` (trocar pelo número do PR ao abrir).
- [x] Krampus, escala pelo nível da mesa (22/12, decisão do Erick): o Krampus não encolhe (PV/CA/ataque na escala por quantidade); o dano dele e o Correntado inteiro (dano, PV, CA, ataque; frente, invocação e emboscada) andam com o nível da mesa, com o 15 nos números de hoje (nível 1 = 30% do golpe, 20 = 125%); a Fúria escala junto; teto anti-one-shot de 60% do PV máximo por golpe de inimigo — branch `caju/krampus-escala-nivel`, empilhada nos Elos (trocar pelo número do PR ao abrir).
- [x] Subida de nível com rolagem de vida (23/12, relato de jogador: PV máximo 11 → 18 e o atual parado em 5; desenho do Erick): o nível novo deixa o PV pendente na ficha (`vidaPendente`) e abre o momento "Você subiu para o nível N — rode o dado para subir sua vida" depois do turno, ao voltar à missão, no saguão e na mesa; o jogador rola o dado da classe e o ganho (face + Vigor + Robustez, mínimo 1) entra no PV máximo e no atual das missões em andamento, sem passar do máximo; várias subidas rolam uma por nível; fechar no meio não perde nada. Antes era média fixa e não rolava (divergência nomeada no PR, gate do Erick) — branch `caju/nivel-rolagem-vida` (trocar pelo número do PR ao abrir). Correção do QA do Erick (23/12 16:05): a rolagem é a mesa de dados do jogo (a mesma animação da missão, com o ritmo do perfil), não mais o ícone girando — branch `caju/vida-nivel-animacao-mesa` (trocar pelo número do PR ao abrir).
- [x] Textos sem cara de IA (23/12, auditoria de UX completa, achados A02, A03, A04, A05, A10, A11, A12 e A13): a palavra "motor" sai das telas do jogador (o Mestre decide, as regras da Guilda); a narração perde a escolha entre parênteses em minúsculas e todo emoji (a capitular é só letra; a linha da escolha vai com o glifo ⚖ em ouro); o botão de som da mesa usa o mesmo alto-falante em SVG do resto do jogo; o login da conta nunca aparece no lugar do herói (convite, duelo, "Faltam:", sala de espera); plurais e formatos ("1 Runa", "derrotas", "Objetivo cumprido", "Novidades", "decida o que fazer"); as ideias da cena nascem de quem está presente, do objeto do lugar e da última pista, e a genérica ("Observar a cena", "Andar sem ser visto") some. A frase "A névoa se move…" é só do narrador falso. A frase dos Diamantes (A01) entrou com o texto aprovado pelo Erick, aplicado pela mesa na publicação — branch `caju/textos-cara-de-ia` (trocar pelo número do PR ao abrir).
- [x] Árvore sem id cru nem frase quebrada (F6, ARV3 + ARV4 da auditoria de 23/12): o portão de atributo diz o nome do atributo ("pede Força 12", não "forca"), o efeito de ataque diz o tipo de dano com acento e com o "de" quando é substantivo ("dano de trovão", "dano necrótico"), a camada entra na frase entre parênteses ("A camada III (Maestria inicial) pede…", sem o travessão do título) e o motivo de outra Via, repetido em 52 nós, vira uma frase curta. Teste de API trava os três defeitos — branch `caju/arvore-arv3-arv4` (trocar pelo número do PR ao abrir).
- [x] Textos sem cara de IA, F2c/F2d/F2e (23/12, plano da refatoração anti-"cara de IA"): as sagas falam com o jogador ("Você guardou…", "ficou ao seu lado", objetivos e pistas em "você" no lugar de "o protagonista"; o roteiro do narrador não muda); "masmorra" no lugar de "dungeon" no que a tela mostra; "turno com narrador" no lugar de "turno de IA"; "Fale com a gente" no lugar de Feedback, "Erro" no lugar de Bug, "Entre na sua conta" no lugar de "Faça login"; plural de verdade em rodadas, pontos, nós, níveis, dias e Pontos de Aferição. Pendentes do Erick: o nome "Eco do Protagonista" e o "dungeon" que o narrador ainda lê na Bíblia e nos roteiros — branch `caju/f2-estrutura-ingles-plural` (trocar pelo número do PR ao abrir).
- [x] Vocabulário das cartas na língua do jogador (F6, ARV5, decisão do Erick de 23/12, vale para o jogo todo): "mod" vira bônus, "CA" vira defesa, "salvaguarda" vira resistência, "(cresce no 5, 11 e 17)" vira "fica mais forte nos níveis 5, 11 e 17", o custo do truque diz "não gasta PE" e o Portão da carta diz o atributo por extenso ("Portão Força 12+"). Vale nas técnicas, na Árvore, nos itens, marcos, condições, linhas do combate ("vs defesa 14"), ficha, mesa e voz; o contrato da API (`"alvo": "CA"`, chaves `salvaguarda`) e o que só o narrador lê não mudam. A régua varre toda string do servidor e das telas — branch `caju/arvore-arv5` (trocar pelo número do PR ao abrir).
- [x] Régua de leitura no computador (F4g, auditoria anti-"cara de IA" de 23/12): a narração solo e em grupo fica numa coluna de 70ch no meio da moldura, com entrelinha 1,65; o objetivo da cena ganha o mesmo teto e entrelinha; a lore da ficha e do Bestiário, teto de 68ch e entrelinha 1,55; a descrição da técnica, 1,5. Só CSS, num bloco `@media (min-width: 60rem)`: o celular não muda. Medido em Chrome: 70ch dá 80–89 caracteres por linha na narração (EB Garamond tem o "0" largo), acima da faixa 45–75 do próprio levantamento; o número ficou como a régua manda e a escolha de baixar para ~55ch é da mesa — branch `caju/f4-leitura` (trocar pelo número do PR ao abrir).
- [x] Cartão 268 (Erick, 26/12): na Árvore, o ícone pintado da técnica é o nó inteiro, sem os anéis do nó cortando o medalhão (o anel volta só na seleção, no caminho tocado e no foco), e o topo da carta mostra o medalhão sem o anel cobre da caixa. Branch `caju/cartao268-arvore-icone-inteiro` (trocar pelo número do PR ao abrir).
- [x] Cartão 273 (Erick, 26/12): a revelação da narração da Onda 3 (#600) aparece no texto final. O rascunho entra parado (já é provisório) e o texto do `done` se revela frase a frase com relógio que começa nele; antes, com o servidor levando segundos entre o rascunho e o `done`, o final entrava inteiro. Provado com o `done` segurado 3 s, nas 3 telas, solo, Prova e combate, chamada única e streaming. PR #632.
- [x] Cartão 290 (Samuel e Bambu, 26/12; família do 158), parte 1: o narrador não apaga mais a cena que o jogador já está lendo ("O narrador perdeu o fio e recomeça"). O gateway descartava o rascunho bom quando a `<narrativa>` já tinha fechado e só o `<estado>` batia no limite de tokens (4 recomeços, cada um com outro texto) e quando o prazo do turno acabava com a prosa chegando (o turno caía em "O narrador se perdeu"). Agora a prosa cortada fica nesses casos e termina na última frase completa. Diagnóstico em `docs/fases/fase-cartao-290-narrador-fio.md` — PR #634.
- [ ] Cartão 290, parte 2: estado visível de recuperação (diretiva do Erick) para o recomeço que sobra (falha real no meio do stream), fora do texto da narração; em cima do cartão 158 (branch `caju/cartao158-narrador-trava`, não publicada), que mexe nos mesmos arquivos.
- [x] Cartão 269 (Erick, 26/12): no computador a narração da missão (solo e em grupo) e o objetivo da cena usam a largura da caixa; o teto de 70ch da F4g deixava uma coluna no meio com faixas mortas dos dois lados. Celular idêntico (prints byte a byte iguais). Branch `caju/cartao269-narracao-largura` PR #627.
- [x] Hierarquia de títulos no celular (F4a residual da auditoria de 23/12): no duelo em 360 px o título do confronto ficava abaixo do placar (22,4 px contra 23,2 px); o piso do h1 sobe para 1,5rem e o título volta a ser o maior texto da tela (412 px e computador iguais). Os outros dois casos do levantamento são artefato de medição: o h1 do lobby é só do leitor de tela em todo tamanho, e o da missão sai da tela quando o HUD monta. O checador `scripts/ux/checar-hierarquia-titulos.mjs` trava os três — branch `caju/f4-hierarquia-titulos` (trocar pelo número do PR ao abrir).
- [x] Regra do Dourado nas telas (24/12, Regra da Astra com D-OURO.01–04 na opção A): auditoria de todos os CSS e correção por troca de token. A tinta pessoal volta a valer dentro dos Rankings (a paleta escura trocava `--carmim` pelo ouro) e em ação, seleção e aba ativa do jogo todo (entrada, lobby, árvore, inventário, Loja, mesa, pós-partida); o ouro fica na conquista (liga atual com traço simples, ordinal do jogador, XP, Fragmentos, marcos feitos, medalhas, recompensas); informação, caixas de oferta, presença de amigo e preço voltam ao tom de leitura. Vida em vermelho fixo e PE no tom de leitura (o XP do HUD da cena passa a ouro). Trilha de marcos com linha, pódio, mapa e resultado do dado ficam para frente própria (`dourado-telas-resultado.md`) — branch `caju/sasa-dourado-telas` (trocar pelo número do PR ao abrir).
- [x] Krampus sem spoiler, o Diário (22/12, achado do Bambu; régua do Erick: o método do chefe só se descobre na Caçada): o Diário da mesa abria com os cinco portadores dos elos em "Pessoas", todos "na cena". Agora nasce vazio: quem só está na cena leva `conhecido: false` e fica fora do Diário até a mesa achar uma pista da pessoa ou revelá-la; o painel da cena (o "Falar com") segue igual. A reescrita do objetivo e a cena de observação já estavam na main (#399) — branch `conta3/krampus-sem-spoiler-rebase` (trocar pelo número do PR ao abrir).
- [ ] Rota social, lote seguinte: declarar a `superacao` nos outros 78 confrontos explícitos (103 com inferências) da tabela do Astra, depois de cruzar com os IDs da auditoria do Duet; campanhas de grupo (Grande Contenção I, Torre das Cartas I) pedem a mesma regra no caminho da mesa (docs/fases/fase-superacao-generalizada.md).
- [x] Inspiração oferecida e rerrolada de verdade (Fase 2, Prompt 1; playtests de 15/12 a 19/12): depois de ataque, teste ou salvaguarda (inclusive a da ação especial do inimigo) que falha, o motor pergunta "Usar Inspiração?" com "Rerrolar com Inspiração" e "Manter o resultado", na missão, no grupo e no duelo; aceitar rerrola e mostra `2 → 7 (+5)` com o bônus exibido igual ao somado (o ataque rerrolado não soma mais o Forjado acumulado nem outra Bênção); responder não abre rodada, não gasta turno do dia nem o contador da missão; no duelo a vez espera a resposta e no grupo ela sai na hora, fora da rodada (`app/engine/oferta_inspiracao.py`) — PR #324.
- [x] O Diário conta o que aconteceu, e ator revelado é uma pessoa só (21/12, playtest de produção do Farol): a linha do tempo lia a frase da IA e agora sai dos marcos e decisões do motor, com o caminho real (combate, conversa, pistas, teste). Codinome e nome real viram uma entrada no Diário, no painel, no mapa, na memória e no contexto do narrador, nos 120 atores com segredo (solo, sagas e campanhas de grupo), com junção pelo ID do ator; disposição escrita pelo narrador não vira fato; quem caiu em combate não segue "presente" — PR #351.

### 5j. Plano de melhoria de 11/12 (auditoria do main a21cc7e): Fase 1, um PR por item
- [x] A: CI verde. O teste das pinturas das sagas pula só As Fendas do Chamado e Os Herdeiros do Inverno Parado, numa lista de pendências explícita (`PINTURAS_PENDENTES` em `tests/test_banners.py`); outro teste falha quando uma delas for pintada, para lembrar de tirar da lista — PR #142.
- [x] B: semente dos dados com segredo do servidor. Todo gerador (`roller`) passa a semente por um HMAC com `RPG_SEMENTE_SEGREDO`; sem a variável, os dados são os de antes; o servidor avisa no log quando sobe sem ela — PR #143.
- [x] C: segurança da conta. PBKDF2 com 600 mil rodadas gravadas no hash e o hash antigo refeito no próximo login; nome de `ADMIN_USUARIOS` não se cadastra pela API; IP real atrás do proxy (`RPG_PROXY_IPS`); 5 contas por IP por hora; cabeçalhos de segurança com o CSP em Report-Only (`RPG_CSP_BLOQUEAR=1` passa a bloquear) — PR #144.
- [x] D: estorno do Pix. Reembolso, chargeback e MED tiram os Diamantes na mesma transação, o resto vira dívida (`diamond_debts`), a conta com dívida não compra nem gasta Diamantes, o que ganha jogando abate a dívida, o Pro e o cosmético do pacote saem junto, contestação ganha devolve tudo; aviso na aba Diamantes e aba Pagamentos no painel ADM com estorno à mão — PR #145. Falta o teste do cartão no sandbox (passo 5).
- [x] Cartão 128 (25/12, regra do Erick): Diamante só vem de compra (Mercado Pago) ou do administrador. Concluir missão, a Prova, contrato, escolta, ato de saga e noite em grupo não paga mais +5/+10 Diamantes (as Runas ficam iguais); a tela de fim e a mesa não mostram Diamante; o "Como ganhar" da Loja diz que Diamante só se compra; saldos e extratos antigos intactos; trava em `tests/test_diamantes_so_compra.py`. Com isso, a dívida de estorno deixa de cair jogando (decisão aberta para a mesa, ver `docs/fases/fase-diamantes-128.md`) — branch `caju/diamantes-128-fontes` (trocar pelo número do PR ao abrir).

### 5k. Plano de melhoria de 11/12: Fase 2, um PR por item
- [x] E: CI completo. O workflow roda Python 3.12 (com cobertura no resumo; 91% de `app/` em 11/12) e 3.13, os testes JS (`node --test`), o `ruff` em `app/` (`ruff.toml`) e o `pip-audit`, que só avisa — PR #146.
- [x] F: Docker sem root (usuário `rpg`, dono só de `/app/persist`), HEALTHCHECK em `/api/saude` com o Python da imagem, `.dockerignore` revisado e `HEAD /` e `HEAD /api/saude` com 200 — PR #147.
- [x] G: README com o mapa do código, o Pix e a segurança (sem a branch antiga); `RELATORIO-AJUSTES.md` e `AUDITORIA.md` em `docs/historico/`; `docs/arquitetura.md` com o caminho de um turno — PR #148.
- [x] H: turnos solo e narrações de reserva por dia (`app/metricas_narracao.py`, contados na rota do turno, sem mexer no narrador), com gráfico e tabela dos últimos 14 dias na aba Narrador do painel ADM — PR #149.
- [x] I: o painel ADM sem `<style>` na página (`static/admin.css`) e o `arte.js` pintando ícones pelo CSSOM, para o CSP bloqueando não quebrar nada; teste que barra estilo e script embutidos — PR #150.
- [x] Proteger o main: merge só por PR e com `python 3.12`, `python 3.13`, `testes js` e `lint` verdes (regra do GitHub feita pelo Erick em 11/12, sem aprovação obrigatória, push forçado e exclusão proibidos) — PR #151.

### 5l. Plano de melhoria de 11/12: Fase 3 (estrutura), um PR por item
Meta: nenhum arquivo de código com mais de 1.200 linhas (fora `llm.py`, `grupo.py`, `narrator.py` e `app.js`, que encostam na outra conversa) e a primeira tela abaixo de 250 KB gzip (371 KB em 11/12).
- [x] J: tentativas de login e cadastros por IP na tabela `tentativas_acesso` (`app/seguranca.py`), valendo depois de um reinício — PR #152.
- [x] K: `factory.py` dividido por assunto (2.917 para 354 linhas): `rotas_comum`, `rotas_conta`, `rotas_personagens`, `rotas_sagas`, `rotas_loja` e `rotas_mesa`; a rota do turno ficou no `factory.py` — PRs #153, #154, #155, #156 e #157.
- [x] L: `engine/resolve.py` dividido (3.703 para 639 linhas) em `acao_comum`, `acao_vida`, `acao_testes`, `acao_inimigos`, `acao_ataque`, `acao_tecnicas` e `acao_fontes`, sem import circular e com os mesmos nomes exportados; nos testes, `no_motor()` troca o dado em todas as partes — PR #158.
- [x] M: `db.py` (1.916 para 1.142 linhas: `carteira_store`, `acervo_store`, `combate_store` e `db_esquema`, com o esquema conferido igual) e `story.py` (1.244 para 1.107: `story_progresso`) — PR #159.
- [x] N: catraca no CI (`scripts/catraca.py`, base em `docs/catraca.json`): nenhuma função nova acima da complexidade 15 (49 já acima ficam travadas no número de hoje) e o mypy em `app/engine/` com os erros por arquivo só caindo (179 para 110 só com anotações de tipo) — PR #160.
- [ ] N2: quebrar as funções mais complexas do motor, uma por PR: ~~`_technique` (60)~~ feito no PR #168, ~~`_resolve_action` (52)~~ feito no PR #169, ~~`_attack` (46)~~ feito no PR #170, `validate_narrator_patch` (43), ~~`depois_da_acao` (42)~~ feito no PR #173, ~~`_source_action` (33)~~ feito no PR #171 e ~~`_bonus_and_sides` (32)~~ feito no PR #172.
- [x] O: JS e CSS minificados ao servir (`RPG_MINIFICAR`, rjsmin e rcssmin): primeira tela de 371 para 273 KB gzip (CSS e JS: 250 KB); Lighthouse antes e depois em `docs/desempenho.md`; teto de 275 KB no CI — PR #161.
- [ ] O2: tirar o bloqueio da primeira pintura (fontes do Google e CSS no `<head>`, cerca de 3 s no Lighthouse) e carregar duelos, grupo, amigos e bestiário sob demanda (mexe no `app.js`). Primeira parte no PR #203: scripts com `defer`, a gravura da entrada sem `lazy` e `mapa.css`/`mesa.css` fora da primeira pintura (FCP de 2,6 para 1,5 s). Falta o JS sob demanda.
- [x] P: CSS numa camada só de tokens: a paleta (claro, escuro e as 3 tintas), as fontes, os tamanhos, o toque, os raios, as sombras, os ranks e os tempos saíram de `gravura.css` e `ux.css` para o topo do `styles.css`, que carrega primeiro; caíram o `--botao-raio: 0` e o `--relevo-primario` do `:root`, que nunca valiam. O estilo calculado de todos os elementos visíveis ficou igual em 32 telas (8 telas, 375 e 1280 px, claro e escuro). As cores fixas que sobraram em `gravura.css`, `ux.css` e `mapa.css` são de propósito (arte com paleta fixa nos dois temas, painel claro do mapa, amostras das tintas) — PR #162.
- [x] P2: escala de 8 tamanhos de texto (`--fs-xs` a `--fs-3xl`, 12 a 28 px) no lugar de 37 tamanhos em rem (0,68 a 1,9rem): 595 declarações foram para o passo mais perto; em, px, clamp() e os números de vitrine (2rem ou mais) seguem livres. Capturas antes e depois em 375 e 1280 px, claro e escuro — PR #163.
- [x] Q: Perfil e Sair num menu da conta: já estava no main desde o UX5-02 (`<details id="menu-conta">` no HUD); nada a fazer.

### 5m. Plano de melhoria de 11/12: Fase 4 (conteúdo e acabamento), um PR por item
Só o que não encosta na outra conversa (conteúdo dos ranks A e S, arcos de referência, narrador) nem gasta IA real.
- [x] R: balanceamento por rank no CI (`scripts/balanceamento.py`): cada classe contra as outras 14 e cada raça contra o humano, no nível típico de cada rank, com taxa de vitória e dano por rodada no resumo do CI; sementes fixas e catraca em `docs/balanceamento.json` (falha se uma taxa se afastar de 50% mais de 3 pontos). Achado: na arena de treino (só arma, sem técnicas) o espadachim vence 99% no rank S e o grimorista 4%; 66 combinações fora de 35–65% — PR #164.
- [x] S: testes de tela no CI (job `testes de tela`, `scripts/ux/checar-ci.mjs`): Playwright em 375 e 1280 px, claro e escuro, com o servidor em modo falso; login, Heróis, Mochila, Saga, Duelos, Loja e a mesa falham com erro de JavaScript, rolagem para o lado ou tela que não aparece; as capturas ficam como artefato do CI por 7 dias — PR #165.
- [x] T: duelo jogado ao vivo com duas contas (`scripts/ux/checar-duelo-ao-vivo.mjs`, também no CI): A no celular desafia pelo formulário, B no computador aceita, e os dois jogam até o nocaute; confere a vez, o placar igual dos dois lados, o fim com Vitória e Derrota e nenhum erro. Conserto: abrir a aba Duelos agora confere a lista na hora (um convite novo levava até 1 minuto para aparecer com a página aberta) — PR #166.
- [ ] U: N2, as funções mais complexas do motor, uma por PR. `_technique` (60) virou 15 funções, todas abaixo de 15 — PR #168. `_resolve_action` (52) virou 16 etapas — PR #169. `_attack` (46) virou 9 etapas — PR #170. `_source_action` (33) virou 10 etapas — PR #171. `_bonus_and_sides` (32) virou 5 etapas — PR #172. `depois_da_acao` (42) virou 7 etapas — PR #173. Falta só `validate_narrator_patch` (43), que fica em `app/story.py`, área do narrador.
- [x] V: o CSS das fontes do Google sai do `<head>` (o `tema.js` o insere por script, sem bloquear a pintura): LCP no Lighthouse de 4,1 para 3,3 s e nota de 83 para 85; números em `docs/desempenho.md` — PR #167.

### 5n. Voz do narrador (plano de 11/12, `docs/voz-do-narrador.md`): um PR por fase, cada uma com aprovação própria
- [x] Fase 0: o narrador lê a narração em voz alta com a voz do aparelho (Web Speech API), grátis e sem cota. Botão de alto-falante no cabeçalho da missão, faixa com Pausar/Continuar e Parar, voz pt-BR, velocidade e tom no painel Aparência e salvos na conta (`voz` em `/api/eu/preferencias`). Lê só a prosa, frase a frase conforme o streaming chega; se o texto final mudar, retoma da frase que mudou; para ao mandar outra ação ou sair da missão; sem voz pt-BR, avisa e segue em texto. `static/voz.js` fora da primeira tela — PR #174.
- [x] Fase 1: comando de voz (o jogador fala a ação; o texto cai no campo editável e nunca é enviado sozinho). Cartão 211: o microfone entra no lugar do "?" do campo da missão solo, com o ditado do navegador em pt-BR; com texto no campo, acrescenta no fim; sem a API, nem botão; `static/ditado.js` fora da primeira tela. O mesmo botão no chat da mesa fica para a fase 2 do cartão — PR #607 (branch `caju/microfone-acao`).
- [ ] Fase 2: sons do jogo (dado, combate e ambiente por mundo), gerados no aparelho e desligados por padrão.
- [x] Fase 3, teste: três vozes do servidor para comparar nos ajustes (Microsoft Edge via edge-tts, Kokoro e Piper rodando no servidor), com cache, limite diário por jogador, modelos baixados uma vez para o volume e queda para a voz do aparelho — PR #178.
- [x] Emoção na leitura, grátis: ritmo, tom e pausa por frase conforme pontuação e clima, falas de personagens em outra voz e tom funcionando no Kokoro e no Piper — PR #179.
- [x] Santa (narrador) como voz padrão (Kokoro, 70% Santa e 30% Onyx), sem acelerar nem reamostrar o tom na dramatização, e pausa de suspense depois de "De repente," — PR #180.
- [ ] Fase 3: a voz oficial do jogo no servidor (Google Cloud TTS dentro da cota grátis, com teto duro e queda para a voz do aparelho).
- [ ] Fase 4: a voz do Mestre Brejo (clipes fixos) e o overlay de live sem rosto.
- [x] Voz na campanha em grupo e no duelo: o mesmo alto-falante da missão e cada cena nova do narrador lida pela mesma voz (a crônica antiga não é lida ao entrar) — PR #197.

### 5o. Painel de Rankings (plano de 13/12, `docs/rankings.md`): um PR por fase, cada uma com aprovação própria
- [x] Fase 0: motor e API, sem tela. Liga Ranqueada com Fragmentos (Recruta da Guilda até Lendas Vivas e o Trono Vazio, 3 divisões com 2, 3, 3, 4 e 4 Fragmentos), escudo, chegada protegida, abandono e decaimento em `app/engine/liga.py`; temporada de 8 semanas por `RPG_LIGA_INICIO`; modo ranqueado na mesa em grupo (cada noite é uma partida, contra farm por rank de Guilda e 1 vez por dia); os 6 rankings (Liga, Nível e XP, Poder, Conquistas, Bestiário, Duelos) com desempates, recortes por mundo, Guilda e amigos, variação desde ontem e o perfil público sem nada da ficha — PR #186.
- [x] Fase 1: telas do painel. Aba Rankings (7ª do lobby) com temporada, carrossel das 7 ligas, "Minha posição", 6 abas, recortes e a sua linha presa no pé; perfil público em folha com o botão de amizade; "Minha vitrine" com prévia ao vivo, conferida no servidor; Ranqueada de Duelos mostrando a liga (sem Bronze nem gemas), pílula da liga no hub e a chave "Partida ranqueada" no saguão. A Temporada 1 começa quando `RPG_LIGA_INICIO` for definido no deploy — PR #187.
- [x] Fase 2: pós-partida (+1/−1 Fragmento, promoção, Trono, escudo): cartão animado depois do duelo ranqueado e da noite ranqueada, um por partida não vista, marcado como visto no servidor — PR #202.
- [ ] Fase 3: fechamento de temporada, recompensas cosméticas e reinício suave.
- [x] Fase 4: duelo ranqueado valendo Fragmentos: vitória +1, derrota pelas regras da liga, W.O. e rendição como derrota, o mesmo par 1 vez por dia, fila pareada pela divisão da liga e o resultado no fim do duelo — PR #200.

### 5p. Rankings com cara de jogo (especificação final de 13/12): refatoração de design do painel, um PR por fase
- [x] Fase 1: arte dos 7 emblemas das ligas (elmo com asas e gema, cada liga mais imponente; o Trono Vazio coroado, rachado e com o núcleo aceso), gerada com IA (Qwen-Image), acabada com recorte, escala e brilho iguais para todas, aprovada pelo Erick e salva em `static/emblemas/` (512, 256 e 96); já aparece no carrossel das ligas, em "Minha posição" e no perfil público — PR #189.
- [x] Fase 2: cartão da liga de 180–220 px, pips de Fragmento dourados, escudos, carrossel com setas e pontos, Trono com 10 assentos — PR #190.
- [x] Fase 3: lista com pódio, "Sua linha" sem cobrir ninguém, "Minha posição" com rival e "Jogar ranqueada", estados vazios — PR #191.
- [x] Fase 4: foto de perfil na Minha vitrine, perfil público como vitrine — PR #192.
- [x] Fase 5: paleta única celular/computador, barra inferior e cabeçalho — PR #195.
- [x] Aparência em abas (Visual, Dados e som, Voz) e escolha do estilo dos Rankings, roxo e dourado ou clássico — PR #195.
- [x] Pedido do Erick (21/12): as 3 imagens da tela de Duelos. Amistoso (cavaleiros no pátio, pintura a óleo), Ranqueada (a arena à noite, a v1 que ele escolheu) e Treino (herói e bonecos ao entardecer) abrem cada um o próprio cartão com a pintura aprovada, encostada nas bordas e sem caixa nova; versão leve de 768 px (`static/art/banners/duelo-*`) — PR #365.
- [x] Sugestão nº 21 do Samuel (23/12): raio único das bordas. `--raio` (8px) em cartas, painéis, botões, abas e selects da entrada, saguão, ficha, Loja, Duelos, Treino e missão; redondo total só em selo, moeda, avatar e dado. PR #455. Rankings, pós-partida ranqueada, painel admin e protótipo da mesa — PR #460.

### 5q. Pedidos do Erick (13/12): mesas em grupo
- [x] Aviso de convite para a mesa: o amigo convidado vê um aviso pequeno em qualquer tela do jogo (checa a cada 10 s) com Aceitar, Recusar e "Agora não (5 min)". "Agora não" conta como recusa e ninguém convida a pessoa por 5 min ("não quer jogar agora"); "Recusar" segura o mesmo anfitrião por 5 min ("pode ser convidado daqui a um tempo"). No saguão, quem ainda não abriu o convite aparece como "Convite pendente", com "Convidar de novo" (1 vez por minuto). O desenho do aviso (`convite-mesa-aviso.js` e `convite-mesa.css`) só baixa quando chega o primeiro convite, para a primeira tela ficar abaixo do teto de 275 KB — PR #193.
- [x] Pedido do Erick (21/12): sala por link. Sai o código de 6 letras da sala (a caixa do saguão, o "Gerar código", o formulário de entrar por código em Aventuras) e o "Convidar pelo nome"; entra-se pelo link da sala (`/?sala=<token>`, 24 h, até começar ou fechar, Copiar link + WhatsApp + Discord no saguão desde a criação) ou pelo convite de amigo. A grade de assentos segue o total da mesa, sem buraco (2 a 8 lugares) — PR #360. Os duelos por link vêm no PR seguinte (`caju/duelo-link`).
- [x] Relato do Erick (21/12): fechar a sala encerra a mesa para todo mundo. O anfitrião que fecha a sala (ou a sala parada 30 min) tira todos da mesa; a sala fechada não lista ninguém "Na mesa" e cada um lê o seu aviso ("O anfitrião encerrou a mesa.", "Você fechou a sala.", "A sala fechou por ficar 30 minutos parada."). A saída do anfitrião no meio da campanha segue passando a mesa ao próximo assento (decisão separada, com o Erick) — PR #370.
- [x] Cartões 153/156 (Quati, 24/12): a mesa conta só para o herói que sentou nela. Na conta com dois heróis, o Farol vencido em mesa por um deixava o cartão do Farol "Concluída" para o outro, que seguia em "concluir a primeira missão" e sem herói para o convite. A linha da mesa (`/api/grupos`) diz o herói da conta e a tela de Aventuras compara; o portão Farol → Prova → Rank E não muda — PR (a mesa publica).

### 5r. Pedido da Sasa (13/12): todos os modos no padrão da missão
- [x] Voz do narrador na campanha em grupo e no duelo — PR #197.
- [x] Fase 1: narrador da campanha como o da missão. Árbitro com validação e prazo; sem IA (cota, prazo, JSON ruim), a intenção sai do texto e a cena sai pela narração de reserva, sem perder a rodada; vagas ocupadas dão o aviso de "ocupado" — PR #198.
- [x] Dados da campanha como os da missão: botão de lançar no seu dado, o dado dentro da crônica e a cena depois dos dados — PR #197.
- [x] Ficha, inventário, mapa e faixa de ideias na campanha em grupo — PR #199.
- [x] Ficha (com técnicas e habilidades) e Mochila no duelo ranqueado; o nome do oponente ("Guerreiro do Despertar") não dispara mais o Despertar nem outra fonte de uma palavra só — PR #201.
- [ ] Cabeçalho da cena, painel lateral (NPCs, diário de pistas) e cartão de fim na campanha em grupo.

### 5s. Plano de melhoria de 14/12 (reauditoria do main 826870b, nota 86): Fase A, um PR por item
- [x] Semente obrigatória em produção: sem `RPG_SEMENTE_SEGREDO`, o servidor recusa subir (só `RPG_LLM_FAKE=1` ou `RPG_DEBUG=1` continuam com o aviso) — PR #204.
- [x] Aviso no painel ADM quando nasce uma dívida ou um chargeback: faixa no topo do painel e contador na aba Pagamentos ao abrir e a cada 2 minutos, para estorno novo que é chargeback, MED ou cria dívida, até o admin abrir Pagamentos naquele navegador — PR #205.
- [x] Guia de produção em `docs/producao.md`: variáveis obrigatórias, as de pagamento, as que só ligam depois e as proibidas; backup com o app no ar (cópia pelo `sqlite3`, testada), deploy no Easypanel, conferência pós-deploy e volta atrás; um teste garante que toda variável citada existe no servidor e que o comando de backup funciona — PR #206.
- [x] Portão de cobertura no CI: o job do Python 3.12 falha se a cobertura de `app/` cair abaixo de 90% (passo próprio, depois do resumo) — PR #207.
- [x] Imagem Docker no CI: job `imagem docker` monta o `Dockerfile`, sobe o container como em produção (sem IA falsa nem chave, com volume), espera o HEALTHCHECK ficar `healthy`, confere `/api/saude` de fora, o app sem root e o banco criado no volume como `rpg` — PR #208.
- [x] Dependabot para Python e Actions: `.github/dependabot.yml` semanal (segunda, 9h de Brasília), menores agrupadas num PR, no máximo 5 abertos, sem propor o `opentelemetry-api` 1.46 que quebra o FastAPI; three.js e cannon-es ficam fora (vendorizados) — PR #209.
- [x] Emblemas das ligas no `LICENSES-ASSETS.md`: modelo Qwen/Qwen-Image (Apache-2.0) pelo Space do Hugging Face, data, aprovação, onde estão prompts e sementes, e o peso; um teste avisa se o peso mudar sem atualizar o registro — PR #210.
- [ ] Dependem do Erick: ligar `RPG_CSP_BLOQUEAR=1` depois de olhar os relatórios, cartão à vista no sandbox do Mercado Pago, tirar `docs/marketing/` do git e fontes no próprio servidor (licença OFL).

### 5t. Plano de melhoria de 14/12: Fase B, um PR por item
- [x] Zerar os 81 erros do mypy no motor: `app/engine/tipos.py` (`como_dict`, `como_lista`, `pe_atual`) no lugar do `x.get(k) if isinstance(x.get(k), dict) else {}` que o mypy não entende, e anotações e checagens de `None` no resto. A catraca grava 0 por arquivo, então qualquer erro novo no motor derruba o CI — PR #213.
- [x] Cores fixas de `gravura.css` e `ux.css` em tokens: as 41 cores repetidas viraram a paleta `--fixo-*` em `styles.css` (177 usos), com o mesmo valor em todos os temas, então nada muda na tela; `tests/test_paleta_fixa.py` só deixa os hex soltos diminuírem (52 e 18, todos de uso único) — PR #214.
- [x] Teste de acessibilidade automático nas telas do CI: axe-core 4.14.1 (WCAG 2.1 A e AA) em cada uma das 10 telas, nos 2 tamanhos e 2 temas; violação séria ou crítica nova derruba o CI. As 17 que já existiam ficam em `docs/acessibilidade.json` (nome do botão diferente do texto visível no topo, contraste no tema escuro, região rolável sem foco, `aria-label` proibido na âncora dos rankings) e a lista só pode diminuir; login e Minha vitrine passam limpas — PR #215.
- [x] Primeira tela mais leve: o `tecnicas.js` (14,7 KB gzip) saiu do `index.html` e o app.js o baixa junto com os dados do hub de técnicas. A primeira tela foi de 260,5 para 246 KB, abaixo da meta de 250; teto do teste em 248. O CI abre o hub de técnicas e confere que ele desenha — PR #216.
- [ ] Ficam com o Erick ou com a outra conversa: raças na faixa de equilíbrio, 20 turnos fixos para comparar provedores do narrador, as 14 imagens das sagas e o piloto de pagamento.

### 5u. Plano de melhoria de 14/12: Fase C, um PR por item
- [x] Rotas de personagens divididas: a função `instalar` (complexidade 130) virou um instalador pequeno por rota, e os ajudantes viraram funções do módulo. A ordem das rotas e as respostas não mudam — PR #217.
- [x] Rotas de sagas divididas (88): um instalador por rota, e a criação da saga separou a checagem de entrada da montagem do mundo — PR #218.
- [x] Rotas de admin (54), mesa (52), conta (49) e loja (27) divididas do mesmo jeito; a rota de preferências separou as checagens visuais e as dicas — PR #219.
- [x] Catraca com limite de complexidade 12 (era 15): as 25 funções entre 13 e 15 ficam travadas no número de hoje (60 no total) e só podem cair — PR #220.
- [x] Sessão em cookie HttpOnly (`rpg_sessao`, SameSite=Lax, Secure atrás do proxy com TLS): o JavaScript não guarda nem lê mais o token. Escrita com o cookie vinda de outro site dá 403. Quem já estava logado não cai: na primeira visita, o token antigo do localStorage é trocado pelo cookie (`POST /api/sessao/cookie`) — PR #221.
- [ ] Ficam com a outra conversa: dividir `narrator._turno`, `llm.py` e `grupo.py`.

### 5v. Pedido do Erick (15/12): fichas dos jogadores para balanceamento
- [x] Painel ADM só de leitura: abas Heróis (busca, filtros, alertas de progressão e de ritmo) e Balanceamento (médias por classe, raça e faixa, vitórias das lutas de treino); ficha completa com habilidades por nível e origem dos atributos; tempo jogado por conta e por herói, medido pelos sinais de presença a partir deste deploy — PR #229.

### 5w. Plano de melhoria de 15/12 (reauditoria, nota 88, meta 91): um PR por item, todos os portões verdes
- [x] 1. Conteúdo dos ranks A e S (+0,8): fechar o alvo com 6 missões solo A, 3 solo S, 5 sagas e 6 campanhas em grupo, no formato e no balanceamento das que já existem, com teste de jornada para cada uma. Item grande, entregue em partes:
  - [x] 9 missões solo (6 no rank A, níveis 11 a 16; 3 no rank S, níveis 18 a 20), em `app/missoes_topo.py`, cada uma com mapa, criatura no bestiário, gancho, prompt de pintura (pinturas pendentes) e jornada de ponta a ponta pela API em `tests/test_missoes_topo.py` — PR #230.
  - [x] 6 campanhas em grupo (1 no B, 3 no A e 2 no S), em `app/grupo_topo.py`: as 5 peças planejadas do mapeamento (A Torre das Cartas Vivas, A Semente que Cobra, Os Salões do Avesso de Alguém, As Horas Vazias do Areal e A Rachadura na Bigorna de Mundos) e A Fiandeira Atrás das Linhas, nova; 23 criaturas no bestiário, item de história, gancho, prompts de pintura (pinturas pendentes) e a campanha inteira com 6 heróis em `tests/test_grupo_topo.py` — PR #233.
  - [x] 5 sagas (B, 2 no A e 2 no S), uma por PR:
    - [x] Saga B "Os Quatro Mestres Antes do Ocaso" (A36 + J01), em `app/saga_mestres.py`: 6 atos do nível 8 ao 11, uma torre em cada mundo (Relento, Cinzário, Metrônomo e Areal das Horas), 6 criaturas no bestiário, um golpe de cada mestre e o Molho das Quatro Torres (só por história), gancho, prompts de pintura (pinturas pendentes) e jornada de ponta a ponta em `tests/test_saga_mestres.py` — PR #234.
    - [x] Saga A "A Companhia que Bebe a Terra" (J02 + J15), em `app/saga_seiva.py`: 6 atos do nível 11 ao 14 no Cinzário, 6 criaturas no bestiário, dois golpes do bando e a Medalha de Memória Alheia (só por história), gancho, prompts de pintura (pinturas pendentes) e jornada de ponta a ponta em `tests/test_saga_seiva.py` — PR #235.
    - [x] Saga A "O Dia em que Véspera Caiu" (A09 + L09), em `app/saga_queda.py`: 6 atos do nível 13 ao 16 em Véspera, com o vilão que pode ser vencido convencendo, 6 criaturas no bestiário, dois golpes que já existem e o Elmo sem Rosto (só por história, a resistência do Broche do Anteparo com um preço), gancho, prompts de pintura (pinturas pendentes) e jornada de ponta a ponta em `tests/test_saga_queda.py` — PR #236.
    - [x] Saga S "O Pacto das Lanternas Acesas", nova, de duas obras que rendem arco (nomes em `obras_par` no mapeamento), em `app/saga_lanternas.py`: 6 atos do nível 17 ao 20 na Aquarela, 6 criaturas no bestiário, um golpe que já existe e o Vidro de Lanterna Apagada (só por história), gancho, prompts de pintura (pinturas pendentes) e jornada de ponta a ponta em `tests/test_saga_lanternas.py` — PR #238.
    - [x] Saga S "A Legião que Ninguém Conta", nova, de duas obras que rendem arco (nomes em `obras_par` no mapeamento), em `app/saga_legiao.py`: 6 atos do nível 17 ao 20 no Metrônomo, com o fio de A Colmeia de Bronze e o vilão que pode largar a armadura sem luta, 6 criaturas no bestiário, dois golpes que já existem e a Plaqueta Sem Nome (só por história), gancho, prompts de pintura (pinturas pendentes) e jornada de ponta a ponta em `tests/test_saga_legiao.py` — PR #239.
- [x] 2. Fontes no próprio servidor (+0,3), depois do ok da Sasa nas licenças OFL: as 4 fontes (5 arquivos `.woff2` do recorte latino) saem de `static/fontes/`, com as licenças OFL ao lado e no `LICENSES-ASSETS.md`. O Google saiu do `tema.js`, dos `preconnect` das páginas e do CSP (`style-src` e `font-src`); teste em `tests/test_fontes_locais.py` — PR #248.
- [x] 3. Dividir `narrator._turno` (complexidade 93) em etapas (+0,3): em 6 passos, sem mudar o comportamento. O corpo virou uma sequência de etapas (cobrança, decisão do árbitro e motor, fatos do motor, contexto, narração, conferência da cena, mundo, ficha, registro e gravação), com as etapas sem IA em `app/turno_etapas.py`. O `_turno` ficou com complexidade 12 e saiu da lista da catraca, e nenhuma etapa nova passa de 12 — PR #240.
- [x] 4. Dividir `app/llm.py` e `app/grupo.py` em módulos menores, com as importações antigas funcionando (+0,3): `app/llm.py` (1844 linhas) virou `llm_erros`, `llm_provedores`, `llm_respostas`, `llm_fake` e `llm_gateway`, e ficou com 133 linhas (o carregamento do LiteLLM e o `build_gateway`). `app/grupo.py` (1888) virou `grupo_comum`, `grupo_rotas` e quatro partes do `GrupoService` (`grupo_convites`, `grupo_rodada`, `grupo_narracao` e `grupo_mesa`), e ficou com 160. Os dois reexportam tudo, e `tests/test_modulos_divididos.py` confere cada nome antigo — PR #241.
- [x] 5. Pintar as 14 imagens de As Fendas do Chamado e Os Herdeiros do Inverno Parado (+0,3): capa e 6 atos de cada, no estilo das outras sagas, registradas no `LICENSES-ASSETS.md`, sementes em `docs/arte/banners.md`; as duas saem de `PINTURAS_PENDENTES` — PR #244.
- [ ] 6. Usar os arcos de referência que ainda não viraram conteúdo (+0,3).
- [x] 7. Rochoso no A e no S e oni no E na faixa de 35 a 65% (+0,24), com nota no changelog: a Robustez do rochoso vale só até o nível 10 (fichas antigas ajustadas uma vez), e o teste de raça passou a 640 lutas por célula. Rochoso fica em 62% no A e no S, Oni em 62% no E sem mudar a regra, e todas as raças ficam entre 45% e 62% — PR #243.
  - [x] A10 virou o contrato C "O pedágio da Vila Seca", em `app/contratos.py`: nível 6 no Gume, no balanceamento do Contrapeso, com mapa, chefe no bestiário, gancho, prompt de pintura (pintura pendente) e jornada de ponta a ponta em `tests/test_contrato_pedagio.py` — PR #242.
  - [ ] A12 + A21 (campanha em grupo S+) e A26 + L00 (saga S+): só se a Ascensão for aprovada, e a decisão é da Sasa.
  - J17 é ideia de sistema, não de roteiro, e fica de fora.
- [ ] 8. Comparar provedores do narrador com 20 turnos fixos (+0,2).
  - [x] O comparador: `scripts/comparar_narradores.py` joga as mesmas 20 ações de O sinal do farol com cada provedor (um por vez, banco temporário, sem rota paga, dados no máximo) e mostra narrados, reserva, erros, tempos (média e p90), palavras, termos protegidos e marcos, com amostras para ler a qualidade. Como rodar em `docs/narradores-comparacao.md`; teste no modo falso em `tests/test_comparar_narradores.py` — PR #245.
  - [ ] A rodada com as chaves de verdade, no servidor (a Sasa roda; esta sessão não tem as chaves).
- [x] 9. Primeira tela abaixo dos 246 KB (+0,1): o `loja.js` só baixa quando a Loja abre, e a primeira tela caiu de 246,7 para 242,3 KB gzip (teto do CI em 244) — PR #246.
- [x] 10. `docs/marketing/` fora do git (+0,12), com o ok da Sasa antes de mexer no histórico.
  - [x] Os 2 vídeos (28 MB) saíram da árvore e entraram no `.gitignore`. A cópia exata (zip conferido por sha256) está nos arquivos do projeto, em `marketing/docs-marketing-videos.zip` — PR #247.
  - [x] Histórico limpo em 15/12, com o ok da Sasa: `git filter-repo --path docs/marketing --invert-paths` só a partir do commit que trouxe os vídeos (os commits anteriores mantêm o hash), com force-push no `main` e em 223 branches. Os arquivos do `main` ficaram idênticos (mesma árvore), e um clone novo caiu de 73 MB para 29 MB. Havia um terceiro vídeo (v3), só no branch `feat/video-anuncio`: a cópia exata está em `marketing/docs-marketing-video-v3.zip`, e o backup do repositório de antes da limpeza em `marketing/rpg-antes-da-limpeza.bundle`, nos arquivos do projeto. Quem tem clone antigo precisa clonar de novo. As refs `refs/pull/*` do GitHub ainda apontam para os commits antigos; para sumir de vez com eles, só pedindo ao suporte do GitHub.
- [ ] 11. Pagamentos: roteiros do cartão no sandbox com o CSP bloqueando (passo 5) e da homologação e do piloto (passo 6), que dependem da Sasa (+0,24 e +0,12).
  - [x] Os dois roteiros, com casos de teste, conferências e como voltar atrás, no documento "Pagamentos: roteiros do cartão no sandbox e da homologação" (Claude Docs, entregue no projeto em 15/12).
  - [ ] Rodar o passo 5 e o passo 6 (a Sasa, com as credenciais do Mercado Pago).

### 5x. Plano de melhoria de 15/12, segunda rodada (auditoria nota 90, meta 91): um PR por item, todos os portões verdes
- [x] 1. As 8 classes fora da faixa entram nela (+0,25): Ídolo com d6 de vida (no B vencia 72%); marcos do Espadachim (Pés Firmes +2 CA), Desperto (Mente Ancorada no 9, Transbordar no 11), Caçador (Couro de Trilha +2 CA, Pele Curtida +2 de dano), Sentinela (Vigília Atenta +2 CA), Artífice (+2 CA no 9 e no 11) e Grimorista (Escudo de Runas +2 CA). As 15 classes e as 18 raças ficam entre 35% e 65% nos 6 ranks, e `scripts/balanceamento.py` agora falha no CI se alguma sair da faixa (antes era só aviso) — PR #250.
- [ ] 2. Pintar as 72 imagens pendentes dos ranks A e S (+0,3). Parcial: 46 pintadas (capa e atos de cinco sagas, as 9 missões solo novas e a Prova dos Novatos), registradas no `LICENSES-ASSETS.md`, e `tests/test_pinturas_completas.py` falha se qualquer saga, campanha, missão, contrato, rotina ou a Prova ficar sem pintura. As 26 que faltam ficaram numa lista de pendentes conferida pelo teste, porque a cota diária do gerador acabou — PR #253.
- [x] 3. Usar os arcos de referência que sobraram (+0,3): os 4 arcos que restavam (só o J17, de sistema, fica de fora) viraram conteúdo de rank S, com o ok da Sasa para usar o teto atual em vez da Ascensão. A26 e L00 viraram a saga A Descida das Sete Cobranças (6 atos, níveis 17 a 20, no Poço do Avesso), com teste de jornada pela API por dois caminhos — PR #254. A12 e A21 viraram a campanha em grupo A Praça do Patíbulo (3 noites no nível 20, em Véspera), que entrega a Sétima Porta, a única das Sete Portas que ainda não tinha conteúdo, com teste da campanha inteira com 6 heróis — PR #255. As 11 pinturas das duas ficam na lista de pendentes do teste de pintura (cota do gerador).
- [x] 4. Limpar o histórico dos vídeos: já feito na rodada anterior (item 10 da seção 5w). Conferido de novo em 15/12 com um clone de todos os branches e tags: nenhum vídeo e nenhum arquivo acima de 1 MB no histórico, então nada foi reescrito. Os 2 vídeos só seguem nas referências somente leitura que o GitHub guarda dos PRs antigos (`refs/pull/*`), que nenhum push apaga; só o suporte do GitHub remove. Registrado no PR #251.
- [x] 5. Comparador de narradores pronto para as chaves reais (+0,1): roda só com as chaves exportadas no ambiente, sem o `.env` do servidor (a rodada usa um segredo de dados descartável, porque o jogo recusava subir sem `RPG_SEMENTE_SEGREDO`); comando exato para PowerShell e Linux e a lista das variáveis em `docs/narradores-comparacao.md` — PR #251. Falta a Sasa rodar com as chaves.
- [x] 6. Roteiros do cartão no sandbox e do piloto de pagamento (+0,36): `docs/pagamentos-roteiros.md`, com o cartão de teste (aprovado, recusado, pendente, clique duplo, conta nova e celular) com o CSP bloqueando, um pagamento real pequeno (Punhado, R$ 4,90, no cartão e no Pix) com a medição de qualidade e o estorno, o piloto de 7 dias por convite e como voltar atrás — PR #252. Falta a Sasa rodar com as credenciais.

### 5y. Pedido do Erick (15/12): implantar o SRD 5.2.1, um PR por etapa, plano aprovado antes de codar
Plano em `docs/referencias/prompt-implantar-srd52.md`, a partir do filtro `data/srd52/filtro.json` (919 entram, 695
adaptados, 415 fora). Item adaptado pode seguir o filtro; magia, monstro com poder novo, talento, traço, linhagem e
característica de classe só entram com o ok do Erick, lote por lote. O que fica de fora está guardado em
`docs/srd52-fica-de-fora.md` e só volta se o Erick pedir.
- [x] Catálogo do SRD 5.2.1 em `data/srd52/` com a atribuição CC BY 4.0 e a comparação com o jogo — PR #256.
- [x] Filtro do catálogo inteiro, reserva do que fica de fora e o prompt de implantação — PR #257.
- [x] Etapa 0: atribuição do SRD 5.2.1 no rodapé, na Loja e no Bestiário (escolha do Erick) e campo `origem_srd` com teste — PR #257.
- [x] Etapa 1: itens mágicos (160 entram, 94 adaptados) — PRs #258 a #262.
  - [x] Parte 1: Comum e Incomum (83 registros, 9 já existiam) — PR #258.
  - [x] Parte 2: Raro (85 registros e as variantes raras; 2 já existiam) — PR #259.
  - [x] Parte 3: Muito raro, no jogo Épico (54 registros e as variantes; caem na conclusão, fora da loja) — PR #260.
  - [x] Parte 4: Lendário (23 registros e as variantes; caem no achado de rank A e S) — PR #261.
  - [x] Livro dos Achados: os épicos e lendários à vista no painel do herói, em cinza até cair, com as chances — PR #262.
- [x] Etapa 2: equipamento, venenos e propriedades de arma — PRs #268, #269 e #270.
  - [x] Parte A: as 23 armas que faltavam, pistola e mosquete, Alcance e Recarga — PR #268.
  - [x] Parte B: frascos de arremesso, antídoto e 9 venenos (os 5 de copo vão para a Parte C) — PR #269.
  - [x] Parte C: ferramentas, instrumentos, jogos, focos, equipamento de aventura e os 5 venenos de copo — PR #270.
- [ ] Etapa 3: bestiário (262 entram, 67 adaptados).
  - [x] PR inicial: conversão das fichas, a Caçada, a ação especial do inimigo e as lutas por rank — PR #271.
    - [x] Moldes de rotina (padrão de missão de 20/12): a Caçada ganha rastros em dois tempos — as 111 caçadas declaram em `caca` a própria criatura em duas pistas no marco do rastro (sinais frescos; o rastro esquenta depois do marco), e perceber marca a criatura como avistada antes do encontro. A camada completa (toca no mapa, registrar/enfrentar/adestrar) segue pendente no motor — branch `caju/rotina-cacada-rastros` (trocar pelo número do PR ao abrir).
  - [x] Lote 1: feras e enxames (50 caçáveis; CR 0, montarias e marinhas adiadas), PR #272.
  - [x] Lote 2: humanoides e licantropos (19 foras da lei e 5 licantropos; gente comum e da lei fica fora), PR #276.
  - [ ] Lote 3: monstruosidades e aberrações.
  - [ ] Lote 4: mortos-vivos, limos, plantas e constructos.
  - [ ] Lote 5: fadas, elementais e gigantes.
  - [ ] Lote 6: celestiais e corruptores.
  - [ ] Lote 7: dragões.
  - [ ] Lote 8: os 20 chefes com ação lendária.
- [ ] Etapa 4: magias como técnicas (179 entram, 113 adaptadas), lote por lote.
  - [x] Lote M1: os 27 truques (8 técnicas novas nas Vias, 7 pergaminhos, 6 truques que já existiam ligados ao SRD;
    luzes, mãos e sopro juntam magias parecidas) — PR #277.
  - [x] Lote M2: as 56 magias de círculo 1 (9 técnicas novas nas Vias, 22 pergaminhos, 10 técnicas que já existiam
    ligadas ao SRD) e a Varinha dos Dardos de Tinta — PR #278.
  - [x] Lote M3: as 55 magias de círculo 2 (9 técnicas novas nas Vias, 33 pergaminhos, 3 técnicas que já existiam
    ligadas ao SRD; a Arma do Lume é a primeira técnica que chama um aliado) — PR #279.
  - [x] Lote M4: as 39 magias de círculo 3 (9 técnicas novas nas Vias, 19 pergaminhos, 3 técnicas que já existiam
    ligadas ao SRD e 5 juntadas em técnicas de antes) e a Azagaia do Relâmpago — PR #283, reaplicado no PR #318.
  - [x] Pergaminhos da Loja viram uso único em missão: lidos, disparam a técnica uma vez, sem PE, e não ensinam
    (decisão do Erick, 22/12) — PR #432.
  - [ ] Lotes M5 a M7: círculos 4 a 9 (as convocações viram técnica que chama um aliado).
- [ ] Etapa 5: talentos, traços e linhagens.
- [ ] Etapa 6: características de classe (226 adaptadas), lote por classe.

### 5z. Pedido do Erick (15/12): missões como sessões de RPG, a partir dos playtests de 15/12 (Muse na Prova da Guilda e no Ato I da Cicatriz)
Um PR por fase, plano aprovado antes de codar. A Fase 1 saiu em dois PRs: 1a (leitura e UI, sem regra) e 1b (motor).
- [x] Fase 1: correções de leitura e UI do playtest (PRs #263 e #266).
  - [x] 1a: texto colado em volta dos nomes, CD vazia na narração, dano "1d6+3 = 6", iniciativa do inimigo com o
    modificador, "sem lutar" só quando o boneco ficou de pé (fichas antigas contam certo), mapa da Prova por etapa,
    sem "Negociar" com boneco, fera ou planta, Acossar, Golpe Oculto e Chamado do Poço explicados na primeira vez,
    subida de nível com o ganho de PV, tela de conclusão com XP, Runas e nível, lobby, cadeados e carteira
    atualizados no fim, narração maior em combate no celular e paráfrase da abertura detectada — PR #263.
  - [x] 1b: CD antes da rolagem, classificador de intenção ("Isso é um ataque?" sem gastar turno), marcos só pela
    ação correspondente (fim liberado só com a rede mínima aprovada: marco impossível; antes, dica do marco),
    viagem em texto livre e botão "Ir" que já tenta o objetivo, sincronia motor × narração e Diário com
    objetivos — PR #266.
- [ ] Fase 2: falha com custo, marcos com alvo, portões e decisão moral com rolagem (regra, pede ok no plano).
- [ ] Fase 3: estrutura de sessão em 3 atos, puzzles e exploração, primeiro na Prova da Guilda, depois por lotes de rank.
- [ ] Fase 4: orçamento de sessão, telemetria no Painel ADM e objetivos opcionais.

### 5c. Conteúdo: Parte B do plano completo de 08/12
- [x] Fase C1: Bestiário — PR #78:
  - catálogo das 32 criaturas que já existiam, com os mesmos números do combate, em `app/bestiario.py`. São os 9 chefes de contrato, os 14 chefes das 3 sagas, os 6 das campanhas em grupo, os 2 das missões iniciais e o Boneco de Aferição;
  - o encontro é gravado pelo motor (combate começado, criatura ferida, superada ou em recuo), nunca pela IA;
  - a aba Bestiário do Perfil mostra a ficha só da criatura encontrada; as outras aparecem como "?";
  - os inimigos das rotinas ficaram de fora, porque são gerados por rank e lugar.
- [x] Fase C2: os 5 contratos que faltavam, com rank S — PR #79:
  - O lote sem mundo e O caderno de cinzas (B), Cartas ao ontem e A estalagem dos sem-nome (A), A caçada do Rasgo (S);
  - jornada de E até S pela API em `tests/test_guilda_jornada.py`; conta em `docs/guilda-balanceamento.md`.
- [x] Fase C3: marcos de classe nos níveis 11, 14 e 20 — PR #80:
  - 45 marcos em `app/marcos_classe.py`, com os mesmos tipos dos marcos de 5 e 9;
  - os tetos do nível continuam valendo, e o crítico de marco nunca fica abaixo de 18;
  - a ficha antiga recebe os marcos pelo nível, sem migração.

### 6. Arcos das Referências (46 de 75 jogáveis)
Contagem nova, pelos comentários do topo de cada roteiro (`app/saga_*.py`, `grupo_*.py`, `missoes_*.py`, `contratos.py`, `travessias.py`), com o roteiro de cada arco em `docs/referencias/mapeamento.json`: **46 jogáveis, 5 parciais, 23 sem uso e 1 sistema**. A lista antiga ("6 usados") contava só pelos nomes de gancho.
- Correção: "O Resgate no Cinzário" (A05, deserto e fortaleza de guardiões) estava aqui como usado, mas nenhum roteiro o usa. O Erick pediu que vire conteúdo: é a peça planejada "As Horas Vazias do Areal".
- [x] Fase 1 do mapeamento das referências: `docs/referencias/mapeamento.json` com os 75 arcos, as 278 obras triadas e as de curadoria, 15 peças planejadas (universos, personagens, itens, criaturas e ganchos vazios), a distribuição "hoje x alvo" e o teste `tests/test_mapeamento_referencias.py` — PR #128.
- [x] Fase 2 do mapeamento: ganchos dos 47 conteúdos jogáveis e das 120 rotinas em `data/ganchos.json` (`app/ganchos.py`): a pergunta no Diário, o cartão "O que vem depois" no fim, "Perguntas em aberto" no Diário, em_jogo e virada só para o narrador, 3 ecos de decisão, o campo `arco_origem` em cada roteiro e o teste `tests/test_ganchos.py` — PR #129.
- [x] Fase 3 do mapeamento, parte A (Bestiário 2, motor e dados): `data/bestiario.json` com tipo, vulnerabilidade, imunidade, lore, pergunta e pista das 107 criaturas; rank das criaturas de saga; 20 espécies comuns da rotina (127 no catálogo); conhecimento em 4 etapas (rastro, encontrada, vencida, estudada); vitórias contadas uma vez por luta; o combate aplica vulnerabilidade e imunidade; teste `tests/test_bestiario2.py` — PR #130.
- [x] Fase 3 do mapeamento, parte B: filtros Mundo, Rank, Tipo e Sombras, selo da etapa na grade, aviso "Nova entrada no bestiário", título por tipo estudado e material de Forja por mundo vencido (fixos, uma vez por conta), e sombra do Pastor ligada ao id do bestiário — PR #131.
Fase C10 (contínua, um arco por PR; cada um mistura pelo menos duas fontes):
- [x] O Caderno de Cinzas + A Estalagem dos Sem-Nome → missão solo "A estalagem dos nomes riscados" (rank C, nível 7, Cinzário), em `app/missoes_c10.py` — PR #94.
- [x] Cartas ao Ontem + Contratos de Véspera → missão solo "O correio que entrega ontem" (rank A, nível 13, Metrônomo) — PR #95.
- [x] O Exame da Bússola + A Ordem da Garra de Coral → missão solo "O exame dos cartógrafos" (rank D, nível 4, Aquarela) — PR #96.
- [x] A Arena dos Afogados + O Torneio dos Ecos → missão solo "O torneio da taça rachada" (rank B, nível 10, o Rasgo) — PR #97.
- [x] A Muralha de Névoa + Os Visitantes do Rasgo → missão solo "A muralha de Brumal" (rank S, nível 17, Avesso) — PR #101.
- [x] O Barco dos Sonhos + O Assalto em Camadas → campanha em grupo "A Caravana do Sono Lento" (rank B, nível 10, 2 noites, Relento), em `app/grupo_c10.py` — PR #103.
- [x] A Noite do Mercado + A Vila do Sal Cinza → campanha em grupo "A Feira que Virou Pedra" (rank C, nível 7, 2 noites, Véspera) — PR #104.
- [x] A Mina dos Ecos + O Passo das Pedras → campanha em grupo "A Serpe Debaixo da Prata" (rank A, nível 13, 2 noites, Cinzário) — PR #105.
- [x] O Viveiro da Aquarela + O Vale das Névoas Paradas → campanha em grupo "O Viveiro que Apagou o Vale" (rank D, nível 4, 2 noites, Aquarela) — PR #106.
- [x] As Seis Gemas do Rasgo + O Preço da Forja → campanha em grupo "As Seis Lentes do Rasgo" (rank S, nível 17, 2 noites, o Rasgo) — PR #107.

Peças planejadas no mapeamento (Fase 4 do plano de 10/12; nomes de trabalho, nossos e sem litoral):
- [x] Saga D "As Fendas do Chamado" (A27 + J04), para o Ascendente Solitário: 6 atos do nível 3 ao 6 no Relento de Véspera, 6 criaturas no bestiário, as Vestes do Chamado (só por história) e o gancho para "O ninho raso do Avesso", em `app/saga_fendas.py`. As 7 pinturas (capa e atos) entraram no PR #244 — PR #132.
- [x] Saga C "Os Herdeiros do Inverno Parado" (L03 + L05): 6 atos do nível 5 ao 8 nas montanhas do Gume e no Vale Parado, 6 criaturas no bestiário, o Avental da Têmpera e a Lasca da Brasa que Não Esfria (só por história) e o gancho para "A Coroa de Ferrugem", em `app/saga_herdeiros.py`. As 7 pinturas (capa e atos) entraram no PR #244 — PR #136.
- [x] Saga B "Os Quatro Mestres Antes do Ocaso" (A36 + J01), em `app/saga_mestres.py` — PR #234.
- [x] Saga A "A Companhia que Bebe a Terra" (J02 + J15), em `app/saga_seiva.py` — PR #235.
- [x] Saga A "O Dia em que Véspera Caiu" (A09 + L09), em `app/saga_queda.py` — PR #236.
- [ ] Saga S+ "A Descida das Sete Cobranças" (A26 + L00), só com a Ascensão.
- [x] Campanha E "As Provas dos Novatos" (A06 + A07): 2 noites no nível 2, na Guilda do Arremate e na Ponte Velha do Relento, 5 criaturas no bestiário, o Apito de Turma e o gancho para "As Fendas do Chamado", em `app/grupo_provas.py`. Faltam as 3 pinturas (capa e noites), assunto separado — PR #133.
- [x] Campanha C "O Festival das Academias" (L04 + A18): 2 noites no nível 6, no Largo do Relento em Véspera, 4 criaturas no bestiário, a Insígnia de Calouro Rachada e o gancho para "A estalagem dos nomes riscados", em `app/grupo_festival.py`. Faltam as 3 pinturas (capa e noites), assunto separado — PR #137.
- [x] Campanha B "A Torre das Cartas Vivas" (A02 + A28), em `app/grupo_topo.py` — PR #233.
- [x] Campanha A "A Semente que Cobra" (J06 + A32), em `app/grupo_topo.py` — PR #233.
- [x] Campanha A "Os Salões do Avesso de Alguém" (J10 + L12), em `app/grupo_topo.py` — PR #233.
- [x] Campanha A "As Horas Vazias do Areal" (A05 + a obra Dororo), em `app/grupo_topo.py` — PR #233.
- [x] Campanha S "A Rachadura na Bigorna de Mundos" (J05 + L10), em `app/grupo_topo.py` — PR #233.
- [ ] Campanha S+ "A Praça do Patíbulo" (A12 + A21), pode entregar a Sétima Porta; só com a Ascensão.
- [x] Contrato C "O Pedágio da Vila Seca" (A10 + a obra Mulan) — PR #242.

Depois das 15 peças, a lacuna do alvo fica toda no topo: 2 sagas S, 1 campanha S, 6 missões A, 3 missões S, 3 contratos A e 3 contratos S (mais 2 missões e 2 contratos S+). As 6 missões A, as 3 missões S e a campanha S (A Fiandeira Atrás das Linhas) saíram no plano de 15/12 (seção 5w). Ela sai das 102 obras que rendem arco (Fase 5). Ideia de sistema, não roteiro: J17 (casa, baú e colheita).

### 8. Plano de 15/12: tela de jogo única e bugs do playtest
- [x] Destravar o `main`: a tela do duelo e os perfis saem da primeira tela; teto de 244 para 240 KB — PR #265.
- [x] Fase 0: a mesma tela de jogo na missão, na saga, na campanha em grupo e no duelo (`static/tela-jogo.js`). Painel do herói com Missão (ou Duelo), Mochila, Técnicas (com custo em PE e "Usar") e Diário; faixa Mapa · Missão · Mochila · Técnicas · Diário no celular; espaço do mapa reservado onde o modo não tem mapa; PV dos inimigos e ordem da rodada no grupo; poção pela tela no grupo; equipamento travado em combate; duelo com os próprios consumíveis (ação bônus, não passa a vez) e Fúria e resistências na defesa; Inspiração Heroica pelo SRD 5.2 (rerrola depois do dado e vale o novo; o classificador não gasta sozinho); "Outros bônus" por origem; Treino sem XP — PR #267.
- [ ] Fase 1b: bugs do playtest (lista do plano).
- [x] Fase 1c: os 24 bugs do playtest pós-deploy de 15/12. Campanha em grupo conclui e paga (com Fragmento na ranqueada); técnicas iguais em toda tela; mapa ao lado da narração em 1920; PV temporários à vista e absorvendo; poção pelo texto e Inspiração no grupo e no duelo; inimigo caído à vista; saguão atualizado ao voltar e PV único; dano nomeado e itemizado; texto sem lacunas nem `<estado>`; NPC que fala entra no painel; falha dá só pista parcial; duelo com Diário, equipamento real e Fúria sem teste; voz com Pausar/Parar no duelo e no grupo. Cada bug com teste próprio; playtest de aceitação nos 4 modos — PR #274.
- [x] Fase 1d+1e: freio da progressão (XP −40%, teto diário por faixa, XP proporcional aos turnos, simulação no PR), lendários mais raros e uma vez por herói, campanha em grupo que pausa e retoma, contador único de turnos, duelo ranqueado com a ficha real e janela de nível, e os bugs da Frente A com teste próprio; imagens que faltavam e as fora do padrão refeitas — PR #286.
- Fase 2 (18/12): correção, arco de sessão e nota jogada. Um PR para a fase, frentes na ordem, teste por item.
  - [x] Frente A (itens 1–14): técnica sem alvo pergunta "em quem?" e nunca puxa inimigo de fora; Inspiração depois do ataque que errou ("2 → 7 (+5)"); marcos na ordem do evento com "pulado"; Diamantes com origem; treino e Arena com a ficha equipada e aviso de nivelamento; "2º ataque" com rolagem própria; "você não aprendeu X" sem gastar a vez; "Outras Vias" agrupadas; topo fresco no lobby; decisão só credita depois da escolha; painel de NPCs sem duplicar e com a criatura em cena; texto sem dicionário bruto nem palavras coladas; registro do duelo coerente (bônus rolado, Fúria +2 e "X → Y (resistência)", número em branco barrado); Prova com caixa compacta em 1366×768, "2 ataques" no cartão e Boneco sem crítico nem o +2 fantasma — PR #287.
  - [x] Frente B (15–18): marco só pela ação no lugar dele (nada de brinde no fim de outro evento); chefe só depois de pista, conversa ou escolha, e o atalho direto avisa e cobra PV à vista; as 37 missões solo com uma escolha consequente escrita à mão (efeito do motor, Diário e eco "Porque você…" na tela de recompensas), oferecida já na abertura (primeira escolha em até 3 turnos, teste jogado pela API) — PR #287.
  - [x] Frente C (19–21): tela de recompensas com revelação por raridade (comum → mítico, nome, origem e o que muda na ficha), XP, Runas e Diamantes contando até o valor final com a origem, crítico com selo pequeno e tom curto que não cobre narração nem controles, subida de nível com momento próprio (Vida, PE, círculo de técnicas, atributo); sons gerados no aparelho, baixos por padrão, com "Silenciar os sons" no menu — PR #287.
  - [x] Frente D (22–24): Diário da Guilda por mesa (pistas, decisões, NPCs conhecidos e marcos, gravado pelo motor, compartilhado entre os atos da saga, relido pelo narrador a cada turno e na aba Diário); conferência narração × motor ampliada (alvo do golpe, inimigo caído que volta a atacar, PV dito na prosa, poção que não existe, decisão já tomada perguntada de novo), com reescrita ou cena segura antes de exibir; reputação e infâmia por herói que passam de uma missão para outra (preço da Guilda de 10% a 25%, NPC que lembra, recusa, fuga, guarda e recompensa pela cabeça registradas); romance adulto só até o fade-to-black, não-consentimento recusado na saída; termo de conduta com aceite gravado por versão, no cadastro e no próximo login, sem o qual o turno é recusado — PR #287.
  - [x] Frente E (25–27): "Jogar agora" com três heróis prontos (Marcial, Arcana e Fé) que viram personagem normal e, no mesmo toque, abrem a primeira cena da Prova; Prova em até 6 turnos (Boneco em 3 rodadas) que fecha com recompensa e o convite da Guilda ("Ver os contratos"); recompensa diária de retorno (Runas, 20% de uma missão do rank, uma por dia, com a Moldura do Assíduo no 7º dia seguido) e convite de amigo por link (Conjunto do Companheiro para os dois quando o amigo conclui a primeira missão, uma vez por amigo); nada se compra nem dá poder — PR #287.
  - [x] Frente F (28–29): tons curtos gerados no aparelho (acerto, crítico, recompensa, item raro e subida de nível, cada um com menos de 1 s), ligados em volume baixo, com "Silenciar os sons" no menu e sem bloquear a leitura; o mapa pulsa uma vez no marco que o motor acabou de cumprir e no lugar onde o herói chegou, e o marco ultrapassado aparece "Pulado" — PR #287.
  - [x] Frente G (30–32): prefixo fixo do narrador idêntico em todo turno e todo herói (a nota da saga do árbitro saiu do prompt de sistema; o roteiro e a ficha vêm logo depois, para o cache cobrir também esse trecho); resumo corrido de até 120 tokens quando o Diário da Guilda está no contexto, com pistas e decisões sem teto no Diário (nada some depois de 30 turnos); turno simples no gpt-oss-20b e cena, escolha, marco, clímax e desfecho no 120b, com a reescrita sempre no melhor; cartão "Tokens por turno" no ADM Narrador (total, em cache e o que conta no limite, por modelo e nos 7 últimos dias, lendo o `cached_tokens` do Groq); replay fixo de 20 turnos (`scripts/medir_tokens.py`): −36,5% do que conta no limite por turno (−64% no 120b), com o total igual — PR #287.
  - [x] Correção pós-playtest de 19/12, Fase 0 do Plano Master: hotfix A1 (a ação recusada pelo termo de conduta abre o modal na hora, o aviso de bloqueio traz "Ler e aceitar o termo" e o aceite destrava a mesma ação, sem recarregar) e o dado como peça única (a face do dado é o número grande, o total fica ao lado, o resultado aparece num lugar por vez, a linha do motor da sua rolagem sai do registro ao vivo, a mesa não é mais caixa dentro de caixa, palco mais baixo e teto de 6 s na animação) — PR #291.
  - [x] Fase 1 do Plano Master: importador de missões (`scripts/gerar_missao.py`): uma missão adaptada em YAML vira todas as superfícies do jogo (roteiro como dado em `data/missoes/`, mapa, banners, bestiário, ganchos, mapeamento, licenças e ícone), com validação embutida, idempotência e o molde unificado (mesa até 8, escolha votável, crédito de marco pelo motor, ameaça invencível, caça); prova com a Missão 02, "O Labirinto dos Espelhos Quebrados" — PR #292.
    - [x] Missão 04 do pacote, "A Caverna dos Cogumelos Cantores" (rank E, nível 2), só pelo importador (entrada YAML, besta nova Madre Esporácia, mapa Grutas do lago luminoso), na sessão cronometrada da conta 3 — PR a abrir pelo Caju (`caju/missao-cronometrada-1`).
  - [x] Fase 4.1 do Plano Master: painel Aventuras único (Para jogar com portas-filtro Missões / Guilda / Sagas, Em andamento e Histórico); missões, contratos, sagas e campanhas num lugar só; somem as abas Saga e Missão (PR #296).
  - [x] Redesenho de Heróis e Técnicas (pedido do Erick, 19/12): Heróis em mestre-detalhe no computador e um cartão inteiro por vez no celular; recompensa e convite no fim da coluna dos heróis, sem o vão gigante; nenhum botão de missão em Heróis (saem o "Continuar" do topo, o "Jogar" do cartão e o "Próximo passo"); Técnicas sem caixa dentro de caixa, filtros e detalhe sem corte, uma seta de voltar só no celular; `scripts/ux/checar-herois-tecnicas.mjs` no CI — PR #298.
  - [x] Limpeza da tela do herói (pedido do Erick, 21/12): o painel não repete nome e classe; a faixa da Guilda sem o título (o nome oficial segue decisão do Erick, nada renomeado), com status e botões; a barra do herói só com Inventário, Técnicas e Ficha, do mesmo tamanho; apagar virou uma lixeira em cada cartão, sempre com confirmação; sem a linha vertical entre "Seus heróis" e o painel — PR #357.
  - [x] Tela de carregamento com a identidade do jogo (sugestão do Samuel, testador, 22/12): um componente só, com o d20 do ícone oficial rolando com brilho dourado e uma frase de clima sobre o fundo escuro, na abertura (sem o login piscar nem tela vazia) e nas trocas de tela que buscam dados (missão, mesa em grupo, duelo, Loja, login); só aparece depois de 300 ms, some com fade e sai sozinha no teto de 12 s; `scripts/ux/checar-carregando.mjs` no CI — PR #438.
  - [x] Ícones pintados das técnicas na Árvore (aprovação do Erick, 23/12): 83 ícones da família FLUX.2 (Fé, Grimório, Rancor, Fôlego e 4 da Energia, casamento provisório) no nó da teia e na carta, no herói e na missão; nó sem arquivo segue com o selo desenhado; correção de arte = trocar o arquivo com o mesmo nome (`docs/fases/fase-icones-tecnicas-arvore.md`) — PR #580.
  - [ ] Ícones das 126 técnicas que faltam (125 não geradas + `energia_barreira`), mesma família, mesmo caminho.

### 7. Obras com ficha estudada (8 de 278) — o resto segue sem ficha
Com ficha: Black Clover, Jujutsu Kaisen, Hellsing, Naruto, One Piece, Dragon Ball, Bleach, Hunter x Hunter.
Sem ficha: as outras 270 obras. Ficha nova só vira arquétipo novo onde falta de verdade no motor — o resto é composição do que já existe.

## Regras para o Claude ao usar este arquivo

1. Ler este arquivo antes de propor qualquer conteúdo novo.
2. Nunca propor algo que já está na seção "O que já existe".
3. Ao entregar um item, marcar `[x]` aqui no mesmo PR e citar o número do PR.
4. Se um item ficar desatualizado (ex.: um arco virou saga), atualizar a lista no mesmo PR.
5. Regras invioláveis do projeto continuam valendo: servidor é o juiz, IA só narra, SRD 5.2, raridade não multiplica poder, Diamantes só cosmético, nomes originais (máximo 1 em 5 com vocabulário de mar/litoral), um PR por fase, plano aprovado antes de codar, nunca mergear sem o Erick dizer "pode subir".
