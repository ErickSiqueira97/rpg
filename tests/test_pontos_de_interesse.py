"""Pontos de interesse e rumo (feedback do Gustavo #2, app/pontos.py).

Sem rede e sem chamada de IA: o narrador da API é o falso (Settings(fake=True)) e o resto é motor puro."""

import json

import httpx
import pytest
from conftest import farol_sem_atores  # noqa: E402

from app import pontos
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.npcs import atores, mundo_publico
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.missions import SAL
from app.story import Character, format_world, initial_world

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _hero():
    return Character("c", "u", "Rizzo", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _todos_roteiros():
    import app.missions as M
    from app.rotina import ROTINAS
    from app.sagas import ATOS

    return list({**M.CATALOG, **ROTINAS, **ATOS}.values())


def _com_atores():
    return [s for s in _todos_roteiros() if any(a.get("pistas") for a in s.atores)]


def _revelar(world, pista_id):
    for ator in atores(world):
        for pista in ator.get("pistas") or []:
            if pista.get("id") == pista_id:
                pista["revelada"] = True
                world["pistas"] = [*(world.get("pistas") or []), pista["texto"]]


def _turno(world, mexer=None, texto="olho em volta"):
    antes = json.loads(json.dumps(world))
    depois = json.loads(json.dumps(world))
    if mexer:
        mexer(depois)
    pontos.atualizar(depois, antes, texto)
    return depois


# --------------------------------------------------------------- (a) rota alternativa


def test_duas_rotas_diferentes_marcam_o_mesmo_ponto_achado():
    pelo_lacre = initial_world(_hero(), SAL)
    pelo_lacre = _turno(pelo_lacre, lambda w: _revelar(w, "lacre"), "examino os sacos")
    seguindo = initial_world(_hero(), SAL)
    seguindo = _turno(seguindo, lambda w: _revelar(w, "oleado"), "sigo o homem de longe")
    assert pelo_lacre["pontos"]["sacos"] == "achado"
    assert seguindo["pontos"]["sacos"] == "achado"
    assert seguindo["pontos"]["porta"] != "achado"


def test_visto_quando_o_jogador_chega_ao_local_ou_cita_o_dono():
    world = initial_world(_hero(), SAL)
    assert set(_turno(world)["pontos"].values()) == {"oculto"}
    no_armazem = _turno(world, lambda w: w.update(local="Armazém alagado do cais"))
    assert no_armazem["pontos"]["homem"] == "visto"
    citado = _turno(world, texto="pergunto pelo homem de capa encerada")
    assert citado["pontos"]["homem"] == "visto"
    # Nunca volta atrás.
    assert _turno(no_armazem, lambda w: w.update(local="Entrada do mercado"))["pontos"]["homem"] == "visto"


# --------------------------------------------------------------- (b) turnos parados


def test_turnos_sem_progresso_sobem_e_zeram():
    world = initial_world(_hero(), SAL)
    world["local"] = "Entrada do mercado"
    for esperado in (1, 2, 3):
        world = _turno(world)
        assert world["turnosSemProgresso"] == esperado
    assert _turno(world, lambda w: _revelar(w, "rastros"))["turnosSemProgresso"] == 0  # achou ponto
    assert _turno(world, lambda w: w.update(local="Cais dos salgadores"))["turnosSemProgresso"] == 0  # mudou de cena
    assert _turno(world, lambda w: w["progressoConclusao"].update(ladraoIdentificado=True))["turnosSemProgresso"] == 0
    assert _turno(world, lambda w: w.update(pe=int(w.get("pe") or 0) - 1))["turnosSemProgresso"] == 0  # gastou recurso
    assert _turno(world)["turnosSemProgresso"] == 4


# --------------------------------------------------------------- (c) narrador: só rótulo e local, sem vazamento


def test_bloco_do_narrador_lista_pendentes_e_achados():
    world = _turno(initial_world(_hero(), SAL), lambda w: _revelar(w, "lacre"))
    texto = format_world(world)
    assert "PONTOS DE INTERESSE" in texto
    assert "achados: Os sacos de sal do armazém" in texto
    assert "Pendentes: O homem de capa encerada (armazém); A porta dos fundos do armazém (armazém)." in texto
    assert "JOGADOR PARADO" not in texto


def test_aceno_com_3_e_explicito_com_5_turnos_parados():
    world = initial_world(_hero(), SAL)
    world["turnosSemProgresso"] = 3
    assert "plante UM aceno" in format_world(world)
    world["turnosSemProgresso"] = 5
    assert "aceno agora é explícito" in format_world(world)


@pytest.mark.parametrize("roteiro", _com_atores(), ids=lambda s: s.id)
def test_nada_de_entrega_identidade_ou_segredo_vaza_no_bloco(roteiro):
    world = initial_world(_hero(), roteiro)
    world["turnosSemProgresso"] = 5
    bloco = "\n".join(pontos.linhas_narrador(world)).lower()
    assert "pontos de interesse" in bloco
    for ator in atores(world):
        proibidos = [ator.get("identidade"), ator.get("segredo"), ator.get("nomeReal")]
        proibidos += [p.get("texto") for p in ator.get("pistas") or []]
        for item in proibidos:
            if item and len(str(item)) >= 8:
                assert str(item).lower() not in bloco, (roteiro.id, item)
    for ponto in pontos.pontos_do_mundo(world):
        if ponto.get("entrega"):
            assert ponto["entrega"].lower() not in bloco
    # A tela também só recebe rótulos.
    tela = json.dumps(mundo_publico(world)["pontosDeInteresse"], ensure_ascii=False).lower()
    assert '"entrega"' not in tela and '"dica"' not in tela  # as chaves (o texto pode ter "fundição")
    for ponto in pontos.pontos_do_mundo(world):
        for campo in ("entrega", "dica"):
            if ponto.get(campo) and len(str(ponto[campo])) >= 8:
                assert str(ponto[campo]).lower() not in tela


# --------------------------------------------------------------- (d) rumo


def test_rumo_aparece_com_3_turnos_parados_e_um_a_cada_3():
    world = initial_world(_hero(), SAL)
    world["local"] = "Entrada do mercado"
    for _ in range(2):
        world = _turno(world)
    assert not pontos.rumo_disponivel(world)
    world = _turno(world)
    assert pontos.rumo_disponivel(world)
    assert mundo_publico(world)["pontosDeInteresse"]["rumo"] is True
    texto = pontos.usar_rumo(world)
    assert texto == "Vale examinar de perto os sacos de sal do armazém alagado."
    assert not pontos.rumo_disponivel(world)
    for _ in range(2):
        world = _turno(world)
        assert not pontos.rumo_disponivel(world)
    world = _turno(world)
    assert pontos.rumo_disponivel(world)


def test_rumo_sem_ponto_pendente_mostra_o_proximo_marco(monkeypatch):
    from app import missions

    # Roteiro sem ator nem ponto. O catálogo também troca: os pontos saem dele, pelo roteiroId do mundo.
    roteiro = farol_sem_atores()
    monkeypatch.setitem(missions.CATALOG, roteiro.id, roteiro)
    world = initial_world(_hero(), roteiro)
    world["turnosSemProgresso"] = 3
    assert pontos.pontos_do_mundo(world) == []
    assert pontos.texto_do_rumo(world) == "Investigar o farol."


def test_rumo_do_farol_segue_os_pontos_do_roteiro_e_depois_o_proximo_marco():
    from app.missions import STARTER

    world = initial_world(_hero(), STARTER)
    assert pontos.pontos_do_mundo(world) == [dict(p) for p in STARTER.pontos]  # declarados, não derivados
    assert pontos.texto_do_rumo(world) == "Vale examinar de perto o símbolo riscado no poste do cais."
    world = _turno(world, lambda w: _revelar(w, "selo"), "examino o poste")
    assert world["pontos"]["poste"] == world["pontos"]["caixa"] == "achado"  # é a mesma marca
    assert pontos.texto_do_rumo(world) == "Vale olhar as pegadas nos degraus da escadaria do farol."
    world["progressoConclusao"]["causaDescoberta"] = True
    assert pontos.pendentes(world) == [] and "poste" not in pontos.texto_do_rumo(world)


@pytest.mark.asyncio
async def test_rumo_pela_api_sem_ia_sem_turno_e_com_intervalo(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "gustavo", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Gustavo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"]})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"abertura": True})
        user = store.user_by_token(token)
        usados = (await client.get("/api/eu", headers=headers)).json()["turnosUsados"]
        url = f"/api/sagas/{saga['id']}/rumo"
        assert (await client.post(url, headers=headers)).status_code == 409  # ainda não está parado
        mundo = store.saga_memory(user.id, saga["id"])["mundo"]
        mundo["turnosSemProgresso"] = 3
        store.save_world(user.id, saga["id"], mundo)
        resposta = await client.post(url, headers=headers)
        assert resposta.status_code == 200
        assert resposta.json()["texto"] and not resposta.json()["texto"].startswith("Rumo")  # Nota 91: sem rótulo
        assert resposta.json()["mundo"]["pontosDeInteresse"]["rumo"] is False
        assert (await client.post(url, headers=headers)).status_code == 409  # 1 a cada 3 turnos
        assert (await client.get("/api/eu", headers=headers)).json()["turnosUsados"] == usados
    store.close()


# --------------------------------------------------------------- (e) pontos derivados


def test_roteiros_sem_pontos_ganham_pontos_derivados_das_pistas():
    roteiros = [s for s in _com_atores() if not s.pontos]
    assert len(roteiros) >= 40
    for roteiro in roteiros:
        world = initial_world(_hero(), roteiro)
        derivados = pontos.pontos_do_mundo(world)
        ids_pistas = {p["id"] for a in atores(world) for p in a.get("pistas") or []}
        assert derivados, roteiro.id
        assert {pid for p in derivados for pid in p["pistas"]} == ids_pistas, roteiro.id
        for ponto in derivados:
            assert ponto["rotulo"] and ponto["dica"] and ponto["entrega"]
            assert len({p["rotulo"] for p in derivados}) == len(derivados), roteiro.id


def test_derivado_vira_achado_quando_a_pista_do_motor_sai():
    roteiro = next(s for s in _com_atores() if not s.pontos)
    world = initial_world(_hero(), roteiro)
    ponto = pontos.pontos_do_mundo(world)[0]
    world = _turno(world, lambda w: _revelar(w, ponto["pistas"][0]))
    assert world["pontos"][ponto["id"]] == "achado"


def test_mapa_mostra_os_pontos_vistos_como_nos_pequenos():
    from app.mapas import mapa_da_missao

    world = _turno(initial_world(_hero(), SAL), lambda w: (_revelar(w, "lacre"), w.update(local="Armazém alagado do cais")))
    mapa = mapa_da_missao("livro-do-sal", world)
    nos = {n["id"]: n for n in mapa["nos"] if n["tipo"] == "ponto"}
    assert nos["pdi-sacos"]["estado"] == "concluido" and nos["pdi-homem"]["estado"] == "pendente"
    assert "pdi-porta" in nos  # visto: está no armazém
    oculto = mapa_da_missao("livro-do-sal", initial_world(_hero(), SAL))
    assert not [n for n in oculto["nos"] if n["tipo"] == "ponto"]
