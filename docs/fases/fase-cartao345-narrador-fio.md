# Cartão 345 · BLOQUEADOR: o narrador perde o fio de novo (reteste do 329 falhou depois do #746)

Branch `caju/cartao345-narrador-fio`, base main `e3406a2e`, PR #752 (draft). Conta 3. Sem merge.

## O caso (Quati, 30/12, caça solo A–S)

Na Longa Geada de Vau das Candeias (evento Grimdale), a frase livre "ataco golpe direto" virou o atalho do chefe com
spoiler; a matilha sumiu; Gerlo teleportou; os objetivos seguiram "em falta" depois do sucesso. O cartão pede as três
pernas juntas: conversão da ação livre, persistência de NPC/grupo e baixa de objetivo.

## O que o 329 (#746) já corrigiu e não se repete aqui

O histórico do narrador guardava só o começo de cada cena; agora guarda o fim. Isso é o fio entre turnos do texto.
O 345 não é texto perdido: é o motor convertendo a ação para o lugar errado (ver causa raiz).

## Checkpoint (fonte da verdade)

- [x] 0. Leitura da evidência (329, 290, 326, 321) e do conteúdo da Geada
- [x] 1. Reprodução determinística pela API na main e3406a2e
- [x] 2. Causa raiz nomeada com a reprodução
- [x] 3. Correção no motor (commits c13b55e7, 8d3bdf27, 0344c2ad e o da catraca)
- [x] 4a. Testes do cartão: 15/15; na main e3406a2e 12 reprovam e os 3 guardas passam
- [x] 4b. Vizinhança: lote 1 (40 arquivos do alvo/chefe/presença/marcos/importador) com 2164 passando e 1 contrato
  ajustado (abaixo); lote 2 (14 vizinhos diretos) com 230 passando; `test_conclusao_missoes.py` 17/17
- [x] 4c. Suíte inteira local no código pré-rebase (sem a jornada da Guilda): 7650 passaram e 126 foram pulados.
  Só `test_carga` reprovou (p95 de 58 s contra o teto de 30 s, a flake de carga da VM)
- [x] 4d. Rebase sobre a main fd276212 (7 PRs novos, entre eles o #745/326), limpo; pós-rebase, 59 arquivos (vizinhança,
  testes dos PRs novos e o do cartão) com 2444 passando
- [x] 4e. CI do head 372f82fd (pré-rebase): `python 3.12 · grupo 1` e `python 3.13` vermelhos, falha REAL desta frente.
  A jornada da Guilda (que a vizinhança local tinha deixado de fora) reprovou: na rotina do Recado do Cinzário, "Ataco
  Arquivista Chamuscado" (o nome real do Vulto de luvas queimadas, que fica na Tocaia) deixou de alcançar o chefe,
  porque `chefe_longe` só reconhecia o nome do mundo e o codinome. Correção na causa: o nome real que o jogador
  escreve também chama o chefe (`passo_da_cena._nomeado`), com teste de guarda. Jornada 3/3, cartão 16/16,
  conclusão 17/17. O conector não entrega o log do job (`get_job_logs` fora do conjunto de leitura)
- [x] 5. Gates: `ruff check app tests scripts` e `python scripts/catraca.py` verdes (mypy do motor: 0 erros)
- [ ] 6. Push (SSH, head no remoto), PR #752 draft aberto pelo conector, corpo final enviado; CI do head a ler
- [ ] 7. Resultado em `conta3-345-resultado.md`

## Reprodução (main e3406a2e, pela API, narrador roteirizado da Geada, d20 fixo em 15)

Abertura → "Sigo para Orla do bosque na bruma…" → "ataco golpe direto" três vezes. O árbitro devolve ataque de Força
(com e sem alvo "lobos da matilha", o resultado é o mesmo):

- golpe 1: `🧭 Atalho direto a Rimo-Pardo: você ainda não tem pista…` — o motor nomeia o chefe, cujo objetivo ainda é
  "Seguir a trilha até onde ela termina" (spoiler), e o golpe na matilha não rola nada;
- golpe 2: `Atalho aceito: −1 PV` + `Você inicia o combate contra Rimo-Pardo` **na Orla do bosque**; o cervo entra no
  painel como presente, ataca com vantagem e o herói cai a 0 PV;
- nos três: `matilhaRepelida = False` e `Falta: romper o cerco da matilha` depois do golpe que acertou;
- o narrador recebe, na casa e na orla, "Gerlo Cardo, o lenhador-guia (fora de cena)" e "NPCs presentes: nenhum",
  embora a abertura mande abrir com Gerlo na porta, com as raquetes, para guiar o herói.

## Causa raiz (uma só, nas três pernas)

O roteiro declara fatos da cena que o motor nunca pôs no estado. Por isso o motor resolve a ação livre contra listas
globais (todos os inimigos, `locais` fixos), e não contra a cena atual (o local e o passo da vez):

1. **Conversão.** A matilha não é inimigo do estado, é um marco `teste_do_motor` (o portão do importador já acusa na
   Geada: "o único combate é o chefe"). `_combat_target` (`app/engine/acao_vida.py`), fora de luta, com um único
   inimigo vivo e um ataque com qualquer complemento ("golpe direto" casa `has_target`), chama `_start_fight` contra
   ele, esteja onde estiver. O chefe fica na Clareira do Altar de Gelo (`story._local_do_inimigo`), mas o golpe na orla
   puxa o cervo para a orla e o aviso do atalho entrega o nome dele.
2. **Baixa.** `teste_do_motor` é, pelo contrato do importador, "o motor marca com um teste de perícia rolado no
   servidor" (`scripts/gerador/entrada.py`), e o portão recusa crédito que "ficaria esperando o narrador". O motor,
   porém, nunca lê o crédito: a baixa de marco narrativo só sai se o narrador mandar `marcos` (ou, desde o 290c, se o
   marco for "de andar"). E o golpe é rolagem `ataque`, que `progresso_do_turno` nem conta como teste. 4 missões, 7
   marcos dependem disso (Geada, Caverna dos Cogumelos, Labirinto dos Espelhos, Minas do Rei sem Sombra).
3. **Presença.** Gerlo tem duas verdades de lugar: a abertura o põe ao lado do herói; o ator só conta presente pelos
   `locais` fixos (campo de neve, garganta, altar). Na casa e na orla ele está "fora de cena" para o narrador (e a trava
   de presença do 326 recusa a prosa que o mostra); no campo de neve ele surge sem evento nenhum. O guia some e
   reaparece: é o teleporte.

## Correção (no motor, para todas as missões; a Geada só ganhou um dado)

- `app/engine/passo_da_cena.py` (novo):
  - `chefe_longe`: o chefe em outro ponto do mapa (`story._local_do_inimigo`) não é alvo de golpe que não o nomeia no
    próprio texto. O alvo que a IA preenche não conta (no caso, o árbitro pode mandar `alvo: "Rimo-Pardo"`).
  - `golpe_no_passo`: fora da luta, no lugar de um passo de obstáculo físico (molde `exploracao` + crédito
    `teste_do_motor`), o golpe vira o teste do motor desse passo (Atletismo, ou a perícia do marco), com
    `marcoTentado`. Golpe que nomeia uma pessoa da cena (NPC ou ator, como Gerlo) fica como está.
  - `credita_passo`: o marco `teste_do_motor` dá baixa no motor quando o teste vencido é o do passo (`marcoTentado`)
    ou a ação cita o passo e o teste avança (`marco_acao.avanca`). A abertura, a falha e os marcos de outro crédito
    (as marcas da Geada, por pista) não mudam.
- `app/engine/acao_vida.py::_combat_target`: filtra o chefe longe; sem ninguém ao alcance, "Não há inimigo ao seu
  alcance aqui. Nada foi rolado." (sem o nome do chefe).
- `app/engine/resolve.py::_ler_intencao`: chama `golpe_no_passo` logo depois de `ataque_declarado`.
- `app/story.py::validate_narrator_patch`: chama `credita_passo` ao lado de `_marco_pelo_teste`.
- `app/engine/acao_testes.py`: a rolagem guarda `marcoTentado` (junto do `motivoCd`, num `update` só).
- `app/dados_missoes.py::marcos_do_molde`: tipo e crédito de cada marco, como o molde declara.
- Presença: `app/engine/npcs.acompanha` + `em_cena`, `app/engine/objetos._ator_na_cena` e
  `app/memory.sincronizar_presenca`. O ator com `acompanha: true` está em cena onde o herói estiver, da abertura em
  diante, e só sai por evento do motor (a fuga). A entrada dele em `world.npcs` anda junto.
- Importador (`scripts/gerador/entrada.py`): `acompanha` é booleano; a abertura que nomeia um NPC exige a casa de
  entrada nos `locais` dele ou `acompanha: true`. Das entradas do importador, só a Geada caía nisso.
- Geada: `acompanha: true` no Gerlo (YAML e o JSON gerado, mesmo formato do gerador).

## Roteiro para a prova jogada (trio QA)

Conta nova, solo, A Longa Geada de Vau das Candeias (evento Grimdale), qualquer tela:
1. Abertura: Gerlo está na porta com o herói. Clique em seguir para a Orla do bosque: Gerlo segue junto.
2. Na orla, escreva `ataco golpe direto`. Esperado: uma linha `🎲 Atletismo (Força) … vs CD …`, nenhum aviso de atalho
   e nenhum nome do chefe. Com sucesso, a linha "Falta" passa ao campo de neve e o Diário dá a matilha como feita.
   Com falha, a matilha continua sendo o passo e dá para tentar de novo.
3. Escreva `ataco golpe direto` outra vez, já sem a matilha: "Não há inimigo ao seu alcance aqui. Nada foi rolado."
4. Siga até a ponte de gelo e atravesse: o passo da garganta dá baixa no mesmo turno.
5. Gerlo aparece como presente em todas as cenas até o altar; ele não some nem surge do nada.
6. Guarda: na orla, `Ataco Rimo-Pardo` (nome escrito pelo jogador) ainda mostra o aviso do atalho com custo.
Reprodução automatizada: `tests/test_cartao345_passo_da_cena.py` (narrador roteirizado, d20 fixo).

## Divergências nomeadas

- **Contrato de teste ajustado, não afrouxado:** `test_conclusao_missoes::test_ataque_com_alvo_acorda_o_unico_inimigo_mas_nao_um_npc`
  exigia que "ataco a figura encapuzada", na Entrada do mercado, puxasse o chefe do Livro-caixa dos Becos dos fundos.
  É o defeito do 345 em outra missão. O contrato inimigo × NPC segue igual; o teste agora afirma que de longe nada é
  puxado e que, nos Becos, o golpe descrito acorda o chefe.

- A matilha segue sendo um teste do motor, não uma luta por rodadas: é o desenho declarado da Geada (fase do Grimdale,
  divergência 2). Uma luta de capanga no solo é o item 2 da auditoria do motor, fora daqui.
- Não houve relatório do Quati no workspace além do cartão; a reprodução parte das frases do cartão. "Gerlo teleporta"
  foi lido como a presença que some na vila e na orla e reaparece no campo de neve (o que o estado mostrava); o
  trio confirma na prova jogada.
- Achado irmão, fora desta frente (registrado): na *Palavra que o Comendador Levou* (missão escrita à mão, não passa
  pelo importador), a abertura põe a secretária no quarto, mas os `locais` dela não incluem o quarto. É a mesma
  contradição do Gerlo. Corrigir é dado daquela missão (`acompanha` ou o local), e decidir é da mesa.
- O `emCena` dos atores continua "pegajoso" (quem entrou em cena segue presente nas cenas seguintes). Na Geada isso
  não aparece mais (Gerlo acompanha de propósito). Mudar a regra para todos mexe em fuga e achados de dezenas de
  missões e pede frente própria.
- `catraca --gravar` não foi rodado: dos 4 ganhos que a catraca aponta, só um é desta frente (`acao_testes._check`).

## Hipótese inicial (provada acima)

`_combat_target` (`app/engine/acao_vida.py`): fora de luta, com um inimigo registrado só (a besta da missão, o
chefe) e um ataque com qualquer complemento ("ataco golpe direto" casa `has_target`), o motor chama `_start_fight`
contra o chefe, de qualquer ponto do mapa. A matilha não é inimigo do estado (é marco `teste_do_motor`), então o
golpe na matilha vira golpe no chefe.
