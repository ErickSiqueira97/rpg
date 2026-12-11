"""Campanha em grupo "O Festival das Academias" (Referências F4, peça 5). Rank C, nível 6, 2 noites, Véspera.

Fontes misturadas (só esqueleto e tropos, docs/referencias; o nome das obras fica só neste comentário): a escola
que recebe outras escolas para um torneio de provas perigosas, com um professor infiltrado que arma a prova para
levar um aluno (arco L04); e o festival esportivo dos novatos de uma academia de heróis, seguido do ataque de
renegados que querem um aluno para si (arco A18). Teste do disfarce: não há castelo, cálice, dragões, labirinto,
poderes de nascença nem liga de vilões. Aqui as academias são casas de ofício de vários mundos reunidas no Largo
do Relento, o "professor" é um juiz de ilusões expulso há anos, e a atração final é uma fera costurada por três
academias que alguém soltou antes da hora.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo
from app.missions import MissionScript

_PREMISSA_FESTIVAL = (
    "Em Véspera, o Largo do Relento recebe o Festival das Academias: casas de ofício de vários mundos trazem os seus "
    "novatos para três provas e uma final, diante da Mestra Honorina Giz, que preside o festival. Os heróis correm "
    "pela Academia do Relento, ao lado de Leda Pavio, aluna de centelhas que deduz tudo depressa, e contra Ravi "
    "Compasso, o rival que explode de raiva e de força. Segredo até as pistas: o Professor Anselmo Borrão, juiz de "
    "ilusões do festival, é um ex-aluno expulso que voltou com os Renegados Mascarados. Ele arma as provas para que "
    "Ravi confie nele e quer levar Leda na final, porque ela é a única que viu através das ilusões dele."
)

FESTIVAL_1 = MissionScript(
    id="grupo-festival-1",
    kind="missao",
    title="O Festival das Academias · Noite I: As provas do festival",
    place="Largo do Relento, em Véspera",
    objective="Passar pelas provas do festival, descobrir quem arma as provas por dentro e decidir o destino do time de Ravi.",
    beats=(
        _PREMISSA_FESTIVAL + " O grupo chega ao Largo com as bandeiras das academias subindo e a Mestra Honorina lendo as regras do alto da arquibancada.",
        "As frentes acontecem ao mesmo tempo: a Corrida dos Telhados, o Laboratório das Três Casas, a Arena dos Bonecos e o Palanque dos Juízes.",
        "No Laboratório, uma Quimera de Laboratório, costurada por três academias para a prova de ofício, escapou da gaiola de vidro. Na Arena, os bonecos de treino erram de propósito diante do time de Ravi e acertam em cheio os outros.",
        "Um juiz de ilusões do festival sorri demais para Ravi e nunca olha para Leda (NPC com segredo).",
        "No Palanque dos Juízes, o maior Boneco de Treino Rebelde larga o roteiro da prova e vai atrás de Leda. Pode ser enfrentado, desarmado pelas cordas que o movem ou parado pela Mestra Honorina se alguém mostrar a ela quem o move.",
        "O desfecho é uma decisão de grupo sobre o destino do time de Ravi, que venceu com os bonecos a favor: denunciá-lo à Mestra, deixá-lo na final sem dizer nada ou contar a Ravi quem o ajudou.",
    ),
    span="cerca de 8 a 10 rodadas",
    recommended_level=6,
    final_enemy=("boneco_treino_rebelde", "Boneco de Treino Rebelde", 40, 14),
    final_enemy_stats=(("ataque", 6), ("dado", 8), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "contundente"),
                       ("resistencias", ("perfurante",))),
    markers=(
        ("juizDescoberto", "Quem arma as provas por dentro descoberto", "narrativo"),
        ("bonecoSuperado", "Boneco de Treino Rebelde superado", "inimigo"),
        ("destinoDoTimeDeRavi", "Destino do time de Ravi decidido", "final"),
    ),
    ambiente=(("luz", "claro"), ("cobertura", "parcial"), ("ruido", "alto")),
    atores=(
        {
            "id": "anselmo",
            "perfil": "assassino",
            "nomePublico": "o juiz de ilusões, de luvas cinzentas",
            "referencia": "juiz",
            "nomeReal": "Anselmo Borrão, ex-aluno expulso que voltou com os Renegados",
            "identidade": "foi expulso da Academia do Relento há anos; voltou disfarçado de juiz com os Renegados Mascarados, move os bonecos de treino para Ravi ganhar e quer levar Leda na final",
            "segredo": "as luvas cinzentas escondem calos de corda de marionete, e no forro da capa há uma máscara de renegado dobrada",
            "termos": ["move os bonecos", "mascara de renegado"],
            "locais": ["telhados", "laboratorio", "arena", "palanque"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "juizDescoberto",
            "pistas": [
                {"id": "mascara", "metodo": "investigar", "cd": 15, "peso": 2,
                 "texto": "No forro da capa do juiz, dobrada em quatro, uma máscara branca de Renegado, com o risco da Academia do Relento raspado."},
                {"id": "dedos", "metodo": "observar", "cd": 14, "peso": 1,
                 "texto": "Quando os bonecos erram diante de Ravi, os dedos do juiz se mexem por baixo das luvas, como quem puxa cordas."},
                {"id": "nome", "metodo": "conversar", "cd": 15, "peso": 1,
                 "texto": "O juiz conhece o nome de cada professor da Academia do Relento, e de um aluno expulso que ninguém mais cita."},
                {"id": "cordas", "metodo": "arredores", "cd": 14, "peso": 1,
                 "texto": "Debaixo do palanque, fios de cera que descem até a arena, presos a um carretel com as iniciais A. B."},
            ],
        },
    ),
    abertura=("Abra a primeira noite no Largo do Relento, com as bandeiras das academias subindo, a Mestra Honorina Giz "
              "lendo as regras e Ravi Compasso estalando os dedos no meio da arena. Apresente cada herói pelo nome e "
              "peça que escolham a frente de cada um."),
)

FESTIVAL_2 = MissionScript(
    id="grupo-festival-2",
    kind="missao",
    title="O Festival das Academias · Noite II: A final solta",
    place="Arena da Final, no Largo do Relento, em Véspera",
    objective="Segurar a Fera do Festival e os Renegados Mascarados na final, não deixar que levem Leda e decidir o destino de Anselmo Borrão.",
    beats=(
        _PREMISSA_FESTIVAL + " Segunda noite: na final, antes do sinal, alguém abriu a jaula da Fera do Festival, e os juízes de máscara branca não são juízes.",
        "As frentes acontecem ao mesmo tempo: as Arquibancadas, os Corredores das Jaulas, a Torre do Sino e o Centro da Arena. Nas três primeiras, um Renegado Mascarado tenta abrir caminho até Leda Pavio.",
        "Cada herói segura uma frente: quem fica nas arquibancadas salva a plateia, quem sobe a torre toca o sino que chama as outras academias, e quem desce às jaulas fecha o resto antes que saia.",
        "No Centro da Arena, a Fera do Festival, atração costurada por três academias, foi solta com uma corda de cera no pescoço que a puxa para Leda. Pode ser enfrentada, desviada cortando a corda de cera ou acalmada pela Mestra Honorina se o sino tocar.",
        "O desfecho é uma decisão de grupo sobre o destino de Anselmo Borrão: entregá-lo à Mestra Honorina, deixá-lo fugir com os Renegados em troca de soltar Leda ou trazê-lo de volta à Academia como professor vigiado.",
    ),
    span="cerca de 8 a 10 rodadas",
    recommended_level=6,
    final_enemy=("fera_do_festival", "Fera do Festival", 46, 14),
    final_enemy_stats=(("ataque", 6), ("dado", 10), ("qtdDados", 1), ("danoMod", 3), ("tipoDano", "cortante"),
                       ("resistencias", ("cortante",))),
    markers=(
        ("arenaSegura", "O Centro da Arena alcançado", "narrativo"),
        ("feraSuperada", "Fera do Festival superada", "inimigo"),
        ("destinoDeAnselmo", "Destino de Anselmo Borrão decidido", "final"),
    ),
    ambiente=(("luz", "penumbra"), ("cobertura", "parcial"), ("ruido", "alto")),
    abertura=("Abra a segunda noite na entrada da Arena da Final, com a plateia gritando, a jaula da Fera aberta ao fundo "
              "e três máscaras brancas descendo as arquibancadas. Apresente cada herói pelo nome e peça que escolham a "
              "frente de cada um."),
)

_QUIMERA = {"nome": "Quimera de Laboratório", "vida": 14, "ca": 13, "ataque": 5, "dado": 6, "danoMod": 2,
            "tipoDano": "acido"}
_RENEGADO = {"nome": "Renegado Mascarado", "vida": 13, "ca": 14, "ataque": 5, "dado": 6, "danoMod": 2,
             "tipoDano": "perfurante"}

FESTIVAL = CampanhaGrupo(
    id="grupo-festival-das-academias",
    arco_origem=("L04", "A18"),
    title="O Festival das Academias",
    place="o Largo do Relento, em Véspera",
    objective="Academias de vários mundos disputam o festival dos novatos, e alguém arma as provas por dentro. Passem pelas provas juntos e não deixem ninguém levar Leda na final.",
    span="2 noites (uma sessão cada), 8 a 10 rodadas por noite",
    recommended_level=6,
    rank_minimo="C",
    minimo=2,
    recompensa_item="insignia_calouro",
    resumo_atos=("As provas do festival", "A final solta"),
    atos=(
        AtoGrupo(FESTIVAL_1, frentes=(("telhados", "Corrida dos Telhados"), ("laboratorio", "Laboratório das Três Casas"),
                                      ("arena", "Arena dos Bonecos"), ("palanque", "Palanque dos Juízes")),
                 final_frente="palanque",
                 inimigos_frente=({**_QUIMERA, "frente": "laboratorio", "id": "quimera_laboratorio_laboratorio"},)),
        AtoGrupo(FESTIVAL_2, frentes=(("arquibancadas", "Arquibancadas"), ("jaulas", "Corredores das Jaulas"),
                                      ("torre", "Torre do Sino"), ("centro", "Centro da Arena")),
                 final_frente="centro",
                 inimigos_frente=tuple({**_RENEGADO, "frente": f, "id": f"renegado_mascarado_{f}"}
                                       for f in ("arquibancadas", "jaulas", "torre"))),
    ),
)
