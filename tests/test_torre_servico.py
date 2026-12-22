"""Torre Infinita, PR 11: o serviço e as rotas da Torre, pela API (o app inteiro, como o jogador usa).

- Solo de ponta a ponta: abrir → vencer → intervalo → descansar → recuar, e o recorde aparece no quadro Solo com a
  temporada que o painel lê (gancho do PR 10).
- Grupo até a votação: a mesa da Torre no saguão, o anfitrião começa (a subida nasce da mesa), cada um manda a ação,
  a rodada roda com todos, a mesa vence e vota; o quadro Grupo recebe a mesa quando todos recuam.
- As travas: nível mínimo, herói já na Torre, subida de outra conta, fuga e descanso por texto, o ``iniciar`` de mesa
  comum com herói na Torre, a linha do Poço fora do relato.
"""

import httpx
import pytest

from app import torre_grupo, torre_marcos, torre_motor
from app.config import Settings
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.torre_servico import limpar_linhas

INICIO = 1_800_000_000
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 16, "essencia": 10}
SHEET = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
ATAQUE = "ataco o guardião com a espada"
ORDEM: dict[str, int] = {}


class Clock:
    def __init__(self):
        self.t = INICIO + 3600

    def __call__(self):
        self.t += 1
        return self.t


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste|{andar}|{turno}")
    monkeypatch.setattr(torre_grupo, "_semente",
                        lambda _subida, andar, rodada_, pid: f"teste|{andar}|{rodada_}|{ORDEM.get(pid, 0)}")


@pytest.fixture
async def jogo(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              liga_inicio=INICIO), now=clock)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    yield client, app
    await client.aclose()
    app.state.store.close()


async def conta(client, app, nome, *, nivel=10, classe="espadachim"):
    token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    ch = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
    store = app.state.store
    uid = store.user_by_token(token).id
    ficha = store.get_character(uid, ch["id"])
    ficha.sheet = blank_sheet(classe, FORTE, level=nivel)
    ficha.attributes = dict(FORTE)
    store.update_character_sheet(ficha)
    if hasattr(store, "update_character_attributes"):
        store.update_character_attributes(ficha)
    ORDEM[ch["id"]] = len(ORDEM) + 1
    return {"h": h, "c": ch["id"], "uid": uid, "nome": nome}


async def post(client, quem, caminho, corpo=None, status=200):
    r = await client.post(caminho, headers=quem["h"], json=corpo or {})
    assert r.status_code == status, r.text
    return r.json()


async def get(client, quem, caminho, status=200):
    r = await client.get(caminho, headers=quem["h"])
    assert r.status_code == status, r.text
    if caminho.startswith("/api/torre"):
        assert r.headers.get("cache-control") == "no-store"
    return r.json()


async def lutar_solo(client, quem, sid, limite=60):
    for _ in range(limite):
        r = await post(client, quem, f"/api/torre/subidas/{sid}/agir", {"personagemId": quem["c"], "texto": ATAQUE})
        if r["estado"] != "em_curso":
            return r
    raise AssertionError("a luta não acabou")


# ------------------------------------------------------------------ solo
@pytest.mark.asyncio
async def test_solo_de_ponta_a_ponta_pela_api(jogo):
    client, app = jogo
    ana = await conta(client, app, "anabel")
    e = await get(client, ana, "/api/torre")
    assert e["temporada"]["id"] == "temporada-1" and e["subida"] is None and e["catalogo"]["andares"] == 20
    assert [h["id"] for h in e["herois"]] == [ana["c"]] and e["herois"][0]["motivo"] is None

    e = await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]})
    s = e["subida"]
    # O 1º andar abre junto com a subida (o equipamento trava na entrada) e a temporada é a do painel.
    assert (s["andar"], s["luta"], s["modalidade"], s["temporada"]) == (1, True, "solo", "temporada-1")
    assert s["guardiao"]["andar"] == 1 and s["guardiao"]["vida"] == s["guardiao"]["vidaMax"] > 0
    (eu,) = s["herois"]
    assert eu["voce"] and eu["pv"] == eu["pvMax"] > 0
    await post(client, ana, "/api/torre/subir", {"personagemId": ana["c"]}, status=409)  # já está na Torre

    r = await lutar_solo(client, ana, s["id"])
    assert r["estado"] == "vitoria" and r["linhas"]
    s = r["subida"]
    assert (s["andar"], s["andarMaximo"], s["etapa"], s["luta"]) == (2, 1, "intervalo", False)
    pv_fim = s["herois"][0]["pv"]
    assert s["relato"] == r["linhas"]  # a retomada lê o relato da trilha
    assert s["guardiao"]["proximo"] and s["guardiao"]["andar"] == 2
    intervalo = s["intervalo"]
    assert intervalo["seguir"]["pode"] and intervalo["recuar"]["pode"] and intervalo["descansar"]["pode"]

    # A retomada (outra leitura, como depois de fechar a aba) mostra o mesmo intervalo, com PV preservado.
    e = await get(client, ana, f"/api/torre?personagem={ana['c']}")
    assert e["subida"]["herois"][0]["pv"] == pv_fim and e["herois"][0]["subidaId"] == s["id"]

    d = await post(client, ana, f"/api/torre/subidas/{s['id']}/descansar", {"personagemId": ana["c"]})
    h = d["subida"]["herois"][0]
    assert h["pv"] == min(h["pvMax"], pv_fim + h["pvMax"] // 4)
    assert d["subida"]["intervalo"]["descansar"] == {**d["subida"]["intervalo"]["descansar"], "pode": False,
                                                     "feito": True}
    await post(client, ana, f"/api/torre/subidas/{s['id']}/descansar", {"personagemId": ana["c"]}, status=409)

    fim = (await post(client, ana, f"/api/torre/subidas/{s['id']}/recuar", {"personagemId": ana["c"]}))["fim"]
    assert (fim["motivo"], fim["estado"], fim["recorde"]["andar"]) == ("recuo", "recuou", 1)

    painel = await get(client, ana, f"/api/torre/painel?quadro=solo&personagem={ana['c']}")
    (linha,) = painel["linhas"]
    assert painel["temporada"] == "temporada-1" and painel["temporadaNome"]
    assert (linha["andar"], linha["heroi"]["id"], linha["minha"], linha["motivo"]) == (1, ana["c"], True, "recuo")
    assert painel["eu"]["posicao"] == 1
    historico = await get(client, ana, "/api/torre/painel?quadro=solo&periodo=historico")
    assert [x["andar"] for x in historico["linhas"]] == [1]
    assert (await get(client, ana, "/api/torre/painel?quadro=grupo"))["total"] == 0

    e = await get(client, ana, "/api/torre")
    assert e["subida"] is None and e["ultima"]["motivo"] == "recuo" and e["ultima"]["recorde"]["andar"] == 1


@pytest.mark.asyncio
async def test_queda_solo_e_aplicada_na_hora(jogo):
    client, app = jogo
    bia = await conta(client, app, "bianca", nivel=3, classe="grimorista")
    s = (await post(client, bia, "/api/torre/subir", {"personagemId": bia["c"]}))["subida"]
    store = app.state.store
    sub = store.torre_subida(s["id"])
    # Um herói a 1 PV no andar 20: a próxima ação do guardião o derruba.
    combate = sub["combate"]
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 4000, andar_atual=20, andar_maximo=19,
                                 etapa="intervalo", combate={**combate, "estado": "vitoria"})
    await post(client, bia, f"/api/torre/subidas/{s['id']}/seguir", {"personagemId": bia["c"]})
    sub = store.torre_subida(s["id"])
    combate = sub["combate"]
    combate["mundo"]["vida"] = 1
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 4001, combate=combate)
    r = await lutar_solo(client, bia, s["id"])
    assert r["estado"] == "derrota" and r["subida"] is None
    assert (r["fim"]["motivo"], r["fim"]["estado"], r["fim"]["pv"]) == ("queda", "caido", 1)
    e = await get(client, bia, "/api/torre")
    assert e["subida"] is None and e["ultima"]["motivo"] == "queda"


@pytest.mark.asyncio
async def test_travas_do_servico(jogo):
    client, app = jogo
    novato = await conta(client, app, "novato", nivel=2)
    r = await client.post("/api/torre/subir", headers=novato["h"], json={"personagemId": novato["c"]})
    assert r.status_code == 409 and r.json()["codigo"] == "torre_nivel"
    assert (await get(client, novato, "/api/torre"))["herois"][0]["motivo"]

    caio = await conta(client, app, "caio")
    duda = await conta(client, app, "duda")
    s = (await post(client, caio, "/api/torre/subir", {"personagemId": caio["c"]}))["subida"]
    # A subida de outra conta não aceita ação (nem com o herói de quem pede).
    await post(client, duda, f"/api/torre/subidas/{s['id']}/agir", {"personagemId": caio["c"], "texto": ATAQUE},
               status=404)
    await post(client, duda, f"/api/torre/subidas/{s['id']}/agir", {"personagemId": duda["c"], "texto": ATAQUE},
               status=404)
    # Fuga, descanso por texto e o Poço: recusados pelo motor, sem gastar turno.
    for texto in ("fujo correndo para a escada", "faço um descanso curto", "peço a restauração do poço"):
        r = await client.post(f"/api/torre/subidas/{s['id']}/agir", headers=caio["h"],
                              json={"personagemId": caio["c"], "texto": texto})
        assert r.status_code == 409, (texto, r.text)
    assert app.state.store.torre_subida(s["id"])["turnos"] == 0
    # Recuar no meio da luta, descansar na luta e votar sozinho: recusados.
    for acao, corpo in (("recuar", {}), ("descansar", {}), ("votar", {"descansar": True}), ("seguir", {})):
        r = await client.post(f"/api/torre/subidas/{s['id']}/{acao}", headers=caio["h"],
                              json={"personagemId": caio["c"], **corpo})
        assert r.status_code == 409, (acao, r.text)
    assert (await client.post(f"/api/torre/subidas/{s['id']}/pular", headers=caio["h"], json={})).status_code == 404
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as anonimo:
        assert (await anonimo.get("/api/torre")).status_code == 401  # sem sessão (o client guarda o cookie)
    assert (await client.get("/api/torre/painel?quadro=xadrez", headers=caio["h"])).status_code == 404


@pytest.mark.asyncio
async def test_temporada_antes_da_liga_nao_abre(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                              liga_inicio=INICIO + 10**8), now=Clock())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    try:
        eva = await conta(client, app, "evandra")
        r = await client.post("/api/torre/subir", headers=eva["h"], json={"personagemId": eva["c"]})
        assert r.status_code == 409 and r.json()["codigo"] == "torre_temporada"
        assert (await get(client, eva, "/api/torre/painel"))["temporada"] is None
    finally:
        await client.aclose()
        app.state.store.close()


def test_linha_do_poco_sai_do_relato():
    linhas = ["Você acerta o guardião.", '🕳️ O Poço chama: "Vença um chefe" cumprido (+108 XP). 1/3 hoje.']
    assert limpar_linhas(linhas) == ["Você acerta o guardião."]


# ------------------------------------------------------------------ grupo
async def mesa_da_torre(client, app, nomes):
    contas = [await conta(client, app, n) for n in nomes]
    anfitriao, *outros = contas
    mesa = await post(client, anfitriao, "/api/grupos", {"historiaId": "torre-infinita",
                                                          "personagemId": anfitriao["c"],
                                                          "convidados": [c["nome"] for c in outros]})
    assert mesa["estado"] == "lobby" and mesa["lugares"] == 8 and mesa["torre"] == {"subidaId": None,
                                                                                    "nivelMinimo": 3}
    for c in outros:
        await post(client, c, f"/api/grupos/{mesa['id']}/aceitar", {"personagemId": c["c"]})
    return contas, mesa["id"]


@pytest.mark.asyncio
async def test_grupo_ate_a_votacao_pela_api(jogo):
    client, app = jogo
    contas, mesa = await mesa_da_torre(client, app, ["gil", "hel", "ivo"])
    gil, hel, ivo = contas
    await post(client, hel, f"/api/torre/mesa/{mesa}/subir", status=403)  # só o anfitrião começa
    # O "Começar" do saguão começa a subida (a mesa fica no saguão; a subida não depende dela).
    vista = await post(client, gil, f"/api/grupos/{mesa}/iniciar")
    sid = vista["torre"]["subidaId"]
    assert sid and vista["estado"] == "lobby"
    e = await get(client, hel, "/api/torre")
    s = e["subida"]
    assert (s["id"], s["modalidade"], s["andar"], s["luta"], s["mesaId"]) == (sid, "grupo", 1, True, mesa)
    assert [h["nome"] for h in s["herois"]] == ["Gil", "Hel", "Ivo"] and s["escala"]["jogadores"] == 3
    assert s["temporada"] == "temporada-1" and s["rodada"]["numero"] == 1 and len(s["rodada"]["faltam"]) == 3
    await post(client, gil, f"/api/torre/mesa/{mesa}/subir", status=409)  # a mesa já tem subida ativa

    # Um herói da mesa não começa outra mesa comum enquanto está na Torre.
    outra = await post(client, hel, "/api/grupos", {"historiaId": "grupo-corvo-marinho", "personagemId": hel["c"]},
                       status=409)
    assert outra["codigo"] == "mesas_abertas"  # a mesa da Torre ainda o senta (a régua de uma mesa por vez)

    for rodada in range(1, 40):
        r = None
        for c in contas:
            atual = (await get(client, c, "/api/torre"))["subida"]
            if atual is None or not atual["luta"]:
                break
            me = next(h for h in atual["herois"] if h["voce"])
            if me["estado"] != "ativo" or me["caido"]:
                continue
            r = await post(client, c, f"/api/torre/subidas/{sid}/agir", {"personagemId": c["c"], "texto": ATAQUE})
            if c is not contas[-1] and r["estado"] == "aguardando":
                assert me["id"] not in r["subida"]["rodada"]["faltam"]
                # Repetir a ação na mesma rodada não muda nada (a ação dada não muda).
                again = await post(client, c, f"/api/torre/subidas/{sid}/agir",
                                   {"personagemId": c["c"], "texto": "outra coisa"})
                assert again["estado"] == "aguardando"
        if r is not None and r["estado"] == "vitoria":
            break
    assert r["estado"] == "vitoria", r
    s = (await get(client, gil, "/api/torre"))["subida"]
    assert s["etapa"] == "intervalo" and s["andarMaximo"] == 1 and s["relato"]
    v = s["intervalo"]["votacao"]
    assert v["pode"] and not v["aberta"] and v["resultado"] is None and len(v["faltam"]) == 3
    await post(client, gil, f"/api/torre/subidas/{sid}/descansar", {"personagemId": gil["c"]}, status=409)

    s = (await post(client, gil, f"/api/torre/subidas/{sid}/votar", {"personagemId": gil["c"], "descansar": True}))
    v = s["subida"]["intervalo"]["votacao"]
    assert v["aberta"] and v["meuVoto"] == "descansar" and v["votos"] == {"descansar": 1, "seguir": 0}
    assert not s["subida"]["intervalo"]["seguir"]["pode"]  # com a votação aberta, o andar não abre
    await post(client, hel, f"/api/torre/subidas/{sid}/seguir", {"personagemId": hel["c"]}, status=409)
    await post(client, hel, f"/api/torre/subidas/{sid}/votar", {"personagemId": hel["c"], "descansar": False})
    s = await post(client, ivo, f"/api/torre/subidas/{sid}/votar", {"personagemId": ivo["c"], "descansar": False})
    v = s["subida"]["intervalo"]["votacao"]
    assert v["resultado"] == "seguir" and not v["aberta"] and s["subida"]["intervalo"]["seguir"]["pode"]

    for c in contas:
        fim = (await post(client, c, f"/api/torre/subidas/{sid}/recuar", {"personagemId": c["c"]}))["fim"]
        assert fim["estado"] == "recuou"
    painel = await get(client, gil, "/api/torre/painel?quadro=grupo")
    (linha,) = painel["linhas"]
    assert linha["mesaId"] == mesa and linha["tamanho"] == 3 and linha["minha"]
    assert [h["nome"] for h in linha["elenco"]] == ["Gil", "Hel", "Ivo"]
    assert linha["nosMarcos"] == [] and linha["andar"] == 1


@pytest.mark.asyncio
async def test_iniciar_de_mesa_comum_e_travado_com_heroi_na_torre(jogo):
    client, app = jogo
    jo = await conta(client, app, "joel")
    ka = await conta(client, app, "kaio")
    await post(client, jo, "/api/torre/subir", {"personagemId": jo["c"]})
    mesa = await post(client, ka, "/api/grupos", {"historiaId": "grupo-corvo-marinho", "personagemId": ka["c"],
                                                  "convidados": ["joel"]})
    await post(client, jo, f"/api/grupos/{mesa['id']}/aceitar", {"personagemId": jo["c"]})
    r = await post(client, ka, f"/api/grupos/{mesa['id']}/iniciar", status=409)
    assert r["codigo"] == "torre_ocupado" and "Joel" in r["mensagem"]
    assert (await get(client, ka, f"/api/grupos/{mesa['id']}"))["torre"] is None


@pytest.mark.asyncio
async def test_mesa_da_torre_recusa_heroi_abaixo_do_nivel(jogo):
    client, app = jogo
    lu = await conta(client, app, "luna", nivel=2)
    r = await post(client, lu, "/api/grupos", {"historiaId": "torre-infinita", "personagemId": lu["c"]}, status=409)
    assert r["codigo"] == "torre_nivel"


# ------------------------------------------------------------------ direitos: conquista derivada
@pytest.mark.asyncio
async def test_titulo_do_10_e_trofeu_do_20_viram_conquistas_da_casa(jogo):
    """Os direitos dos marcos (PR 05) entram no perfil pelo caminho da casa: conquista derivada da métrica
    ``torre_marco_<andar>`` (marco LIQUIDADO). Alcançado em risco não conta; guardado conta."""
    client, app = jogo
    mila = await conta(client, app, "milena")
    perfil = await get(client, mila, "/api/perfil")
    torre = {c["id"]: c for c in perfil["conquistas"] if c["id"].startswith("torre_")}
    assert set(torre) == {"torre_marco_10", "torre_marco_20"} and not any(c["desbloqueada"] for c in torre.values())
    assert torre["torre_marco_10"]["titulo"] == "Vigia do 10º Andar"

    s = (await post(client, mila, "/api/torre/subir", {"personagemId": mila["c"]}))["subida"]
    store = app.state.store
    sub = store.torre_subida(s["id"])
    # A subida chega ao intervalo depois de vencer o 10 (estado forçado, como nos testes do motor; o alcance é o
    # mesmo que a vitória chamaria).
    store.torre_atualizar_subida(s["id"], revisao=sub["revisao"], now=INICIO + 5000, andar_atual=11, andar_maximo=10,
                                 etapa="intervalo", combate={**sub["combate"], "estado": "vitoria"})
    torre_marcos.alcancar(store, s["id"], now=INICIO + 5001)
    e = await get(client, mila, "/api/torre")
    em_risco = e["subida"]["intervalo"]["recuar"]["guarda"]
    assert [m["andar"] for m in em_risco] == [5, 10] and e["subida"]["intervalo"]["runasEmRisco"] == 75
    assert [m["andar"] for m in e["subida"]["intervalo"]["seguir"]["emRisco"]] == [10]  # a queda levaria o maior
    perfil = await get(client, mila, "/api/perfil")
    assert not next(c for c in perfil["conquistas"] if c["id"] == "torre_marco_10")["desbloqueada"]  # ainda em risco

    await post(client, mila, f"/api/torre/subidas/{s['id']}/recuar", {"personagemId": mila["c"]})
    perfil = await get(client, mila, "/api/perfil")
    torre = {c["id"]: c for c in perfil["conquistas"] if c["id"].startswith("torre_")}
    assert torre["torre_marco_10"]["desbloqueada"] and not torre["torre_marco_20"]["desbloqueada"]
    e = await get(client, mila, "/api/torre")
    assert [(d["marco"], d["titulo"]) for d in e["direitos"] if d["titulo"]] == [(10, "Vigia do 10º Andar")]
