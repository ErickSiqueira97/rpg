# Equipamentos, armaduras e efeitos

Descreve só o que está implementado (E4a). Conjuntos, aprimoramento e aparência vêm nas próximas entregas.

## Slots

Arma corpo a corpo, arma à distância, escudo, armadura (peitoral), cabeça, mãos, pés, manto e acessório. Item na mochila não vale nada; só o que está equipado conta.

## Proficiência (SRD 5.2, por classe equivalente)

| Classe | Armas | Armaduras | Escudo |
| --- | --- | --- | --- |
| Espadachim, Sentinela | simples e marciais | leve, média, pesada | sim |
| Furioso, Caçador | simples e marciais | leve, média | sim |
| Sombra | simples; marciais com acuidade ou leves | leve | não |
| Punho de Aura | simples; marciais leves | nenhuma | não |
| Alquimista, Invocador, Devoto | simples | leve, média | sim |
| Artífice | simples (+ besta pesada do kit) | leve, média | sim |
| Cozinheiro de Batalha | simples | leve, média | não |
| Exorcista, Ídolo | simples | leve | não |
| Grimorista, Desperto | simples | nenhuma | não |

Sem proficiência, o servidor não deixa equipar e a tela mostra o motivo. Armadura pesada também exige a Força mínima do SRD. Os kits iniciais de todas as classes continuam equipáveis. Peças mágicas (manto, botas, luvas, anel) não exigem proficiência.

## Arma inicial (criação livre, Fase 2)

A arma inicial é sugestão da classe, não sentença. Na revisão da criação o jogador escolhe entre as opções da classe (`ITEM_INICIAL_OPCOES` em `app/engine/equipment.py`), todas equipáveis pela proficiência dela; o servidor recusa qualquer outra (`validar_item_inicial`).

| Classe | Sugerida | Outras opções |
| --- | --- | --- |
| Espadachim | espada longa (rapieira com Agilidade > Força) | rapieira, espada curta |
| Furioso | machado grande | espada longa, maça |
| Sentinela | espada longa | maça |
| Caçador | rapieira e arco longo | espada curta e arco curto |
| Artífice | besta pesada | besta leve |
| Sombra | espada curta e adaga | rapieira, adaga |
| Cozinheiro de Batalha | frigideira | adaga |
| Punho de Aura | **mãos livres** (Artes Marciais) | bordão, espada curta |
| Conjuradores (as demais) | bordão, na mochila | adaga, maça |

- O Punho de Aura não recebe mais adaga: o golpe já usa o dado de Artes Marciais com ou sem arma, e a adaga só fazia o "Atacar" dizer "com uma adaga".
- Um arquétipo pode sugerir outra opção da classe com `kit.arma` (id da opção); `validar()` acusa se não for opção da classe.
- O kit continua sendo entregue uma vez só (`kitInicial`): fichas antigas ficam com o que já têm.

## CA

Uma conta só (`armor_class_breakdown`) para a ficha, o combate e o duelo:

- **Armadura vestida** (SRD 5.2): leve = base + Agilidade; média = base + Agilidade (máx. +2); pesada = base, sem Agilidade.
- A armadura **não soma** com a proteção da classe: vale a melhor das duas.
- Escudo soma (+2 do broquel), exceto na Sentinela, cuja base já inclui escudo.
- Efeitos de CA dos itens somam; tudo respeita o teto de CA do nível.

Armaduras à venda (preço do SRD): couro, couro batido, gibão de peles, camisão de malha, peitoral de aço, meia-armadura, cota de malha e placas. As categorias arcana e especial existem no catálogo, mas ainda sem itens.

## Armas do SRD (Etapa 2, Parte A)

O jogo tem as 37 armas do SRD 5.2.1 (menos a lança de montaria, que ficou de fora com o combate montado): as 12 de
sempre e as 25 de `app/engine/itens_srd_armas.py`, com dado, propriedades e maestria do SRD. Todas estão na Loja do
Porto pelo custo do SRD em ouro (o que custa prata ou cobre sai por 1 Runa).

- **Simples**: clava, clava grande, foice, machadinha, martelo leve, azagaia, lança, dardo e funda.
- **Marciais**: machado de batalha, mangual, maça-estrela, martelo de guerra, picareta de guerra, cimitarra,
  tridente, marreta (2d6), lâmina de haste, alabarda, pique, chicote, zarabatana (fere 1), besta de mão, pistola e
  mosquete.
- **Alcance** (lâmina de haste, alabarda, pique e chicote): na zona perto, o golpe é com a arma de haste mesmo com
  uma arma à distância equipada (`combat._arma_da_zona`). Sem Alcance, fora do corpo a corpo vale a arma à
  distância, como antes.
- **Recarga** (zarabatana, besta de mão, pistola e mosquete): só texto na ficha; o jogo já resolve uma ação por
  mensagem. A munição continua sem contagem.
- Na loja, as armas de haste ficam no gênero "Lanças e hastes"; machadinha, machado de batalha, maça-estrela e
  picareta de guerra em "Machados e maças"; funda, dardo e armas de fogo em "Arcos, bestas e fundas".

## Frascos e venenos (Etapa 2, Parte B)

Consumíveis da Loja do Porto (aba Alquimia, pelo custo do SRD em ouro), em `app/engine/itens_srd_frascos.py`. Usar
gasta um da mochila. O jogador cita o item na ação da luta e o motor resolve em `app/engine/itens_frasco.py`, com o
mesmo resolvedor dos itens de uso por missão; o botão "usar" da mochila recusa e diz como escrever.

- **Arremesso** ("jogo o ácido no lobo"): frasco de ácido (2d6 ácido), fogo de frasco (2d4 fogo), água consagrada
  (2d8 radiante, só em corruptor e morto-vivo), rede (Impedido), bolinhas de ferro (todos na zona: Caído, CD 10),
  estrepes (todos: Lento, CD 15), armadilha de caça (1d4 e Impedido), grilhões (só em quem já está Agarrado,
  Incapacitado ou Impedido) e os venenos de nuvem e contato: fumaça de raiz queimada (3d6 e Envenenado), pó da
  cegueira (Cego), névoa do sono, muco paralisante e óleo do desmaio (Atordoado por 1 rodada). Sem `cd` no item,
  a CD é 8 + Agilidade + proficiência de quem joga, até 17. Sem inimigo à frente, o frasco fica na mochila.
- **Na lâmina** ("passo a peçonha na espada"): veneno simples (+1d4, sem salvaguarda), peçonha de serpente (CD 11,
  3d6), ferroada de aranha (CD 13, Envenenado), veneno de serpe alada (CD 14, 6d6) e veneno do verme roxo (CD 17,
  6d6). Vale nos próximos 3 acertos cortantes ou perfurantes; salvaguarda de Vigor, metade do dano se passar.
- **Antídoto**: bebido pelo botão, tira Envenenado e dá +2 nas salvaguardas de Vigor até o fim da missão.
- Tetos dos itens: até 6 dados, CD 17, 3 rodadas. O sono e a paralisia do SRD viram Atordoado, porque no motor de
  hoje Inconsciente e Paralisado não tiram a vez de um inimigo.

## Ferramentas e aventura (Etapa 2, Parte C)

Itens da aba Aventura da Loja do Porto (pelo custo do SRD em ouro, mínimo 1), em `app/engine/itens_srd_aventura.py`.

- **Ferramentas, instrumentos, jogos e focos** (categoria `ferramenta`): o campo `oficio` lista as perícias. Com o
  item na mochila e citado na ação ("abro a fechadura com as gazuas"), o teste de uma dessas perícias sai com
  vantagem (`app/engine/itens_oficio.py`, chamado em `acao_fontes._skill_advantage`). Não se gasta nem ocupa espaço.
  Foco não dá bônus de técnica nem dano.
- **Equipamento de aventura** (categoria `aventura`): o narrador usa em cena, e citar o item conta como abordagem
  nova num obstáculo. Kit de escalada, corda e gancho de escalada (Atletismo), luneta (Percepção) e lupa
  (Investigação) também dão a vantagem. Tocha, lanterna e lâmpada não mudam a regra do escuro.
- **Venenos de copo** (consumíveis com `copo`, aba Alquimia): fora da luta, "ponho o sangue amargo no copo do
  guarda". O motor acha a pessoa da cena, faz a salvaguarda de Vigor e, se falhar, marca `copo` (e `semMentir` no
  soro da verdade), que vai na nota do narrador. Se a pessoa é um inimigo da missão, o dano baixa a vida e a vida
  máxima dele (entra na luta mais fraco, sem começar a luta) e a condição fica nele. Na luta ou sem ninguém na
  cena, o veneno fica na mochila.
- A arte é provisória: gravuras que já existem, por família.

## Efeitos tipados (`app/engine/effects.py`)

| Tipo | Onde o motor aplica |
| --- | --- |
| `ca` (+1 a +2) | CA |
| `salvaguarda` (+1 a +2, um atributo ou todas) | salvaguardas |
| `pericia` (+1 a +5) | testes da perícia |
| `vantagem_pericia` / `desvantagem_pericia` | testes da perícia |
| `resistencia` (tipo de dano) | dano recebido (metade) |
| `bonus_ataque` (+1 a +3) | rolagem de ataque |
| `dano_extra` (1d4, 1d6 ou 1d8) | dano do acerto; conta no limite de 2 fontes extras por turno |
| `uso_por_missao` (1 a 3 usos) | efeito ativo do item, contado por missão (`usar_efeito_item`) |
| `maldicao` (1 a 3 PV) | o item não sai do espaço (nem trocando por outro) e cobra PV a cada rodada de combate |
| `espaco_mochila` (+1 a +10) | capacidade da mochila (hoje a mochila não tem limite, então só vale quando tiver) |
| `revelar_mapa` (1 a 3 usos) | revela o próximo lugar escondido do mapa da saga, contado por ato |
| `iniciativa` (+1 a +2) | rolagem de iniciativa |
| `bonus_dano` (+1 a +3; `distancia: true` só à distância) | dano da arma; soma de todos os itens até +3 |
| `bonus_ataque` com `tecnica: true` | ataque das técnicas (não das armas); soma até +3 |
| `passo_livre` | sair do corpo a corpo não provoca ataque de oportunidade |
| `visao_escuro` | enxerga no escuro como quem tem visão no escuro |
| `atributo_minimo` (valor 19) | o atributo vira 19 enquanto equipado; nunca baixa um maior |
| `sem_critico` | acerto crítico de inimigo vira acerto comum |
| `fecha_feridas` | estável ao cair a 0 PV; descanso curto cura em dobro |

| `imune_condicao` (lista de condições) | a condição não pega (só o herói veste itens) |
| `imune_dano` (tipo de dano) | dano do tipo zera |
| `dano_extra` com `contra`, `tipoDano` ou `qtd` (até 2 dados) | dano a mais no acerto da arma, contra um tipo de criatura do bestiário ou de um tipo próprio; fora do limite de 2 fontes |
| `no_critico` (até 2 dados; `dreno`) | dados a mais no crítico; com dreno, você cura o mesmo |
| `ferida` | o alvo atingido não cura até o fim do combate |
| `reacao` (id de `app/engine/reacoes.py`) | reação do item, uma por rodada (Escudo Apara-Flechas, Anel da Esquiva) |
| `ve_invisivel` | inimigo invisível perde a vantagem contra você |
| `desvia_ataques` | quem ataca tem desvantagem até você ser atingido na rodada |
| `resiste_tecnicas` | vantagem para sair de condição que veio de técnica |
| `atributo_bonus` (+1 a +2) | soma no atributo sem passar de 20 |
| `ca` com `semArmadura` | só vale sem armadura e sem escudo |
| `resistencia` com `"todos"` | resistência a todo tipo de dano |
| `dano_extra` com `distancia` (Parte 3) | só vale no golpe à distância (Aljavas Matadoras) |
| `dano_extra` com `jurado` (Parte 3) | só vale no inimigo jurado pelo uso `jura` (Arco do Juramento) |

Na Parte 4, o uso com `inspiracao` dá Inspiração Heroica, e a reação `encanto_devolvido` corta pela metade o dano de
quem usa técnicas, 3 vezes por missão.

Na Parte 3, o escudo com `soltoNasMaos` vale junto com arma de duas mãos (Escudo que Anda Só); a poção com
`curaTotal` cura toda a vida e zera a exaustão (Poção da Vitalidade); e o livro com `sobeAtributo` dá +2 no atributo
da ficha, até 20, uma vez por livro em cada herói, lido fora da missão pelo botão Estudar (`app/livros_atributo.py`).

O `uso_por_missao` pode trazer o que o uso faz (`app/engine/itens_uso.py`), e o jogador usa citando o item na ação:
`condicao` ou `dano` (`[dados, lados]` até 6 dados, com `tipoDano`) em `alvo` `inimigo`, `inimigos` ou `proprio`;
`salvaguarda` e `cd` (10 a 17; acerto na salvaguarda tira a condição e corta o dano pela metade); `rodadas` (1 a 3);
`pe` (recupera PE como o tônico); `tiraCondicao`; `empurra` (o inimigo sai do corpo a corpo); `eco` (um aliado
curto, com o nome que o item der); na Parte 2, `cura` (`[dados, 4 ou 8, +mod]`, até 4 dados), `vidaTemp` (até 10),
`veInvisivel`, `guardaTecnica` (a próxima técnica de círculo até 3 sai sem PE) e `tabela` (sorteia um de 2 a 6
efeitos); na Parte 3, `jura` (o inimigo da frente vira o jurado até o fim da missão). Poções com `efeitos` aplicam esses efeitos até o fim da missão
(`efeitosTemporarios`), sem acumular a mesma poção.

Itens do plano de poderes que usam estes efeitos: Anel de Cinza Negra (bônus de ataque e maldição), Saco do Contador (espaço na mochila) e a Lâmina do Primeiro Rasgo (dado que cresce com o nível, só para quem tem o feito). Lista completa em `docs/poderes.md`.

Efeito que não está nesta lista é recusado na carga do catálogo. Itens com efeito hoje: meia-armadura, cota de malha e placas (desvantagem em Furtividade), manto de proteção (+1 CA e +1 em todas as salvaguardas), botas élficas (vantagem em Furtividade), luvas de ladrão (+5 em Prestidigitação) e anel de resistência ao fogo (ainda sem fonte de obtenção: reservado para recompensas).

A tela mostra os efeitos, a comparação de CA antes de equipar e o requisito que falta.

## Conjuntos (E4b)

- Definidos em `CONJUNTOS` (`app/engine/equipment.py`). Cada peça diz a que conjunto pertence; o bônus é **cumulativo por quantidade de peças vestidas** (2, 4, 6...) e usa os mesmos efeitos tipados acima.
- O bônus é recalculado das peças equipadas a cada consulta (nunca fica gravado): trocar uma peça liga ou desliga na hora, e cada limiar conta uma vez só.
- Misturar peças de conjuntos diferentes é permitido; ninguém é obrigado a completar um conjunto.
- A carga do catálogo recusa conjunto com duas peças no mesmo espaço, limiar maior que o número de peças ou efeito fora da lista.
- **Vigia da Névoa** (Porto de Véspera, peças raras pela identidade, não pelo número): elmo (+1 Percepção), couraça (armadura média, CA 13 + Agilidade máx. +2), luvas (+1 Atletismo), botas (+1 Sobrevivência), manto (+1 salvaguarda de Percepção) e broquel (+2 CA). Bônus: 2 peças +1 Percepção; 4 peças vantagem em Percepção; 6 peças +1 CA. À venda na seção Relíquias da Loja do Porto.
- A tela mostra peças vestidas e quais bônus estão ativos, na cidade e na missão.
