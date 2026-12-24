"""Molde ACHADO com investigação (frente rotina-achado, mandato do Erick de 20/12).

O guardião do relicário é um ator do motor de NPCs (app/engine/npcs.py), com 4 pistas e CD por rank.
Os testes conferem as 30 instâncias pelo caminho de verdade (initial_world, o mesmo do início de missão),
o encanamento genérico de extras do molde (que não pode vazar para os outros moldes) e o começo de uma rotina
jogada pela API, com um narrador roteirizado que só manda o que um modelo de verdade mandaria (o local)."""

import json
import re

import httpx
import pytest

from app import llm_fake
from app import rotina as R
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine import npcs
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.llm_respostas import Piece
from app.story import Character, initial_world
from app.validar_historias import validar_roteiro
from test_guilda_rank import FICHA_API, _conta

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 14, "essencia": 10}
METODOS_DE_PISTA = {"observar", "investigar", "conversar", "seguir"}
CD_BASE = {"observar": 12, "investigar": 13, "conversar": 13, "seguir": 13}  # rank E: a do livro-do-sal
DEGRAU = {"E": 0, "D": 0, "C": 1, "B": 2, "A": 3, "S": 4}  # tabela do doc da fase

ACHADOS = sorted(rid for rid in R.ROTINAS if rid.startswith("rotina-achado-"))
# Recado fora da premissa: o perseguidor dele é ator vigilante por desenho (molde de furtividade, com
# ambiente declarado) — não é vazamento do encanamento do achado. Os demais moldes seguem sem atores.
OUTROS = sorted(rid for rid in R.ROTINAS
                if not rid.startswith(("rotina-achado-", "rotina-recado-")))


def _heroi():
    return Character("c", "u", "Lia", "Véspera", "sombra", "", dict(ATTRS),
                     ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


def _lugar(rid: str) -> dict:
    return next(lugar for lugar in R.LUGARES if lugar["id"] == rid.split("-")[2])


def _rank(rid: str) -> str:
    return rid.split("-")[3].upper()


def _textos(valor) -> list[str]:
    if isinstance(valor, str):
        return [valor]
    if isinstance(valor, dict):
        valor = list(valor.values())
    if isinstance(valor, (list, tuple)):
        return [t for v in valor for t in _textos(v)]
    return []


def _mundo(rid: str) -> dict:
    """O mundo do início da missão, pelo mesmo caminho do jogo (initial_world chama npcs.preparar_atores)."""
    return initial_world(_heroi(), R.ROTINAS[rid])


# --------------------------------------------------------------------------- as 30 instâncias


def test_trinta_achados_validos():
    assert len(ACHADOS) == len(R.LUGARES) * len(R.NIVEL_DO_RANK) == 30
    assert [e for rid in ACHADOS for e in validar_roteiro(R.ROTINAS[rid])] == []


@pytest.mark.parametrize("rid", ACHADOS)
def test_guardiao_e_ator_do_motor_no_inicio_da_missao(rid):
    script = R.ROTINAS[rid]
    lugar = _lugar(rid)
    world = _mundo(rid)
    atores = npcs.atores(world)  # vivem em world["segredos"]["atores"]
    assert [a["id"] for a in atores] == ["guardiao_relicario"]
    ator = atores[0]
    # Ligado ao inimigo final da instância: o nome real é o do lugar e o público é a aparência.
    assert ator["inimigoId"] == script.final_enemy[0] == f"rotina_achado_{lugar['id']}_{_rank(rid).lower()}"
    assert ator["nomeReal"] == lugar["inimigos"]["achado"]
    inimigo = next(i for i in world["inimigos"] if i["id"] == ator["inimigoId"])
    assert inimigo["nome"] == ator["nomePublico"] != ator["nomeReal"]
    assert npcs.ator_do_inimigo(world, inimigo) is ator
    # Estado inicial do motor, perfil conhecido, marco de identificação existente e bloqueado até identificar.
    assert ator["perfil"] in npcs.PERFIS
    assert ator["revelado"] is False and ator["estado"] == "normal" and ator["emCena"] is False
    assert ator["marcoAoIdentificar"] == "pistaSeguida" in {m[0] for m in script.markers}
    assert world["progressoConclusao"]["pistaSeguida"] is False
    # Ambiente do lugar e textos todos resolvidos (nada de {campo} cru).
    assert world["ambiente"]["luz"] in {"claro", "penumbra", "escuro"} and world["ambiente"]["cobertura"] == "parcial"
    assert [t for t in _textos(ator) if "{" in t or "}" in t] == []
    # O narrador recebe o segredo marcado como tal.
    contexto = "\n".join(npcs.contexto_narrador(world))
    assert "SEGREDO" in contexto and ator["segredo"] in contexto


@pytest.mark.parametrize("rid", ACHADOS)
def test_pistas_bem_formadas_e_cd_por_rank(rid):
    ator = npcs.atores(_mundo(rid))[0]
    pistas = ator["pistas"]
    assert len(pistas) == 4 and len({p["id"] for p in pistas}) == 4
    assert {p["metodo"] for p in pistas} == METODOS_DE_PISTA
    for pista in pistas:
        assert pista["peso"] in (1, 2) and pista["revelada"] is False and pista["texto"].strip()
        assert pista["cd"] == CD_BASE[pista["metodo"]] + DEGRAU[_rank(rid)]
        assert 12 <= npcs._cd_pista(ator, pista) <= 17  # dentro do teto do motor (25), parcimônia até o S


def test_degrau_de_cd_segue_a_tabela_do_doc():
    assert {rank: R._degrau_de_cd(nivel) for rank, nivel in R.NIVEL_DO_RANK.items()} == DEGRAU


@pytest.mark.parametrize("rid", ACHADOS)
def test_identificacao_alcancavel_e_pede_investigacao(rid):
    ator = npcs.atores(_mundo(rid))[0]
    pesos = {p["metodo"]: p["peso"] for p in ator["pistas"]}
    exigido = ator["pistasParaIdentificar"]
    assert sum(pesos.values()) >= exigido + 2  # folga: dá para errar uma pista e ainda identificar
    assert max(pesos.values()) < exigido  # uma pista sozinha não entrega o segredo


@pytest.mark.parametrize("rid", ACHADOS)
def test_textos_publicos_nao_entregam_a_identidade(rid):
    """O que o jogador lê antes de identificar (objetivo, título, aparência, pistas) não cita o nome secreto."""
    script = R.ROTINAS[rid]
    world = _mundo(rid)
    ator = npcs.atores(world)[0]
    publicos = [script.title, script.objective, ator["nomePublico"], ator["referencia"], ator["rastroFuga"],
                *(p["texto"] for p in ator["pistas"])]
    assert [(t, npcs.vazamentos(t, world)) for t in publicos if npcs.vazamentos(t, world)] == []


@pytest.mark.parametrize("rid", ACHADOS)
def test_sitio_do_guardiao_esta_no_roteiro(rid):
    """O ator entra em cena quando o local narrado contém a chave do sítio; o beat que leva até lá a nomeia."""
    script = R.ROTINAS[rid]
    ator = npcs.atores(_mundo(rid))[0]
    chave = npcs._fold(ator["locais"][0])
    assert chave and chave in npcs._fold(script.beats[1]) and chave in npcs._fold(script.beats[2])
    world = _mundo(rid)
    world["local"] = R._GUARDIOES_DO_ACHADO[_lugar(rid)["id"]]["sitio"]
    assert npcs.em_cena(npcs.atores(world)[0], world) is True


def test_guardioes_diferentes_por_lugar():
    por_lugar = {_lugar(rid)["id"]: npcs.atores(_mundo(rid))[0] for rid in ACHADOS if rid.endswith("-e")}
    for campo in ("nomePublico", "segredo", "identidade"):
        assert len({a[campo] for a in por_lugar.values()}) == len(R.LUGARES), campo
    assert len({p["texto"] for a in por_lugar.values() for p in a["pistas"]}) == 4 * len(R.LUGARES)


def test_instancias_nao_compartilham_os_extras():
    a, b = R.ROTINAS["rotina-achado-vespera-e"], R.ROTINAS["rotina-achado-vespera-s"]
    assert a.atores[0] is not b.atores[0] and a.atores[0]["pistas"] is not b.atores[0]["pistas"]
    assert a.atores[0]["pistas"][0]["cd"] == 12 and b.atores[0]["pistas"][0]["cd"] == 16
    # O molde guarda a CD do rank E: montar de novo não acumula o degrau.
    modelo = next(m for m in R.MODELOS if m[0] == "achado")
    assert modelo[6]["atores"][0]["pistas"][0]["cd"] == 12
    assert R._montar(modelo, R.LUGARES[0], "S").atores[0]["pistas"][0]["cd"] == 16


# --------------------------------------------------------------------------- o encanamento não vaza


@pytest.mark.parametrize("rid", OUTROS)
def test_outros_moldes_seguem_sem_atores(rid):
    script = R.ROTINAS[rid]
    assert script.atores == () and script.ambiente == () and script.pontos == ()
    world = initial_world(_heroi(), script)
    assert npcs.atores(world) == [] and "ambiente" not in world


def test_molde_sem_extras_monta_como_antes():
    """_montar com a tupla de 6 itens (sem extras) dá o mesmo roteiro que com extras vazios."""
    for modelo in R.MODELOS:
        if len(modelo) == 7 and modelo[6]:
            continue  # molde COM extras (achado, praga) está fora da premissa deste teste
        assert len(modelo) == 6
        for lugar in R.LUGARES:
            for rank in R.NIVEL_DO_RANK:
                assert R._montar(modelo, lugar, rank) == R._montar((*modelo, {}), lugar, rank)
                assert R._montar(modelo, lugar, rank) == R.ROTINAS[f"rotina-{modelo[0]}-{lugar['id']}-{rank.lower()}"]


# --------------------------------------------------------------------------- jogada pela API

RID = "rotina-achado-vespera-e"
# (trecho da ação, teste que o árbitro pede, local que o narrador manda)
ROTEIRO = [
    ("vou até a pedreira abandonada", ("nenhum", "", ""), "a pedreira abandonada"),
    ("examino o selo de pedra partido", ("pericia", "intelecto", "investigacao"), ""),
    ("observo a estátua rachada", ("pericia", "percepcao", "percepcao"), ""),
]


def _decisao(acao: str) -> tuple[dict, str]:
    for trecho, (tipo, atributo, pericia), local in ROTEIRO:
        if trecho in acao.lower():
            teste = {"tipo": tipo, "atributo": atributo, "pericia": pericia, "dificuldade": "medio", "vantagem": "nenhuma"}
            return ({"intencao": "investigar" if tipo == "pericia" else "nenhum", "teste": teste,
                     "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                     "ganchos": {"sucesso": "a cena avança", "falha": "a cena complica"}}, local)
    return json.loads(llm_fake.fake_intent([{"content": acao}])), ""


def _acao(messages) -> str:
    ultima = messages[-1].get("content") or ""
    achadas = re.findall(r"<acao_do_jogador[^>]*>(.*?)</acao_do_jogador>", ultima, re.S)
    if achadas:
        return achadas[-1]
    return ultima.rsplit("AÇÃO", 1)[-1] if "AÇÃO" in ultima else ultima


@pytest.fixture
async def rotina_achado(tmp_path, monkeypatch):
    """Narrador roteirizado: decide o teste pela ação e só move o herói (local), como um modelo de verdade."""

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        decisao, local = _decisao(_acao(messages))
        estado = {"beat": "A cena avança.", "quando": "depois", **({"local": local} if local else {})}
        if expect == "json":
            if '"narrativa":{"cena"' in (messages[0].get("content") or ""):
                com_teste = decisao["teste"]["tipo"] != "nenhum"
                decisao["narrativa"] = {"cena": "" if com_teste else "A cena avança.",
                                        "sucesso": "A cena avança." if com_teste else "",
                                        "falha": "A cena avança." if com_teste else ""}
                decisao["estado"] = estado
            yield Piece(text=json.dumps(decisao, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\nA cena avança.\n</narrativa>\n<estado>\n{json.dumps(estado)}\n</estado>",
                    model="fake")

    from app.engine import acao_testes

    monkeypatch.setattr(llm_fake.FakeGateway, "stream", stream)
    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: ([15], 15, "normal"))
    monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [R.ROTINAS[RID]])
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "achado_um")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        uid = app.state.store.user_by_username("achado_um").id
        yield client, h, pid, uid, app
    app.state.store.close()


async def test_api_rotina_do_achado_investiga_o_guardiao(rotina_achado):
    client, h, pid, uid, app = rotina_achado
    store = app.state.store
    r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": RID})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"abertura": True})

    def mundo():
        return store.saga_memory(uid, sid)["mundo"]

    w = mundo()
    ator = npcs.atores(w)[0]
    assert ator["id"] == "guardiao_relicario" and ator["emCena"] is False  # começa no Balcão da Guilda
    assert w["inimigos"][0]["nome"] == "Estátua rachada da pedreira"

    async def turno(texto):
        resp = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"texto": texto})
        assert resp.status_code == 200, resp.text
        return resp.json(), mundo()

    # 1. O narrador leva o herói à pedreira: o guardião entra em cena.
    _r, w = await turno("Vou até a pedreira abandonada atrás do rastro do explorador.")
    # O motor leva ao ponto do mapa ("Pedreira abandonada", relato do Bambu de 23/12): antes só o narrador movia.
    assert "pedreira" in w["local"].lower()
    assert npcs.atores(w)[0]["emCena"] is True

    # 2. Examinar o selo: a pista de investigar (peso 2) anda, sem revelar quem ele é.
    _r, w = await turno("Examino o selo de pedra partido na entrada da pedreira.")
    ator = npcs.atores(w)[0]
    assert [p["id"] for p in ator["pistas"] if p["revelada"]] == ["vestigio"]
    assert any("cunha de ferro" in p for p in w["pistas"])
    assert ator["revelado"] is False and w["progressoConclusao"]["pistaSeguida"] is False
    publico = json.dumps(npcs.mundo_publico(w), ensure_ascii=False)
    assert "Sentinela" not in publico and "canteiros antigos" not in publico

    # 3. Observar a estátua: peso 3, as pistas se encaixam e o marco da pista fica cumprido antes do confronto.
    _r, w = await turno("Observo a estátua rachada de longe, com atenção.")
    ator = npcs.atores(w)[0]
    assert ator["revelado"] is True and w["progressoConclusao"]["pistaSeguida"] is True
    assert w["inimigos"][0]["nome"] == "Sentinela de Pedra Rachada"
    assert w["progressoConclusao"]["guardiaoVencido"] is False  # o confronto continua sendo o desfecho
