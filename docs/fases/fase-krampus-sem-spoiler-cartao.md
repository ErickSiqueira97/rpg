# Krampus sem spoiler no cartão, no painel e no banner (23/12)

Pedido da Sasa (23/12): em "Os Sinos da Noite Longa", sinopse, cartão da missão, painel e banner não podem entregar o
que a missão revela jogando: o chefe final, o jeito de enfraquecê-lo e uma recompensa que conta a noite antes da hora.
**Só texto e apresentação**: nada muda no motor da couraça (`app/mesa_couraca.py`), na escala por nível
(`app/mesa_escala.py`) nem nos elos (`COURACA` em `app/grupo_krampus.py`).

É a continuação do #399 (objetivo profundo só se descobre na Caçada), na mesma régua: texto de jogador provoca, não
explica.

## O que vazava e o que ficou no lugar

| Onde | Antes | Depois |
| --- | --- | --- |
| Cartão, "Chefe final" | "Chefe final: o Krampus" | "Chefe final: desconhecido" (`CampanhaGrupo.chefe_publico`) |
| Sinopse do cartão (`KRAMPUS.objective`) | "Dizem que ferro não o fere e que ele sempre volta" | "Cada taverna conta a lenda de um jeito, todas juram que ele sempre volta" |
| Banner do cartão e da noite | a pintura `grupo-krampus.webp`, com o rosto dele enchendo a capa | a gravura da vila na noite (sino, lua, candeia; paleta cinza) |
| Marcos no payload do cartão | "A couraça de elos do Krampus rompida", "O Krampus superado" | os objetivos neutros do mapa (`CampanhaGrupo.marcos_pelo_mapa`) |
| Painel Missão da mesa, desde a rodada 1 | "Enfrentar o Krampus no Círculo de Correntes · falta: superar o Krampus" | "Descobrir o que espera no centro do Círculo de Correntes · falta: chegar ao centro do Círculo e encarar o que espera lá" |
| Item do prêmio (catálogo público `/api/itens`) | "caiu da corrente do Krampus quando a couraça rompeu … toca quando alguém faz uma coisa boa" | "trazido da noite mais longa de Vau das Candeias … às vezes toca sozinho, uma vez, e quem passou aquela noite sabe por quê" |

## Quando o nome volta

O marco do chefe no painel e no nó do mapa usa a revelação que o #399 criou (`pendenteRevelado` + `revelaQuando`):
depois da cena de observação (`correnteRevelada`, a linha "o Krampus cambaleia"), o painel diz "Enfrentar o Krampus no
Círculo de Correntes" e o falta do motor ("superar o Krampus"). O falta guardado é um campo novo do mapa
(`faltaPendente`, lido por `app/mapas.falta_guardada`).

## A pintura

`grupo-krampus.webp` continua registrada em `IMAGENS` (arquivo e licença ficam), mas está em `PINTURAS_GUARDADAS`: o
banner não a manda. Onde ela aparece depois da revelação (fim da campanha, sala de quem venceu) fica para a mesa decidir.

## O que fica, com o motivo

- Título "Os Sinos da Noite Longa", lugar e duração: clima, não revelação.
- Resumo da noite (`ROTEIRO.objective`): já era o texto neutro do #399.
- Nome do item ("Sino da Noite Longa") e o selo "Quem Ouviu os Sinos": não contam nada da noite.
- Lendas do Krampus na vila, bíblia do mestre, ganchos pós-jogo e bestiário (só depois do encontro): dentro do jogo
  ou depois dele.

## Provas

`tests/test_krampus_sem_spoiler.py`: cartão sem o chefe, sem o método e sem a pintura; as outras campanhas seguem com a
pintura, o nome do chefe e os rótulos; marcos neutros; recompensa neutra no catálogo público; painel da rodada 1 sem o
nome; painel com o nome depois da cena de observação; marco cumprido sem falta.
