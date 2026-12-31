"""Molde RECADO com furtividade (frente rotina-recado, mandato do Erick de 20/12).

O perseguidor é um ator vigilante do motor de NPCs (app/engine/npcs.py) e cada lugar declara o ambiente (luz,
cobertura, ruído, terreno). Os testes conferem as 30 instâncias pelo caminho de verdade (initial_world, o mesmo do
início de missão), a percepção passiva por lugar e por rank, a furtividade rodando no motor (despercebido, percebido,
emboscada e fuga com rastro) e que os outros moldes montam como antes."""

import pytest

from app import rotina as R
from app.catalog import ensure_level_one_marks
from app.engine import npcs
from app.engine.sheet import blank_sheet
from app.missions import MissionScript
from app.story import Character, initial_world
from app.validar_historias import validar_roteiro

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 14, "essencia": 10}
DEGRAU = {"E": 0, "D": 0, "C": 1, "B": 2, "A": 3, "S": 4}  # tabela do doc da fase
CD_BASE = {"observar": 12, "arredores": 12, "seguir": 13}
# Percepção passiva do perseguidor no rank E, estado normal, só com o ambiente (tabela do doc da fase).
PP_RANK_E = {"vespera": 13, "metronomo": 9, "aquarela": 12, "cinzario": 10, "avesso": 12}
PERFIS = {"vespera": "contrabandista", "metronomo": "assassino", "aquarela": "assassino",
          "cinzario": "contrabandista", "avesso": "assassino"}
LUZES = {"claro", "penumbra", "nevoa", "escuro"}
COBERTURAS = {"nenhuma", "parcial", "densa"}

RECADOS = sorted(rid for rid in R.ROTINAS if rid.startswith("rotina-recado-"))
OUTROS = sorted(rid for rid in R.ROTINAS if not rid.startswith("rotina-recado-"))
FURTIVO = {"pericia": "furtividade"}


def _heroi():
    return Character("c", "u", "Lia", "Véspera", "sombra", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


def _lugar(rid: str) -> dict:
    return next(lugar for lugar in R.LUGARES if lugar["id"] == rid.split("-")[2])


def _rank(rid: str) -> str:
    return rid.split("-")[3].upper()


def _dados(rid: str) -> dict:
    return R._PERSEGUIDORES_DO_RECADO[_lugar(rid)["id"]]


def _textos(valor) -> list[str]:
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        valor = list(valor.values())
    if isinstance(valor, (list, tuple)):
        return [t for v in valor for t in _textos(v)]
    return []


def _mundo(rid: str, *, no_trecho: bool = False) -> dict:
    """O mundo do início da missão, pelo mesmo caminho do jogo (initial_world chama npcs.preparar_atores)."""
    world = initial_world(_heroi(), R.ROTINAS[rid])
    if no_trecho:
        world["local"] = _dados(rid)["trecho"]
    return world


def _rolagem(resultado: str, margem: int, usado: int = 10) -> dict:
    return {"tipo": "teste", "resultado": resultado, "margem": margem, "usado": usado}


def _esgueirar(world: dict, roll: dict, seed: str) -> dict:
    folded = "me esgueiro furtivamente procurando o destinatario"
    contexto = npcs.contexto_do_teste(world, FURTIVO, folded)
    npcs.depois_da_acao(world, intent=FURTIVO, folded=folded, roll=roll, contexto=contexto, tipo_acao="teste", seed=seed)
    return contexto


# --------------------------------------------------------------------------- as 30 instâncias


def test_trinta_recados_validos():
    assert len(RECADOS) == len(R.LUGARES) * len(R.NIVEL_DO_RANK) == 30
    assert [e for rid in RECADOS for e in validar_roteiro(R.ROTINAS[rid])] == []


def test_preparar_atores_aceita_os_trinta_specs_direto():
    """npcs.preparar_atores, chamado direto (sem initial_world), cria o ator e liga o inimigo final de cada recado."""
    for rid in RECADOS:
        script = R.ROTINAS[rid]
        eid, nome, vida, ca = script.final_enemy
        world = {"inimigos": [{"id": eid, "nome": nome, "vida": vida, "ca": ca}], "ambiente": dict(script.ambiente)}
        npcs.preparar_atores(world, script.atores)
        ator = npcs.atores(world)[0]
        assert ator["nomeReal"] == nome and world["inimigos"][0]["nome"] == ator["nomePublico"], rid
        assert npcs.percepcao_passiva(ator, world)[0] > 0


@pytest.mark.parametrize("rid", RECADOS)
def test_ambiente_valido_para_o_motor(rid):
    script = R.ROTINAS[rid]
    world = _mundo(rid)
    declarado = dict(script.ambiente)
    # Só as chaves que npcs.ambiente lê (as outras ele descartaria) e só valores que o motor entende.
    assert set(declarado) == {"luz", "cobertura", "ruido", "terreno"}
    assert world["ambiente"] == declarado == npcs.ambiente(world)
    assert declarado["luz"] in LUZES and declarado["cobertura"] in COBERTURAS
    assert declarado["ruido"] in {"normal", "alto"} and declarado["terreno"] in {"normal", "dificil"}


@pytest.mark.parametrize("rid", RECADOS)
def test_perseguidor_e_ator_do_motor_no_inicio_da_missao(rid):
    script = R.ROTINAS[rid]
    lugar = _lugar(rid)
    world = _mundo(rid)
    atores = npcs.atores(world)  # vivem em world["segredos"]["atores"]
    assert [a["id"] for a in atores] == ["perseguidor_recado"]
    ator = atores[0]
    assert ator["inimigoId"] == script.final_enemy[0] == f"rotina_recado_{lugar['id']}_{_rank(rid).lower()}"
    assert ator["nomeReal"] == lugar["inimigos"]["recado"]
    inimigo = next(i for i in world["inimigos"] if i["id"] == ator["inimigoId"])
    assert inimigo["nome"] == ator["nomePublico"] != ator["nomeReal"]
    assert npcs.ator_do_inimigo(world, inimigo) is ator
    assert ator["perfil"] == PERFIS[lugar["id"]] and ator["perfil"] in npcs.PERFIS
    assert ator["estado"] == "normal" and ator["suspeita"] == 0 and ator["emCena"] is False
    assert ator["distancia"] in {"perto", "longe"}
    assert ator["rotaFuga"] and ator["destinoFuga"] and ator["rastroFuga"]
    # Os marcos do recado não mudam e nenhum fica preso à identificação do perseguidor.
    assert [m[0] for m in script.markers] == ["destinatarioAchado", "perseguidorVencido", "destinoDoRecado"]
    assert "marcoAoIdentificar" not in ator and not npcs.marco_bloqueado(world, "destinatarioAchado")
    assert [t for t in _textos(ator) if "{" in t or "}" in t] == []
    contexto = "\n".join(npcs.contexto_narrador(world))
    assert "SEGREDO" in contexto and ator["segredo"] in contexto and ator["descricao"] in contexto


@pytest.mark.parametrize("rid", RECADOS)
def test_percepcao_passiva_por_lugar_e_por_rank(rid):
    world = _mundo(rid)
    ator = npcs.atores(world)[0]
    pp, _notas = npcs.percepcao_passiva(ator, world)
    assert pp == PP_RANK_E[_lugar(rid)["id"]] + DEGRAU[_rank(rid)]
    # Quem desconfia procura: alerta soma +5 (o encontro endurece).
    ator["estado"] = "alerta"
    assert npcs.percepcao_passiva(ator, world)[0] == pp + 5


def test_percepcao_passiva_computa_nos_cinco_lugares_e_difere():
    por_lugar = {}
    for lugar in R.LUGARES:
        world = _mundo(f"rotina-recado-{lugar['id']}-e")
        pp, notas = npcs.percepcao_passiva(npcs.atores(world)[0], world)
        por_lugar[lugar["id"]] = (pp, tuple(notas))
    assert {k: v[0] for k, v in por_lugar.items()} == PP_RANK_E
    # O ambiente aparece nas notas: penumbra/escuro, barulho e distância.
    assert por_lugar["metronomo"][1] == ("meia-luz −5", "barulho do lugar −2")
    assert por_lugar["aquarela"][1] == ("distância −2",)
    assert por_lugar["avesso"][1] == ("escuro −5",)
    assert por_lugar["vespera"][1] == ()
    luzes = {dict(R.ROTINAS[f"rotina-recado-{lid}-e"].ambiente)["luz"] for lid in PP_RANK_E}
    assert luzes == {"claro", "penumbra", "escuro"}  # luzes diferentes entre os lugares


@pytest.mark.parametrize("rid", RECADOS)
def test_pistas_bem_formadas_e_cd_por_rank(rid):
    ator = npcs.atores(_mundo(rid))[0]
    pistas = ator["pistas"]
    assert {p["metodo"] for p in pistas} == set(CD_BASE) and len({p["id"] for p in pistas}) == 3
    for pista in pistas:
        assert pista["cd"] == CD_BASE[pista["metodo"]] + DEGRAU[_rank(rid)]
        assert pista["revelada"] is False and pista["texto"].strip()
    pesos = [p["peso"] for p in pistas]
    assert sum(pesos) > ator["pistasParaIdentificar"] > max(pesos)  # uma pista só não entrega; dá para errar uma


@pytest.mark.parametrize("rid", RECADOS)
def test_textos_publicos_nao_entregam_a_identidade(rid):
    script = R.ROTINAS[rid]
    world = _mundo(rid)
    ator = npcs.atores(world)[0]
    publicos = [script.title, script.objective, ator["nomePublico"], ator["referencia"], ator["rastroFuga"],
                *(p["texto"] for p in ator["pistas"])]
    assert [(t, npcs.vazamentos(t, world)) for t in publicos if npcs.vazamentos(t, world)] == []


@pytest.mark.parametrize("rid", RECADOS)
def test_trecho_e_refugio_estao_no_roteiro_e_poem_o_perseguidor_em_cena(rid):
    script = R.ROTINAS[rid]
    dados = _dados(rid)
    trecho, refugio = (npcs._fold(c) for c in npcs.atores(_mundo(rid))[0]["locais"])
    assert trecho in npcs._fold(script.beats[1]) and refugio in npcs._fold(script.beats[1])
    assert trecho in npcs._fold(script.beats[2])
    for local in ("Balcão da Guilda", dados["trecho"], dados["refugio"]):
        world = _mundo(rid)
        world["local"] = local
        assert npcs.em_cena(npcs.atores(world)[0], world) is (local != "Balcão da Guilda"), local


@pytest.mark.parametrize("rid", RECADOS)
def test_beats_e_objetivo_trazem_a_furtividade(rid):
    script = R.ROTINAS[rid]
    assert "despistar" in script.objective and "destinatário" in script.objective
    furtivo = npcs._fold(script.beats[2])
    for palavra in ("furtividade", "percepcao", "esgueirar", "despercebido", "ataque surpresa"):
        assert palavra in furtivo, palavra
    assert script.beats[3] == "Diante do destinatário, a escolha: entregar o recado lacrado, lê-lo antes ou devolvê-lo à Guilda."
    assert _nome_secreto_fora(script, _lugar(rid))


def _nome_secreto_fora(script: MissionScript, lugar: dict) -> bool:
    """O nome real do perseguidor saiu dos beats (o narrador o chama pela aparência até o motor revelar)."""
    return all(lugar["inimigos"]["recado"] not in beat for beat in script.beats)


def test_perseguidores_e_ambientes_diferentes_por_lugar():
    por_lugar = {lid: npcs.atores(_mundo(f"rotina-recado-{lid}-e"))[0] for lid in PP_RANK_E}
    for campo in ("nomePublico", "segredo", "identidade", "descricao", "rotaFuga"):
        assert len({a[campo] for a in por_lugar.values()}) == 5, campo
    assert len({p["texto"] for a in por_lugar.values() for p in a["pistas"]}) == 15
    assert len({R.ROTINAS[f"rotina-recado-{lid}-e"].ambiente for lid in PP_RANK_E}) == 5
    # Galerias do Avesso no escuro; ladeiras da Aquarela abertas, sem onde se esconder.
    assert dict(R.ROTINAS["rotina-recado-avesso-e"].ambiente)["luz"] == "escuro"
    assert dict(R.ROTINAS["rotina-recado-aquarela-e"].ambiente)["cobertura"] == "nenhuma"


# --------------------------------------------------------------------------- a furtividade rodando no motor


@pytest.mark.parametrize("lid", sorted(PP_RANK_E))
def test_esgueirar_tem_cd_da_percepcao_passiva(lid):
    world = _mundo(f"rotina-recado-{lid}-c", no_trecho=True)
    ator = npcs.atores(world)[0]
    contexto = npcs.contexto_do_teste(world, FURTIVO, "me esgueiro furtivamente pela rua")
    assert contexto["ator"] == "perseguidor_recado" and contexto["metodo"] == "furtivo"
    assert contexto["cd"] == npcs.percepcao_passiva(ator, world)[0] == PP_RANK_E[lid] + DEGRAU["C"]
    # Só nas ladeiras abertas da Aquarela não há onde se esconder (desvantagem enquanto não está escondido).
    assert ("desvantagem" in contexto) is (lid == "aquarela")


@pytest.mark.parametrize("lid", sorted(PP_RANK_E))
def test_seguir_quem_segue_usa_a_maior_entre_percepcao_e_pista(lid):
    world = _mundo(f"rotina-recado-{lid}-a", no_trecho=True)
    ator = npcs.atores(world)[0]
    contexto = npcs.contexto_do_teste(world, {"pericia": "furtividade"}, "sigo o vulto de longe")
    pista = next(p for p in ator["pistas"] if p["metodo"] == "seguir")
    assert contexto["metodo"] == "seguir" and contexto["pista"] == pista["id"]
    assert contexto["cd"] == max(npcs.percepcao_passiva(ator, world)[0], pista["cd"])
    npcs.depois_da_acao(world, intent=FURTIVO, folded="sigo o vulto de longe", roll=_rolagem("sucesso", 3),
                        contexto=contexto, tipo_acao="teste", seed="s")
    assert pista["texto"] in world["pistas"]  # seguir sem ser visto mostra o caminho até o destinatário
    assert _dados(f"rotina-recado-{lid}-a")["refugio"].split()[-1] in pista["texto"]


@pytest.mark.parametrize("lid", sorted(PP_RANK_E))
def test_despercebido_o_confronto_e_em_vantagem(lid):
    world = _mundo(f"rotina-recado-{lid}-e", no_trecho=True)
    _esgueirar(world, _rolagem("sucesso", 4), "a")
    ator = npcs.atores(world)[0]
    assert npcs.furtivo(world)["escondido"] is True and ator["percebe"] == "nada" and ator["estado"] == "normal"
    inimigo = next(i for i in world["inimigos"] if i["id"] == ator["inimigoId"])
    surpresa = npcs.surpresa(world, inimigo, iniciou=True)
    assert surpresa["categoria"] == 1 and surpresa["vantagem"] and surpresa["alvoSurpreso"]


@pytest.mark.parametrize("lid", sorted(PP_RANK_E))
def test_ser_percebido_sobe_o_estado_e_o_desfecho_e_do_perfil(lid):
    rid = f"rotina-recado-{lid}-e"
    world = _mundo(rid, no_trecho=True)
    ator = npcs.atores(world)[0]
    inimigo_id = ator["inimigoId"]
    _esgueirar(world, _rolagem("falha", -8), "1")  # notado: presença, suspeita +4
    # Desconfiado (+2); quem vai conferir o barulho (reação aoRuido do perfil) já sobe a alerta e procura (+5).
    assert ator["suspeita"] == 4 and ator["percebe"] == "presenca" and ator["estado"] in {"desconfiado", "alerta"}
    bonus = 2 if ator["estado"] == "desconfiado" and not ator["investigando"] else 5
    assert npcs.percepcao_passiva(ator, world)[0] == PP_RANK_E[lid] + bonus
    _esgueirar(world, _rolagem("falha", -8), "2")  # suspeita 8: o perfil decide
    inimigo = next(i for i in world["inimigos"] if i["id"] == inimigo_id)
    if PERFIS[lid] == "assassino":
        # Caçador: hostil e embosca; o inimigo final entra na luta e o herói perde a surpresa.
        assert ator["estado"] == "hostil" and ator["ultimaReacao"] == "emboscada" and inimigo["ativo"] is True
        assert npcs.surpresa(world, inimigo)["categoria"] == 4
    else:
        # Foge pela rota declarada, deixa rastro e só volta à cena no destino da fuga, encurralado.
        dados = _dados(rid)
        assert ator["fugiu"] is True and ator["ultimaReacao"] == "fugir" and inimigo["ativo"] is False
        assert ator["locais"] == [dados["fugaDestino"]] and dados["rastroFuga"] in world["pistas"]
        assert npcs.em_cena(ator, world) is False
        world["local"] = "o " + dados["fugaDestino"]
        ator["emCena"] = False
        assert npcs.em_cena(ator, world) is True and ator["encurralado"] is True


def test_perseguidor_nao_reage_fora_do_trecho():
    """No balcão da Guilda ele não está em cena: esgueirar-se ali não mexe nele (o teste segue a regra de sempre)."""
    world = _mundo("rotina-recado-vespera-e")
    assert npcs.contexto_do_teste(world, FURTIVO, "me esgueiro furtivamente") is None


# --------------------------------------------------------------------------- os outros moldes


def _montar_como_antes(modelo, lugar: dict, rank: str) -> MissionScript:
    """O _montar da base (fb3bfb7), sem extras: os moldes sem o 7º item precisam sair idênticos a isto."""
    mid, titulo, objetivo, cenas, marcos, _pendentes = modelo[:6]
    nome_inimigo = lugar["inimigos"][mid]
    campos = {**{k: v for k, v in lugar.items() if isinstance(v, str)}, "inimigo": nome_inimigo}
    nivel = R.NIVEL_DO_RANK[rank]
    vida, ca = R._inimigo(nivel)
    return MissionScript(
        id=f"{R.PREFIXO}{mid}-{lugar['id']}-{rank.lower()}", kind="missao",
        title=f"Rotina {rank}: {titulo.format(**campos)}", place=lugar["lugar"],
        objective=objetivo.format(**campos), beats=tuple(c.format(**campos) for c in cenas),
        span="cerca de 6 a 10 turnos", recommended_level=nivel,
        final_enemy=(f"rotina_{mid}_{lugar['id']}_{rank.lower()}", nome_inimigo, vida, ca), markers=marcos,
    )


def test_outros_moldes_sem_o_perseguidor_nem_o_ambiente_do_recado():
    assert OUTROS
    for rid in OUTROS:
        script = R.ROTINAS[rid]
        assert all(a.get("id") != "perseguidor_recado" for a in script.atores), rid
    sem_extras = [m for m in R.MODELOS if m[0] != "recado" and (len(m) < 7 or not m[6])]
    assert sem_extras  # nesta base: praga, escolta e achado
    for modelo in sem_extras:
        for lugar in R.LUGARES:
            for rank in R.NIVEL_DO_RANK:
                script = R.ROTINAS[f"{R.PREFIXO}{modelo[0]}-{lugar['id']}-{rank.lower()}"]
                assert script == _montar_como_antes(modelo, lugar, rank), script.id
                assert script.atores == () and script.ambiente == (), script.id
    for rid in OUTROS:
        if rid.startswith(f"{R.PREFIXO}caca-"):
            assert R.ROTINAS[rid].atores == () and R.ROTINAS[rid].ambiente == (), rid


def test_textos_do_lugar_do_recado_nao_vazam_para_outros_moldes():
    """porModelo["recado"] só entra nos campos do recado: nenhum outro molde cita trecho ou refúgio."""
    for rid in OUTROS:
        script = R.ROTINAS[rid]
        lugar = next((lugar for lugar in R.LUGARES if lugar["lugar"] == script.place), None)
        if lugar is None:
            continue
        dados = R._PERSEGUIDORES_DO_RECADO[lugar["id"]]
        texto = " ".join([script.objective, *script.beats])
        assert dados["trecho"] not in texto and dados["refugio"] not in texto, rid


def test_mapa_do_recado_igual():
    mapa = R.mapa("rotina-recado-avesso-s")
    assert [o["marco"] for o in mapa["objetivos"]] == ["destinatarioAchado", "perseguidorVencido", "destinoDoRecado"]
    assert [o["pendente"] for o in mapa["objetivos"]] == ["Achar o destinatário", "Escapar do perseguidor",
                                                          "Escolher o que fazer com o recado"]
