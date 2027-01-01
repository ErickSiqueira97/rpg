"""Histórias exclusivas das campanhas em grupo (não aparecem nas aventuras solo nem na saga).

Uma campanha tem um ou mais atos (cada ato é uma noite/sessão, no formato das missões) e, por ato,
as frentes: lugares onde os heróis podem estar AO MESMO TEMPO numa rodada. Extras por ato:
- ``inimigos_frente``: inimigos menores já postos em frentes ({frente, nome, vida, ca, ...});
- ``final_frente``: em que frente está o inimigo final;
- ``final_invocador``: o inimigo final chama um reforço por rodada até cair (ex.: o sino);
- ``ecos``: "pessoais" (cada herói encontra os Ecos de quem ele derrubou) ou "campeao" (o maior Eco do grupo
  vira o inimigo final) — ver app/grupo.py.
"""

from __future__ import annotations

from app.grupo_base import AtoGrupo, CampanhaGrupo  # noqa: F401 (reexportados)
from app.missions import MissionScript


# --------------------------------------------------------------------------- O naufrágio do Corvo-Marinho
CORVO_MARINHO = MissionScript(
    id="grupo-corvo-marinho",
    kind="missao",
    title="O naufrágio do Corvo-Marinho",
    place="Praia dos Ossos, ao sul de Véspera",
    objective=(
        "Chegar ao casco do Corvo-Marinho antes da maré cheia, descobrir o que o navio trazia "
        "e decidir, juntos, o destino da carga."
    ),
    beats=(
        "O grupo chega à Praia dos Ossos ao entardecer. O Corvo-Marinho jaz tombado nas pedras, e a maré começa a subir. "
        "Saqueadores de Véspera já reviram a areia, e uma velha catadora, Dona Ilda, avisa que ninguém volta do porão depois que a água cobre a quilha.",
        "Para entrar no casco é preciso abrir caminho: uma escotilha emperrada, cordas podres e o costado inclinado. "
        "Uma ação sozinha raramente basta: o grupo divide o trabalho (forçar, segurar, vigiar os saqueadores).",
        "Dentro, o diário de bordo do capitão está preso numa cabine alagada. Ele conta que a carga foi embarcada sem registro "
        "num porto que não existe em nenhum mapa, e que a tripulação ouvia batidas vindas dos caixotes.",
        "No porão, o Caranguejo-Rei guarda os caixotes. Ele protege o ninho, não é um monstro qualquer: pode ser enfrentado, "
        "atraído para fora com comida ou com barulho, ou contornado enquanto parte do grupo o distrai.",
        "Superado o Caranguejo-Rei, os caixotes revelam a carga: frascos de água salgada que brilham por dentro e um selo de lacre igual ao do diário. "
        "Os saqueadores chegam à beira do casco e exigem a parte deles.",
        "O desfecho é uma decisão de grupo: entregar a carga à guarda de Véspera, dividir com os saqueadores, devolvê-la ao mar ou levá-la escondida. "
        "Cada escolha tem consequência na história; o grupo pode discordar e a cena mostra isso.",
    ),
    span="cerca de 10 rodadas",
    recommended_level=1,
    final_enemy=("caranguejo_rei", "Caranguejo-Rei do Corvo-Marinho", 12, 13),
    completion_markers=("diario_encontrado", "caranguejo_superado", "destino_da_carga"),
    markers=(
        ("diarioEncontrado", "Diário de bordo encontrado", "narrativo"),
        ("caranguejoSuperado", "Caranguejo-Rei superado", "inimigo"),
        ("destinoCarga", "Destino da carga decidido", "final"),
    ),
    ambiente=(("luz", "entardecer, porão escuro"), ("ruido", "ondas batendo no casco")),
    abertura="Descreva a chegada do grupo à Praia dos Ossos, apresentando cada herói pelo nome e a maré começando a subir.",
)

# --------------------------------------------------------------------------- A Grande Contenção
# Crise independente da saga: nada da bíblia da Cicatriz (Nó, Bastidor, Desfiadora, Ordem, visitantes) entra aqui.
_PREMISSA = (
    "Do Cinzário, o mundo de cinza que vaza pelos rasgos, sobe toda noite uma Maré Cinza sobre Véspera. Onde ela toca, "
    "os mortos se levantam como Ecos: figuras de cinza e memória, com o rosto e a lembrança de como morreram. Quem chama "
    "a maré é um sino de cinza tocado por alguém da cidade (segredo até as pistas)."
)

CONTENCAO_1 = MissionScript(
    id="grupo-contencao-1",
    kind="missao",
    title="A Grande Contenção · Noite I: A Primeira Maré",
    place="Porto de Véspera sob a Maré Cinza",
    objective="Segurar as frentes de Véspera na primeira noite da maré e descobrir de onde vem o chamado dos mortos.",
    beats=(
        _PREMISSA + " O sino da torre toca sozinho à meia-noite; um pescador enterrado na semana passada sai da água e pergunta pelo filho.",
        "A guarda pede ajuda: cada herói escolhe uma frente (cais, salinas, farol, mercado). As frentes acontecem ao mesmo tempo.",
        "Ecos menores (afogados, trabalhadores antigos) são lentos e obedecem ao som de um sino; dá para lutar, desviar ou acalmá-los falando de quando eram vivos.",
        "Quem presta atenção percebe que os Ecos andam na direção de onde o sino é ouvido, e que o sino da torre está parado: o som vem de outro lugar.",
        "No mercado, o Arauto da Maré, Eco de um velho guarda de armadura antiga, comanda os outros. Pode ser vencido ou lembrado do juramento (o nome dele está na parede dos caídos do quartel).",
        "Ao amanhecer a maré recua. Onde o Arauto caiu fica um caco de sino feito de cinza. O grupo decide o que fazer com os Ecos dos conhecidos: deixá-los voltar à maré em paz, queimá-los ou trancá-los.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=3,
    final_enemy=("arauto_mare", "Arauto da Maré", 22, 14),
    markers=(
        ("chamadoDescoberto", "O chamado descoberto", "narrativo"),
        ("arautoSuperado", "Arauto superado", "inimigo"),
        ("destinoDosConhecidos", "Destino dos Ecos conhecidos decidido", "final"),
    ),
    ambiente=(("luz", "noite, neblina cinza"), ("ruido", "ondas e um sino distante")),
    abertura=("Abra a primeira noite: o sino toca sozinho à meia-noite, a neblina chega cinza e um morto conhecido sai da água. "
              "Apresente cada herói pelo nome e peça que escolham a frente de cada um."),
)

CONTENCAO_2 = MissionScript(
    id="grupo-contencao-2",
    kind="missao",
    title="A Grande Contenção · Noite II: Os Nossos Mortos",
    place="Porto de Véspera sob a Maré Cinza",
    objective="Enfrentar os Ecos que cada herói deixou para trás, descobrir quem toca o sino de cinza e chegar à fundição.",
    beats=(
        _PREMISSA + " Segunda noite: a maré sobe mais cedo e os Ecos chamam os heróis pelo nome.",
        "Cada herói encontra, na sua frente, um Eco de alguém que ele mesmo derrubou numa aventura (lista ECOS PESSOAIS). "
        "O Eco lembra a cena exata de como caiu e age pelo temperamento que tinha: cobra, ironiza ou pede desculpas. O herói pode perdoar, provocar ou destruir.",
        "As pistas levam à casa do sineiro calado: moldes de sino, cinza nos degraus e o retrato de uma menina com um laço azul. Vizinhos falam de um naufrágio.",
        "No porão da fundição velha o sino de cinza ainda está quente. O Eco-Campeão, o morto mais marcante das histórias do grupo, guarda a fundição.",
        "O sineiro foge com o sino pela ponte das salinas, ou se rende se o grupo souber da filha e falar com ele com calma.",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=3,
    final_enemy=("eco_campeao", "Eco-Campeão", 26, 14),
    markers=(
        ("pastorIdentificado", "Quem toca o sino descoberto", "narrativo"),
        ("campeaoSuperado", "Eco-Campeão superado", "inimigo"),
        ("destinoDosEcos", "Destino dos Ecos pessoais decidido", "final"),
    ),
    # Cartão 410: as saídas do próprio roteiro, que o passo da decisão não lista no formato que o desfecho lê.
    marcos_extras=(("destinoDosEcos", {"opcoes": (
        "Perdoar os Ecos que deixamos para trás",
        "Provocar os Ecos que deixamos para trás",
        "Destruir os Ecos que deixamos para trás",
    )}),),
    ambiente=(("luz", "noite, neblina cinza"), ("cobertura", "parcial")),
    atores=(
        {
            "id": "sineiro",
            "perfil": "civil",
            "nomePublico": "O sineiro calado",
            "referencia": "sineiro calado",
            "identidade": "é Belmiro, o Pastor de Cinzas, que fundiu um sino com cinza do Cinzário para trazer a filha morta de volta",
            "segredo": "o coração do sino é o laço azul da filha, guardado no quarto dela",
            "termos": ["pastor", "pastor de cinzas", "belmiro"],
            "locais": ["fundicao", "mercado"],
            "pistasParaIdentificar": 3,
            "marcoAoIdentificar": "pastorIdentificado",
            "pistas": [
                {"id": "cinza", "metodo": "observar", "cd": 12, "peso": 1,
                 "texto": "Há cinza fina nos degraus da casa do sineiro, e ela não é de lareira: brilha fraco no escuro."},
                {"id": "moldes", "metodo": "investigar", "cd": 13, "peso": 2,
                 "texto": "Na oficina, moldes de um sino pequeno, feitos para um metal que não é bronze."},
                {"id": "retrato", "metodo": "arredores", "cd": 12, "peso": 1,
                 "texto": "No quarto, o retrato de uma menina com um laço azul e a data de um naufrágio riscada na parede."},
                {"id": "aprendiz", "metodo": "conversar", "cd": 14, "peso": 2,
                 "texto": "O aprendiz Tobias confessa: ajudou a fundir um sino com cinza e o mestre disse que faltava 'o coração'."},
            ],
        },
    ),
    abertura=("Abra a segunda noite: a maré sobe mais cedo e os Ecos chamam os heróis pelo nome. "
              "Apresente, para cada herói, o Eco pessoal que aparece na frente dele."),
)

CONTENCAO_3 = MissionScript(
    id="grupo-contencao-3",
    kind="missao",
    title="A Grande Contenção · Noite III: O Sino do Relento",
    place="Porto de Véspera na maior maré do ano",
    objective="Unir Véspera, segurar a ponte das salinas até a lua alta e calar o sino de cinza na torre.",
    beats=(
        _PREMISSA + " Terceira noite, a maior maré do ano: se o sino não calar até a lua alta, a maré não volta mais.",
        "Pela primeira vez a Guilda do Sal, os contrabandistas, a guarda e os pescadores lutam juntos. No conselho de guerra o grupo decide quem vai para cada frente.",
        "Parte do grupo segura a ponte das salinas contra a maré; outra parte sobe a torre onde Belmiro, o Pastor de Cinzas, toca o sino de cinza. A cada rodada o sino chama um Eco.",
        "Os Ecos que os heróis perdoaram na noite anterior aparecem do lado deles (ECOS ALIADOS); os provocados voltam contra eles.",
        "No alto da torre, o Eco da filha de Belmiro aparece: ela não lembra do naufrágio, só do pai.",
        "Calar o sino: fundi-lo de novo com o laço azul (pai e filha se despedem), quebrá-lo (os Ecos perdoados se desfazem na hora) ou entregá-lo à Guilda do Sal (a maré acaba, mas a Guilda passa a ter um sino que chama mortos).",
    ),
    span="cerca de 10 a 12 rodadas",
    recommended_level=4,
    final_enemy=("pastor_cinzas", "Belmiro, o Pastor de Cinzas", 14, 11),
    markers=(
        ("ponteSegura", "Ponte segura até a lua alta", "narrativo"),
        ("pastorSuperado", "Pastor de Cinzas superado", "inimigo"),
        ("destinoDoSino", "Destino do sino decidido", "final"),
    ),
    # Cartão 410: as saídas do próprio roteiro, que o passo da decisão não lista no formato que o desfecho lê.
    marcos_extras=(("destinoDoSino", {"opcoes": (
        "Fundir o sino de novo com o laço azul",
        "Quebrar o sino",
        "Entregar o sino à Guilda do Sal",
    )}),),
    ambiente=(("luz", "noite, lua alta e neblina"), ("ruido", "o sino e a maré")),
    abertura=("Abra a terceira noite: a maior maré do ano e todas as casas de Véspera reunidas. "
              "Narre o conselho de guerra e peça que cada herói escolha a frente (ponte ou torre)."),
)

_FRENTES_CIDADE = (("cais", "Cais"), ("salinas", "Salinas"), ("farol", "Farol"), ("mercado", "Mercado"))

CONTENCAO = CampanhaGrupo(
    id="grupo-grande-contencao",
    arco_origem=("A08",),
    title="A Grande Contenção",
    place="Porto de Véspera",
    objective="Por três noites, uma maré de cinza traz os mortos de volta. Segurem a cidade e calem o chamado.",
    span="3 noites (uma sessão cada), 10 a 12 rodadas por noite",
    recommended_level=3,
    rank_minimo="D",
    minimo=2,
    recompensa_item="sino_de_bolso",
    resumo_atos=("A Primeira Maré", "Os Nossos Mortos", "O Sino do Relento"),
    atos=(
        AtoGrupo(CONTENCAO_1, frentes=_FRENTES_CIDADE, final_frente="mercado",
                 inimigos_frente=tuple({"frente": f, "id": f"afogado_{f}", "nome": "Afogado da maré", "vida": 7, "ca": 11,
                                        "ataque": 2, "dado": 4, "danoMod": 1, "tipoDano": "contundente"}
                                       for f in ("cais", "salinas", "farol"))),
        AtoGrupo(CONTENCAO_2, frentes=_FRENTES_CIDADE + (("fundicao", "Fundição"),), final_frente="fundicao", ecos="pessoais"),
        AtoGrupo(CONTENCAO_3, frentes=(("ponte", "Ponte das salinas"), ("torre", "Torre do sino")), final_frente="torre",
                 final_invocador=True, ecos="aliados",
                 inimigos_frente=({"frente": "ponte", "id": "onda_cinza", "nome": "Onda de Ecos", "vida": 12, "ca": 12,
                                   "ataque": 3, "dado": 6, "danoMod": 1, "tipoDano": "necrotico"},)),
    ),
)

CORVO = CampanhaGrupo(
    id=CORVO_MARINHO.id, title=CORVO_MARINHO.title, place=CORVO_MARINHO.place, objective=CORVO_MARINHO.objective,
    span=CORVO_MARINHO.span, recommended_level=1, atos=(AtoGrupo(CORVO_MARINHO),), rank_minimo="E",
)

from app.grupo_bastiao import BASTIAO  # noqa: E402
from app.grupo_c6 import HORAS, RESGATE  # noqa: E402
from app.grupo_c10 import FEIRA, LENTES, SERPE, SONO, VIVEIRO  # noqa: E402
from app.grupo_cacada import CACADA  # noqa: E402
from app.grupo_leilao import LEILAO  # noqa: E402
from app.grupo_provas import PROVAS  # noqa: E402
from app.grupo_festival import FESTIVAL  # noqa: E402
from app.grupo_topo import BIGORNA, FIANDEIRA, HORAS_VAZIAS, SALOES, SEMENTE, TORRE  # noqa: E402
from app.grupo_patibulo import PATIBULO  # noqa: E402
from app.grupo_krampus import KRAMPUS  # noqa: E402

HISTORIAS: dict[str, CampanhaGrupo] = {c.id: c for c in (CORVO, CONTENCAO, LEILAO, CACADA, BASTIAO, RESGATE, HORAS, SONO, FEIRA, SERPE, VIVEIRO, LENTES, PROVAS, FESTIVAL,
                                                      TORRE, SEMENTE, SALOES, HORAS_VAZIAS, BIGORNA, FIANDEIRA, PATIBULO, KRAMPUS)}


def roteiro_do_ato(script_id: str) -> MissionScript | None:
    """O roteiro de uma noite de campanha de mesa pelo id do mundo ("grupo-krampus", "grupo-horas-2"). O catálogo
    (app/missions.mission_by_id) não conhece essas noites; sem isto o desfecho da mesa não lia as saídas do próprio
    roteiro e oferecia "Destruir a escadaria" ou só "Tomar a decisão final" (cartão 410)."""
    alvo = str(script_id or "")
    return next((ato.script for c in HISTORIAS.values() for ato in c.atos if ato.script.id == alvo), None)


def historia_por_id(historia_id: str) -> CampanhaGrupo | None:
    """A campanha em grupo, ou qualquer missão embrulhada como mesa de um ato (app/mesa_missoes.py)."""
    achada = HISTORIAS.get(str(historia_id or ""))
    if achada is not None or not historia_id:
        return achada
    from app.mesa_missoes import embrulhar

    return embrulhar(str(historia_id))


def _capa_publica(chave: str, *textos: str, fechada: bool = False) -> dict:
    from app.banners import banner

    # O close do chefe só cabe na partida: banner() já guarda a pintura do Krampus
    # (PINTURAS_GUARDADAS, #457) e serve a gravura fixa da vila (BANNERS_FIXOS).
    return banner(chave, *textos, fechado=fechada)


def _noites_publicas(h: CampanhaGrupo, atual: int) -> list[dict]:
    from app.previa import NOITES, etapa_publica

    noites = []
    for i, ato in enumerate(h.atos):
        script = ato.script
        titulo = h.resumo_atos[i] if i < len(h.resumo_atos) else script.title
        titulo, resumo = NOITES.get(script.id, (titulo, script.objective))
        noite = etapa_publica(titulo, resumo, visivel=i <= atual, reserva=f"Noite {i + 1}")
        noite["banner"] = _capa_publica(script.id, noite["titulo"], script.place, noite["resumo"], fechada=i > atual)
        noites.append(noite)
    return noites


def historias_publicas(progresso: dict[str, int] | None = None) -> list[dict]:
    from app.eventos import sigla_da_missao
    from app.previa import TITULOS_GRUPO
    from app.guilda import rank_por_nivel

    return [
        {"id": h.id, "titulo": TITULOS_GRUPO.get(h.id, h.title), "lugar": h.place, "objetivo": h.objective, "duracao": h.span,
         "nivel": h.recommended_level, "rank": rank_por_nivel(h.recommended_level), "rankMinimo": h.rank_minimo, "atos": len(h.atos), "nomesAtos": [a["titulo"] for a in noites],
         # Campanha de evento (o Krampus no Grimdale): o losango do cartão mostra a sigla (ES), como na missão solo.
         "sigla": sigla_da_missao(h.id),
         "banner": _capa_publica(h.id, TITULOS_GRUPO.get(h.id, h.title), h.place, h.objective),
         "listaAtos": noites,
         # Sem "chefe" e sem "marcos" na prévia (cartão 131): nem o nome do inimigo final, nem os rótulos
         # dos marcos saem antes de jogar — os objetivos neutros do #457 moram no mapa e no painel da mesa.
         # Só leitura, para o cartão do carrossel: tamanho do grupo e recompensa base.
         "jogadores": {"min": h.minimo, "max": h.maximo},
         "recompensa": _recompensa_publica(h)}
        for h in HISTORIAS.values()
        for noites in [_noites_publicas(h, (progresso or {}).get(h.id, 0))]
    ]


def _recompensa_publica(h: CampanhaGrupo) -> dict:
    """XP e Runas base somados das noites, como o grupo paga (uma vez por noite, pelo rank do nível dela; tipo
    grupo, primeira vez, sem os freios que dependem do herói), e o item do fim da campanha."""
    from app.guilda import rank_por_nivel
    from app.items import ITEMS
    from app.progressao import recompensa_de_conclusao

    xp = runas = 0
    for ato in h.atos or ():
        base = recompensa_de_conclusao(rank_por_nivel(ato.script.recommended_level or h.recommended_level), "grupo", None, 0)
        xp, runas = xp + base["xp"], runas + base["runas"]
    itens = [ITEMS[i]["nome"] for i in (h.recompensa_item, *h.recompensa_extra) if i in ITEMS]
    saida = {"xp": xp, "runas": runas, "itens": itens}
    # Chance de achado épico (app/achado_epico.py) no fim da campanha, a maior; 0 abaixo do rank B.
    if h.atos:
        from app.achado_epico import chance, por_cento

        rank_fim = rank_por_nivel(h.atos[-1].script.recommended_level or h.recommended_level)
        pct = chance("grupo", rank_fim, ultimo=True)
        if pct:
            saida.update(epico=pct, epicoTexto=(f"Chance de achado épico para cada herói: {por_cento(pct)} no fim da campanha "
                                                f"e {por_cento(chance('grupo', 'B'))} nas outras noites de rank B ou acima "
                                                f"({por_cento(chance('grupo', 'A'))} no A e no S)."))
    return saida
