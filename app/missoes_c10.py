"""Fase C10 (arcos restantes das Referências): missões solo novas, um arco por PR, cada uma misturando duas fontes.

Fontes (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário):
- A estalagem dos nomes riscados: o livro em que quem escreve um nome apaga a pessoa, com o justiceiro que acha que
  só risca quem merece e o investigador que precisa descobrir quem escreve; e a casa de hóspedes de um mundo de
  espíritos onde quem entra esquece o próprio nome e passa a trabalhar para a dona da casa.
Teste do disfarce: ninguém morre pelo livro, não há deus da morte nem detetive rival, não há banho, bruxa nem dragão.
O nome riscado vira trabalho, e quem risca é um escrivão que se acha juiz.
"""

from __future__ import annotations

from app.missions import CATALOG, MissionScript

ESTALAGEM = MissionScript(
    id="missao-estalagem-nomes-riscados",
    kind="missao",
    title="A estalagem dos nomes riscados",
    place="Estalagem do Pavio Baixo, no Cinzário",
    objective=(
        "Descobrir por que os hóspedes da Estalagem do Pavio Baixo acordam sem o próprio nome, achar quem risca os "
        "nomes no livro de hóspedes e decidir o destino do livro."
    ),
    beats=(
        "Uma tropeira de Véspera, Graça Lamparina, paga para o protagonista achar o marido, que pernoitou na Estalagem do Pavio Baixo, no caminho de cinza do Cinzário, e nunca voltou. Na estalagem, um homem que é o retrato dele serve mesas, sorri para Graça e não sabe quem ela é.",
        "Todos os criados da estalagem são hóspedes antigos que acordaram sem nome. Trabalham contentes, chamados pelo número do quarto. Dona Zuleica Brasa, a estalajadeira, jura que eles ficam porque querem, e oferece um quarto ao protagonista para a noite.",
        "O escrivão da casa, Elói Fuligem, cuida do livro de hóspedes, de capa de cinza prensada (NPC com segredo). Quando ele risca um nome no livro, a pessoa esquece quem é. Elói só risca quem fez mal a alguém na estrada e acha que isso é justiça. O marido de Graça vendeu um cavalo doente a uma família pobre.",
        "Quando o protagonista chega perto da verdade, o nome dele aparece no livro com a tinta ainda fresca. Os nomes riscados se juntam na fumaça da lareira e formam o Vulto de Fuligem, que guarda o livro. Pode ser enfrentado, acalmado chamando cada criado pelo nome verdadeiro, ou distraído enquanto alguém tira o livro do fogo.",
        "O protagonista decide o destino do livro de hóspedes: queimar o livro e devolver todos os nomes, culpados e inocentes; devolver só os nomes de quem não fez mal; entregar o livro à Guilda; ou deixar Elói como guardião, proibido de riscar de novo.",
    ),
    span="cerca de 12 a 14 turnos",
    recommended_level=7,
    rank_minimo="C",
    final_enemy=("vulto_de_fuligem", "Vulto de Fuligem", 50, 15),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 2), ("danoMod", 3), ("tipoDano", "necrotico"),
                       ("resistencias", ("contundente",))),
    markers=(
        ("escrivaoDescoberto", "Quem risca os nomes no livro descoberto", "narrativo"),
        ("vultoSuperado", "Vulto de Fuligem superado", "inimigo"),
        ("destinoDosHospedes", "Destino do livro de hóspedes decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "eloi",
            "perfil": "civil",
            "nomePublico": "o escrivão de dedos sujos de cinza",
            "referencia": "escrivão",
            "nomeReal": "Elói Fuligem, que risca os nomes no livro",
            "identidade": "cuida do livro de hóspedes da estalagem e risca o nome de quem fez mal na estrada; quem tem o nome riscado esquece quem é e fica trabalhando na casa",
            "segredo": "o primeiro nome riscado no livro é o do próprio pai de Elói, e Zuleica Brasa é a mãe dele, que ficou para cuidar do marido sem nome",
            "termos": ["livro de hospedes", "nome riscado", "pai de eloi"],
            "locais": ["balcao", "salao", "lareira", "quartos"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "escrivaoDescoberto",
            "pistas": [
                {"id": "dedos", "metodo": "observar", "cd": 13, "peso": 1,
                 "texto": "O escrivão tem os dedos pretos de cinza até a segunda falange, mas a lareira do salão é limpa por outro criado."},
                {"id": "pagina", "metodo": "investigar", "cd": 14, "peso": 2,
                 "texto": "No livro de hóspedes, o nome do marido de Graça está riscado com um traço reto e, na margem, a nota 'cavalo doente, família Pires, ponte velha'."},
                {"id": "juiz", "metodo": "conversar", "cd": 14, "peso": 1,
                 "texto": "Perguntado sobre os criados, o escrivão diz 'aqui ninguém fica sem motivo' e muda de assunto rápido demais."},
                {"id": "quarto", "metodo": "arredores", "cd": 13, "peso": 1,
                 "texto": "O quarto número 1 é o único sem criado. Na porta, alguém gravou 'pai' com a ponta de uma faca e depois tentou apagar."},
            ],
        },
    ),
    abertura=(
        "Abra a missão no salão da Estalagem do Pavio Baixo, à noite, com a lareira acesa, Graça Lamparina ao lado do "
        "protagonista e o marido dela servindo sopa sem reconhecê-la. Não decida a ação do protagonista."
    ),
)

MISSOES_C10: tuple[MissionScript, ...] = (ESTALAGEM,)

for _missao in MISSOES_C10:
    CATALOG[_missao.id] = _missao
