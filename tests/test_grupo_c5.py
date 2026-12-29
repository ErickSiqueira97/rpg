"""Fase C5: as campanhas em grupo novas. Mesa com 2 e com 6 heróis, chefe que cresce com o grupo, reforços do
chefe invocador, recompensa só de história no fim e nomes sem vocabulário do mar."""

import json
import re
import unicodedata

import httpx
import pytest

from app.banners import _PREVISTAS
from app.config import Settings
from app.factory import create_app
from app.grupo_historias import HISTORIAS, historias_publicas
from app.items import ITEMS
from app.mapas import objetivo_do_marco

# campanha -> (rank mínimo, nível, noites, item do fim, nome do chefe da noite I, vida base dele)
NOVAS = {
    "grupo-leilao-ponteiro": ("C", 6, 2, "mascara_de_lance", "Autômato dos Lances", 40),
    "grupo-cacada-cervo": ("B", 9, 2, "apito_de_vidro", "Loba de Aguada", 56),
    "grupo-cerco-bastiao": ("A", 13, 3, "flamula_bastiao", "Batedor de Cinza", 70),
}
MAR = ("mar", "mares", "mare", "porto", "navio", "naufragio", "pirata", "ancora", "cardume", "convés", "conves", "marujo")

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
NOMES = ("ana", "bia", "caio", "duda", "eli", "fabi")


def _fold(t):
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa6(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in NOMES:
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            ch = (await client.post("/api/personagens", headers=headers, json={**SHEET, "nome": name.title()})).json()
            uid = app.state.store.user_by_token(token).id
            ficha = app.state.store.get_character(uid, ch["id"])
            # Rank S na Guilda: a mesa testa a campanha, não o portão de rank.
            ficha.sheet = {**(ficha.sheet or {}), "guilda": {**((ficha.sheet or {}).get("guilda") or {}), "rank": "S"}}
            app.state.store.update_character_sheet(ficha)
            players[name] = {"h": headers, "c": ch["id"], "uid": uid}
        yield client, players, app
    app.state.store.close()


def _mundo(app, gid):
    row = app.state.store._db.execute("SELECT world_json, dados_json, ato FROM grupos WHERE id = ?", (gid,)).fetchone()
    return json.loads(row[0]), json.loads(row[1]), row[2]


def _gravar(app, gid, w):
    app.state.store._db.execute("UPDATE grupos SET world_json = ? WHERE id = ?", (json.dumps(w), gid))
    app.state.store._db.commit()


async def _comecar(client, p, historia, nomes):
    anfitriao, *convidados = nomes
    criada = (await client.post("/api/grupos", headers=p[anfitriao]["h"], json={
        "historiaId": historia, "personagemId": p[anfitriao]["c"], "convidados": list(convidados)})).json()
    assert "id" in criada, criada
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados.
    await client.post(f"/api/grupos/{criada['id']}/aceitar", headers=p[anfitriao]["h"], json={"personagemId": p[anfitriao]["c"]})
    for nome in convidados:
        await client.post(f"/api/grupos/{criada['id']}/aceitar", headers=p[nome]["h"], json={"personagemId": p[nome]["c"]})
    m = (await client.post(f"/api/grupos/{criada['id']}/iniciar", headers=p[anfitriao]["h"])).json()
    return criada["id"], m


async def _rodada(client, p, gid, nomes, texto="Seguro a minha frente"):
    r = None
    for nome in nomes:
        r = await client.post(f"/api/grupos/{gid}/acao", headers=p[nome]["h"], json={"texto": texto, "pronto": True})
    return r.json()


@pytest.mark.parametrize("hid", list(NOVAS))
def test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(hid):
    rank, nivel, noites, item, _chefe, _vida = NOVAS[hid]
    c = HISTORIAS[hid]
    assert (c.rank_minimo, c.recommended_level, len(c.atos), c.recompensa_item) == (rank, nivel, noites, item)
    assert len(c.resumo_atos) == noites and c.minimo == 2 and c.maximo == 8
    niveis = [a.script.recommended_level for a in c.atos]
    assert niveis == sorted(niveis) and niveis[0] == nivel
    for ato in c.atos:
        s = ato.script
        assert len(ato.frentes) >= 2 and ato.final_frente in dict(ato.frentes)
        assert all(i["frente"] in dict(ato.frentes) for i in ato.inimigos_frente)
        assert [m[2] for m in s.markers][-1] == "final" and s.final_enemy
        for chave, rotulo, _tipo in s.markers:
            assert not objetivo_do_marco(s.id, chave, rotulo).startswith("A cumprir")
        assert s.id in _PREVISTAS
    assert hid in _PREVISTAS
    publica = next(h for h in historias_publicas() if h["id"] == hid)
    assert publica["rankMinimo"] == rank and publica["recompensa"]["itens"] == [ITEMS[item]["nome"]]


@pytest.mark.parametrize("hid", list(NOVAS))
def test_recompensa_so_de_historia_e_nomes_sem_mar(hid):
    item = ITEMS[NOVAS[hid][3]]
    assert item["mecanica"] == {} and item["origem"] == ["campanha_grupo"]
    c = HISTORIAS[hid]
    nomes = [c.title, c.place] + [a.script.title for a in c.atos] + [n for a in c.atos for _f, n in a.frentes]
    nomes += [a.script.final_enemy[1] for a in c.atos] + [i["nome"] for a in c.atos for i in a.inimigos_frente]
    for nome in nomes:
        palavras = set(re.findall(r"[a-z]+", _fold(nome)))
        assert not palavras & set(MAR), nome


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(NOVAS))
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid):
    client, p, app = mesa6
    _rank, _nivel, _noites, _item, chefe, vida = NOVAS[hid]
    for nomes in (NOMES[:2], NOMES):
        gid, m = await _comecar(client, p, hid, nomes)
        assert m["estado"] == "ativo" and len(m["jogadores"]) == len(nomes)
        w, _d, _a = _mundo(app, gid)
        final = next(i for i in w["inimigos"] if i["nome"] == chefe)
        n = len(nomes)
        # Fase 4.2+4.4: a tabela do estudo (×1,7 com 2 heróis, ×4,8 com 6) no lugar de (n + 1) / 2.
        assert final["vidaMax"] == round(vida * {2: 1.7, 6: 4.8}[n])
        # Cada herói começa numa frente; a mesa termina para liberar os jogadores para a próxima.
        assert len({h["local"] for h in w["grupo"]["herois"].values()}) == min(n, len(HISTORIAS[hid].atos[0].frentes))
        for nome in nomes:  # mesa única: todos saem, não só o anfitrião
            await client.post(f"/api/grupos/{gid}/sair", headers=p[nome]["h"])


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(NOVAS))
async def test_campanha_inteira_com_6_herois_ate_o_item(mesa6, hid):
    client, p, app = mesa6
    c = HISTORIAS[hid]
    gid, _m = await _comecar(client, p, hid, NOMES)
    for indice, ato in enumerate(c.atos):
        w, dados, numero = _mundo(app, gid)
        assert numero == indice
        jogador = p[NOMES[0]]
        params = {"personagemId": jogador["c"]}
        painel = (await client.get("/api/aventuras", headers=jogador["h"], params=params)).json()
        previa = next(h for h in painel["campanhas"] if h["id"] == hid)
        assert not previa["listaAtos"][indice]["banner"].get("fechado")
        assert all(a["banner"]["fechado"] for a in previa["listaAtos"][indice + 1:])
        rota = f"/api/aventuras/{hid}/mapas"
        assert len((await client.get(rota, headers=jogador["h"], params=params)).json()["mapas"]) == indice + 1
        assert len((await client.get(rota, headers=jogador["h"])).json()["mapas"]) == 1
        assert (await client.get(rota, headers=p[NOMES[1]]["h"], params=params)).status_code == 404
        if ato.final_invocador:
            depois = await _rodada(client, p, gid, NOMES)
            w, dados, _n = _mundo(app, gid)
            chamados = [i for i in w["inimigos"] if str(i.get("id", "")).startswith("invocado_")]
            assert chamados and chamados[0]["nome"] == (ato.invocado or {}).get("nome", chamados[0]["nome"])
            assert any(ato.invocado.get("nome", "").lower() in msg["texto"].lower() or "volta a andar" in msg["texto"]
                       for msg in depois["mensagens"] if msg["papel"] == "sistema") if ato.invocado else True
        w.update(objetivoStatus="concluida", recompensaElegivel=True)
        _gravar(app, gid, w)
        fim = await _rodada(client, p, gid, NOMES)
    assert fim["estado"] == "encerrado" and fim["resultado"] == "vitoria"
    for nome in NOMES:
        ficha = app.state.store.get_character(p[nome]["uid"], p[nome]["c"])
        assert ITEMS[c.recompensa_item]["nome"] in (ficha.satchel or {}).get("inventario", [])


def test_previa_das_noites_respeita_o_progresso():
    for h in historias_publicas():
        campanha = HISTORIAS[h["id"]]
        assert h["nomesAtos"] == [a["titulo"] for a in h["listaAtos"]]
        for i, noite in enumerate(h["listaAtos"][1:], 1):
            assert noite["titulo"] == f"Noite {i + 1}"
            assert noite["resumo"] == "Por descobrir."
            assert noite["banner"]["fechado"] and not noite["banner"]["motivos"]
        abertas = next(c for c in historias_publicas({h["id"]: len(campanha.atos) - 1}) if c["id"] == h["id"])
        assert abertas["nomesAtos"] == [a["titulo"] for a in abertas["listaAtos"]]
        assert all(not a["banner"].get("fechado") for a in abertas["listaAtos"])
