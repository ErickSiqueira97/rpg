"""Fase 1d, cluster duelo e regras do motor: um teste (ou mais) por bug do relatório do Erick."""
import httpx
import pytest

from app.config import Settings
from app.engine import duel
from app.engine.duel import fight, profile_from_character
from app.factory import create_app
from app.pvp import fighter_snapshot, level_window
from app.story import Character

ATTRS = {"forca": 12, "agilidade": 16, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}


class _Seq:
    def __init__(self, values):
        self.values = iter(values)

    def randint(self, _a, _b):
        return next(self.values, 1)


def _sombra_com_adaga(nivel=2, vida=24):
    sheet = {"classeId": "sombra", "nivel": nivel, "vidaMax": vida, "racaId": "humano"}
    c = Character("c1", "u1", "Kong", "Porto", "Sombra", "", dict(ATTRS), sheet)
    c.satchel = {"inventario": [], "equipados": {"arma": {"id": "adaga"}}}
    return c


# ---------------------------------------------------------------- bug 1
def test_bug1_simulador_le_pv_e_arma_da_ficha():
    perfil = profile_from_character(_sombra_com_adaga())
    assert perfil["vidaMax"] == 24 and perfil["vida"] == 24
    assert perfil["dado"] == 4 and perfil["arma"] == "Adaga" and perfil["ataques"] == 1
    _dano, linha = duel._strike(_Seq([15, 3]), perfil, {"nome": "Alvo", "ca": 10, "vida": 30, "vidaMax": 30}, False)
    assert "1d4 (Adaga)+3" in linha


def test_bug1_duelo_pvp_le_pv_e_arma_da_ficha_no_nivel_real():
    snap = fighter_snapshot(_sombra_com_adaga())
    assert snap["nivel"] == 2 and snap["vidaMax"] == 24
    assert snap["dado"] == 4 and snap["arma"] == "Adaga" and snap["tipoDano"] == "perfurante"


def test_bug1_ataque_extra_vem_rotulado_e_explicado():
    hero = _sombra_com_adaga(nivel=5, vida=40)
    hero.sheet["classeId"] = "espadachim"
    perfil = profile_from_character(hero)
    assert perfil["ataques"] == 2
    alvo = {**profile_from_character(hero), "nome": "Espelho", "vida": 999, "vidaMax": 999}
    linhas = fight(perfil, alvo, "extra")["linhas"]
    assert any("(2º ataque, Ataque Extra da classe no nível 5)" in linha for linha in linhas)


def test_bug1_marco_de_dano_aparece_com_o_nome():
    perfil = {"nome": "A", "ataque": 5, "dado": 6, "mod": 1, "danoExtra": 2, "danoExtraNotas": ["mão firme +2"]}
    _d, linha = duel._strike(_Seq([15, 3]), perfil, {"nome": "B", "ca": 10, "vida": 30, "vidaMax": 30}, False)
    assert "1d6+1+2 (mão firme +2)" in linha


def test_bug1_janela_de_nivel_do_ranqueado():
    assert level_window(0) == 2 and level_window(6 * 3600) == 3 and level_window(24 * 3600) == 4


SHEET = {"nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
         "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


@pytest.mark.asyncio
async def test_bug1_fila_pareia_por_nivel_proximo(tmp_path):
    t = {"agora": 1_800_000_000}
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=lambda: t["agora"])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ids = {}
        for nome in ("ana", "bia", "caio"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            ids[nome] = (h, ficha["id"])
        duels, store = app.state.duels, app.state.store
        # Nível real: Ana 1, Bia 6 (longe demais), Caio 3 (dentro de ±2 da Ana).
        for nome, nivel in (("bia", 6), ("caio", 3)):
            ficha = store.get_character(store.user_by_username(nome).id, ids[nome][1])
            ficha.sheet = {**(ficha.sheet or {}), "nivel": nivel}
            store.update_character_sheet(ficha)
        await client.post("/api/ranqueada/fila", headers=ids["ana"][0], json={"personagemId": ids["ana"][1]})
        await client.post("/api/ranqueada/fila", headers=ids["bia"][0], json={"personagemId": ids["bia"][1]})
        assert duels.match(t["agora"]) == []
        await client.post("/api/ranqueada/fila", headers=ids["caio"][0], json={"personagemId": ids["caio"][1]})
        status = (await client.get("/api/ranqueada", headers=ids["ana"][0])).json()
        assert status["duelo"]
        duelo = (await client.get(f"/api/duelos/{status['duelo']}", headers=ids["ana"][0])).json()
        assert {f["usuario"] for f in duelo["lutadores"]} == {"ana", "caio"}
    app.state.store.close()


# ---------------------------------------------------------------- bug 2
from app.engine.resolve import resolve_action  # noqa: E402


def _desperto_com_pele(reserva="plena", classe="desperto"):
    attrs = {"forca": 10, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 10, "essencia": 16}
    sheet = {"classeId": classe, "nivel": 3, "viaId": "aura", "reserva": reserva, "peMax": 10, "pe": 10,
             "tecnicasAprendidas": ["aura_pele_ferro"], "deck": ["aura_pele_ferro"]}
    return Character("c2", "u2", "Nara", "Porto", "Desperta", "", attrs, sheet)


def _mundo_duelo():
    return {"vida": 20, "vidaMax": 20, "vidaTemp": 0, "pe": 10, "peMax": 10, "energia": 10, "energiaMax": 10, "zona": "corpo",
            "condicoes": [], "inventario": [], "equipados": {}, "pvp": True, "emCombate": True,
            "inimigos": [{"id": "oponente", "nome": "Kong", "vida": 30, "vidaMax": 30, "ca": 13, "ativo": True, "zona": "corpo",
                          "ataque": 4, "dado": 6, "danoMod": 2, "tipoDano": "cortante"}]}


def test_bug2_pele_de_ferro_no_duelo_e_tecnica_mesmo_com_o_arbitro_dizendo_salvaguarda():
    res = resolve_action(character=_desperto_com_pele(), world=_mundo_duelo(), action="Uso Pele de Ferro.",
                         intent={"tipo": "salvaguarda", "intencao": "teste", "atributo": "vigor", "cd": 5},
                         seed="pele", mode="missao", profile="normal", abertura=False, now=0)
    mundo = res["mundo"]
    assert 6 <= int(mundo["vidaTemp"]) <= 12  # 2d4 + 4
    assert int(mundo["pe"]) == 8  # círculo 1: 2 PE
    assert not any("CD 5" in linha for linha in res["linhas"])
    assert any("PV temporários" in linha for linha in res["linhas"])


def test_bug2_foco_que_soma_no_ataque_de_tecnica_aparece_com_o_nome():
    from app.engine.effects import bonus_ataque_tecnica_notas

    mundo = {"equipados": {}, "efeitosTemporarios": [{"nome": "Tinta de Foco", "efeito": {"tipo": "bonus_ataque", "bonus": 1, "tecnica": True}}]}
    assert bonus_ataque_tecnica_notas(mundo) == (1, ["Tinta de Foco +1"])


# ---------------------------------------------------------------- bug 3
def test_bug3_carta_diz_os_dados_que_o_motor_rola():
    from types import SimpleNamespace

    from app.engine import magias_srd
    from app.techniques import TECNICAS, dados_de_dano, regra

    sheet = {"classeId": "grimorista", "nivel": 5, "viaId": "grimorio", "reserva": "plena"}
    attrs = {k: 14 for k in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}
    for tid, t in TECNICAS.items():
        efeito = t.get("efeito") or {}
        if t["modo"] not in {"ataque", "area"} or efeito.get("semDano"):
            continue
        r = regra(t, sheet, attrs)
        ns = SimpleNamespace(efeito=efeito, mod=2, dmg_type="fogo", tecnica=t)
        magias_srd.ajustar_tecnica(ns, "")
        qtd = ns.dados_proprios or dados_de_dano(int(t["circulo"]), 5)
        assert r["dados"] == {"qtd": qtd, "lados": ns.lados}, tid
        assert (r["fixo"] if not r["somaMod"] else 2) == ns.fixo_base, tid


def test_bug3_folhear_o_amanha_nao_tem_dano_na_carta_nem_no_motor():
    from app.techniques import TECNICAS, regra

    r = regra(TECNICAS["magia_adivinhacao"], {"nivel": 3, "viaId": "aura", "reserva": "plena"}, {})
    assert r["dados"] is None and r["media"] is None
    roda = regra(TECNICAS["magia_roda_cura"], {"nivel": 3, "viaId": "fe", "reserva": "plena"}, {"essencia": 18})
    assert roda["dados"] == {"qtd": 2, "lados": 8} and roda["somaMod"] is True


# ---------------------------------------------------------------- bug 6
def test_bug6_custo_unico_painel_carta_e_cobranca():
    from app.techniques import TECNICAS, carta, custo_da_tecnica, estado_tecnicas

    pele = TECNICAS["aura_pele_ferro"]
    marcial = {"classeId": "sombra", "nivel": 3, "viaId": "aura", "reserva": "marcial", "deck": ["aura_pele_ferro"],
               "tecnicasAprendidas": ["aura_pele_ferro"]}
    custo = custo_da_tecnica(pele, marcial)
    assert custo["custoBase"] == 2 and custo["custoPe"] == 1
    assert custo["custoTexto"] == "2 PE · você paga 1 PE (reserva marcial)"
    linha = next(t for t in estado_tecnicas(marcial, {})["tecnicas"] if t["id"] == "aura_pele_ferro")
    assert linha["custoBase"] == 2 and linha["custoPe"] == 1 and linha["regra"]["custoPe"] == 1
    assert carta(pele, {"reserva": "plena", "nivel": 3}, {}, "preparada")["custoTexto"] == "2 PE"
    # A cobrança no motor é a mesma: o herói marcial gasta 1 PE.
    heroi = _desperto_com_pele(reserva="marcial", classe="sombra")
    res = resolve_action(character=heroi, world=_mundo_duelo(), action="Uso Pele de Ferro.", intent={"tipo": "tecnica"},
                         seed="custo", mode="missao", profile="normal", abertura=False, now=0)
    assert int(res["mundo"]["pe"]) == 9


# ---------------------------------------------------------------- bug 4
def _espadachim_n5():
    attrs = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}
    return Character("c3", "u3", "Lia", "Porto", "Espadachim", "", attrs, {"classeId": "espadachim", "nivel": 5, "vidaMax": 44})


def _ataque_duplo(seed):
    mundo = {"vida": 44, "vidaMax": 44, "zona": "corpo", "condicoes": [], "inventario": [], "emCombate": True, "pvp": True,
             "inimigos": [{"id": "o", "nome": "Ogro", "vida": 200, "vidaMax": 200, "ca": 16, "ativo": True, "zona": "corpo"}]}
    return resolve_action(character=_espadachim_n5(), world=mundo, action="Ataco o ogro.", intent={"tipo": "ataque"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def _coerente(r):
    acerto = r["critico"] or (r["usado"] != 1 and r["total"] >= r["cd"])
    return (r["resultado"] == "sucesso") == acerto and (r["dano"] > 0) == acerto


def test_bug4_cada_golpe_tem_os_proprios_numeros():
    vistos = set()
    for i in range(40):
        res = _ataque_duplo(f"duplo-{i}")
        rol = res["rolagem"]
        golpes = rol["golpes"]
        assert len(golpes) == 2 and golpes[1]["rotulo"] == "2º ataque (Ataque Extra)"
        assert all(_coerente(g) for g in golpes) and _coerente(rol)
        assert rol["danoTotal"] == sum(g["dano"] for g in golpes)
        assert any(linha.startswith("⚔️ 2º ataque (Ataque Extra):") for linha in res["linhas"])
        d20 = [g for g in res["mesa"]["grupos"] if g["dados"] and g["dados"][0]["tipo"] == "d20" and g["quem"] == "jogador"]
        assert [g["resumo"]["total"] for g in d20] == [g["total"] for g in golpes]
        assert d20[1]["rotulo"] == "Seu 2º ataque (Ataque Extra)"
        vistos.add(tuple(g["resultado"] for g in golpes))
    assert ("falha", "sucesso") in vistos  # o caso do bug: o resumo antigo dizia Acerto com o d20 do golpe errado
