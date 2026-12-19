"""Fase 1d, cluster duelo e regras do motor: um teste (ou mais) por bug do relatório do Erick."""
import httpx
import re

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


# ---------------------------------------------------------------- bug 5
from app.engine.acao_testes import pode_rerrolar  # noqa: E402
from app.engine.dados import resumo_mecanico  # noqa: E402

FALHA_TESTE = {"tipo": "teste", "resultado": "falha", "usado": 2, "dados": [2], "mod": 3, "total": 5, "cd": 12,
               "rotulo": "Percepção"}


def _kong_insp():
    sheet = {"classeId": "punho_de_aura", "nivel": 2, "reserva": "plena", "viaId": "aura", "peMax": 6, "inspiracao": True}
    return Character("c", "u", "Kong", "Porto", "Lutador", "", {**ATTRS, "agilidade": 14}, sheet)


def _mundo_insp(**extra):
    w = {"vida": 19, "vidaMax": 19, "pe": 6, "peMax": 6, "zona": "corpo", "condicoes": [], "inventario": [],
         "inimigos": [], "npcs": [], "lugar": "Arena"}
    w.update(extra)
    return w


def _agir(kong, texto, mundo, seed="s", intent=None):
    return resolve_action(character=kong, world=mundo, action=texto, intent=intent or {"tipo": "nenhum", "intencao": "narrar"},
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def test_bug5_inspiracao_mostra_e_soma_o_mesmo_valor():
    res = _agir(_kong_insp(), "Uso minha inspiração", _mundo_insp(ultimaRolagem=dict(FALHA_TESTE)))
    roll = res["rolagem"]
    novo = roll["usado"]
    assert roll["dados"] == [novo] and roll["total"] == novo + 3
    assert f"d20 2 → {novo} ({novo - 2:+d})" in res["linhas"][0]
    resumo = res["mesa"]["resumo"]
    assert resumo["natural"] == novo and resumo["dados"] == [novo]
    assert resumo["natural"] + sum(m["valor"] for m in resumo["modificadores"]) == resumo["total"]
    assert resumo["inspiracao"] == {"antes": 2, "depois": novo}
    assert res["mesa"]["grupos"][0]["rotulo"] == "Inspiração Heroica"


def test_bug5_dado_de_bonus_soma_na_conta_da_mesa():
    mundo = _mundo_insp(ultimaRolagem=dict(FALHA_TESTE), dadosBonus=[{"dado": 6, "fonte": "Bênção"}])
    res = _agir(_kong_insp(), "Uso o dado de bônus", mundo)
    roll = res["rolagem"]
    extra = roll["total"] - 5
    assert 1 <= extra <= 6 and roll["mod"] == 3 + extra
    resumo = resumo_mecanico(roll)
    assert resumo["natural"] + sum(m["valor"] for m in resumo["modificadores"]) == resumo["total"]
    assert f"5 → {roll['total']} (+{extra})" in res["linhas"][0]


def _ataque_com_1_natural():
    lobo = {"id": "lobo", "nome": "Lobo", "vida": 30, "vidaMax": 30, "ca": 12, "ataque": 4, "dado": 6, "danoMod": 2,
            "zona": "corpo", "ativo": True}
    for i in range(400):
        kong = _kong_insp()
        res = _agir(kong, "Ataco o lobo", _mundo_insp(inimigos=[dict(lobo)]), seed=f"n1-{i}",
                    intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Lobo"})
        if (res["rolagem"] or {}).get("usado") == 1:
            kong.sheet = res["sheet"]
            return kong, res
    raise AssertionError("nenhuma semente com 1 natural")


def test_bug5_ataque_com_1_natural_pode_ser_rerrolado():
    kong, res = _ataque_com_1_natural()
    assert pode_rerrolar(res["sheet"], res["mundo"])
    vida_antes = res["mundo"]["inimigos"][0]["vida"]
    depois = _agir(kong, "Uso minha inspiração", res["mundo"], seed="re")
    roll = depois["rolagem"]
    assert depois.get("semRodada") and depois["sheet"]["inspiracao"] is False
    assert roll["inspiracao"]["antes"] == 1 and roll["usado"] == roll["inspiracao"]["depois"]
    assert roll["total"] == roll["usado"] + roll["mod"]
    assert ("acerto" in depois["linhas"][1] or "crítico" in depois["linhas"][1]) == (roll["resultado"] == "sucesso")
    assert depois["mundo"]["inimigos"][0]["vida"] == vida_antes - roll["dano"]
    assert not pode_rerrolar(depois["sheet"], depois["mundo"])


def test_bug5_oferta_acaba_quando_a_vez_passa():
    assert pode_rerrolar({"inspiracao": True}, {"ultimaRolagem": FALHA_TESTE})
    assert not pode_rerrolar({"inspiracao": True}, {"ultimaRolagem": {**FALHA_TESTE, "inspiracaoEncerrada": True}})
    res = _agir(_kong_insp(), "Uso minha inspiração", _mundo_insp(ultimaRolagem={**FALHA_TESTE, "inspiracaoEncerrada": True}))
    assert res["sheet"]["inspiracao"] is True and res["rolagem"] is None


@pytest.mark.asyncio
async def test_bug5_duelo_oferece_a_inspiracao_antes_de_passar_a_vez(tmp_path, monkeypatch):
    from app import pvp
    from app.pvp import TURN_SECONDS

    t = {"agora": 1_800_000_000}
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=lambda: t["agora"])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ids = {}
        for nome in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            ids[nome] = (h, ficha["id"])
        duel_id = (await client.post("/api/duelos", headers=ids["rizzo"][0],
                                     json={"adversario": "sasa", "personagemId": ids["rizzo"][1]})).json()["id"]
        await client.post(f"/api/duelos/{duel_id}/aceitar", headers=ids["sasa"][0], json={"personagemId": ids["sasa"][1]})
        views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=ids[n][0])).json() for n in ids}
        first = next(n for n, v in views.items() if v["suaVez"])
        h = ids[first][0]
        # O motor decide se há o que rerrolar; aqui a falha com Inspiração é forçada para testar o fluxo da vez.
        monkeypatch.setattr(pvp, "pode_rerrolar", lambda sheet, world: not (world.get("ultimaRolagem") or {}).get("inspiracaoEncerrada"))
        jogou = (await client.post(f"/api/duelos/{duel_id}/turno", headers=h, json={"texto": "Tento me esconder"})).json()
        eu = next(f for f in jogou["lutadores"] if f["voce"])
        assert jogou["suaVez"] is True and eu["aguardaInspiracao"] is True
        assert "rerrole o d20 agora ou siga sem usar" in jogou["mensagens"][-1]["texto"] or any(
            "rerrole o d20 agora" in m["texto"] for m in jogou["mensagens"])
        # Outra ação agora seria um turno a mais: a tela pede a escolha.
        outra = await client.post(f"/api/duelos/{duel_id}/turno", headers=h, json={"texto": "Ataco de novo"})
        assert outra.status_code == 409 and "Inspiração Heroica" in outra.text
        seguiu = (await client.post(f"/api/duelos/{duel_id}/turno", headers=h, json={"texto": "Sigo sem usar a Inspiração."})).json()
        assert seguiu["suaVez"] is False
        assert any("segue sem usar a Inspiração Heroica" in m["texto"] for m in seguiu["mensagens"])
        assert not next(f for f in seguiu["lutadores"] if f["voce"])["aguardaInspiracao"]
        # O oponente joga; a falha dele fica à espera da escolha e o prazo passa: segue sem rerrolar, sem W.O.
        outro = "sasa" if first == "rizzo" else "rizzo"
        await client.post(f"/api/duelos/{duel_id}/turno", headers=ids[outro][0], json={"texto": "Tento me esconder"})
        # Rerrolar responde a oferta: a vez passa logo depois.
        rerrolou = (await client.post(f"/api/duelos/{duel_id}/turno", headers=ids[outro][0],
                                      json={"texto": "Uso minha inspiração."})).json()
        if rerrolou["estado"] == "encerrado":
            return
        assert rerrolou["suaVez"] is False
        await client.post(f"/api/duelos/{duel_id}/turno", headers=h, json={"texto": "Tento me esconder"})
        t["agora"] += TURN_SECONDS + 1
        depois = (await client.get(f"/api/duelos/{duel_id}", headers=ids[first][0])).json()
        assert depois["estado"] == "ativo" and depois["suaVez"] is False
        assert any("segue sem usar" in m["texto"] for m in depois["mensagens"])
    app.state.store.close()


# ---------------------------------------------------------------- bug 7
from app.engine.acao_fontes import _maybe_crime  # noqa: E402
from app.engine.math import modifier  # noqa: E402
from app.engine.sheet import apply_sheet_traits, blank_sheet, proficiency_bonus  # noqa: E402


def _sombra_ficha(especializacao=True):
    attrs = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 10}
    sheet = apply_sheet_traits({**blank_sheet("sombra", attrs), "classeId": "sombra"}, attrs)
    if not especializacao:
        sheet["especializacao"] = []
    return Character("c", "u", "Kong", "Porto", "Sombra", "", attrs, sheet)


def test_bug7_pericia_citada_pelo_arbitro_soma_a_proficiencia():
    kong = _sombra_ficha(especializacao=False)
    res = _agir(kong, "Me escondo nas sombras", _mundo_insp(),
                intent={"tipo": "atributo", "atributo": "agilidade", "pericia": "furtividade", "intencao": "explorar", "cd": 12})
    roll = res["rolagem"]
    assert roll["prof"] == proficiency_bonus(kong.sheet) and roll["rotulo"] == "Furtividade"
    assert roll["mod"] == modifier(14) + proficiency_bonus(kong.sheet)
    partes = {m["rotulo"]: m["valor"] for m in res["mesa"]["resumo"]["modificadores"]}
    assert partes["Proficiência"] == proficiency_bonus(kong.sheet) and partes["Furtividade (Agilidade)"] == modifier(14)
    assert f"+ {roll['mod']} =" in res["linhas"][0]


def test_bug7_pericia_da_raca_conta_como_treinada():
    kong = _sombra_ficha(especializacao=False)
    kong.sheet["periciasRaca"] = ["intuicao"]
    res = _agir(kong, "Leio a intenção dele", _mundo_insp(),
                intent={"tipo": "pericia", "pericia": "intuicao", "intencao": "explorar", "cd": 12})
    assert res["rolagem"]["prof"] == proficiency_bonus(kong.sheet)


def test_bug7_furtividade_no_crime_usa_a_especializacao():
    kong = _sombra_ficha(especializacao=True)
    mundo = _mundo_insp(testemunhas=[30])
    _maybe_crime(kong, kong.sheet, mundo, "Faço o furto da bolsa", "s")
    usado = mundo["ultimoCrime"]["furtividade"]
    from app.engine.rng import roll_d20, roller
    _d, d20, _m = roll_d20(roller("s|furtividade"), False, False)
    assert usado - d20 == modifier(14) + 2 * proficiency_bonus(kong.sheet)


@pytest.mark.asyncio
async def test_bug7_humano_escolhe_a_pericia_da_raca_na_criacao(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "ana", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = (await client.post("/api/personagens", headers=h,
                                   json={**SHEET, "nome": "Ana", "raca": "humano", "periciaRaca": "intuicao"})).json()
        assert "intuicao" in ficha["ficha"]["pericias"] and ficha["ficha"]["periciasRaca"] == ["intuicao"]
        detalhe = next(p for p in ficha["detalhamento"]["pericias"] if p["id"] == "intuicao")
        assert "Humano" in detalhe["fontes"]
    app.state.store.close()


# ---------------------------------------------------------------- bug 8
FORTE = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}


def _furioso():
    return Character("c", "u", "Kong", "Porto", "Guerreiro", "", dict(FORTE), {"classeId": "furioso", "nivel": 2})


def _ogro(**extra):
    return {"id": "ogro", "nome": "Ogro", "vida": 80, "vidaMax": 80, "ca": 5, "zona": "corpo", "ativo": True, "ataque": 30,
            "dado": 12, "danoMod": 6, "tipoDano": "contundente", **extra}


def _golpe_em_furia(seed, furia=True, **ogro):
    mundo = _mundo_insp(vida=60, vidaMax=60, inimigos=[_ogro(**ogro)], furiaAtiva=furia,
                        iniciativa={"ativa": True, "vez": "heroi", "rodada": 1, "ordem": [
                            {"chave": "heroi", "nome": "Você", "heroi": True, "d20": 20, "mod": 0, "valor": 99},
                            {"chave": "ogro", "nome": "Ogro", "heroi": False, "d20": 1, "mod": 0, "valor": 1}]})
    return _agir(_furioso(), "Ataco o ogro", mundo, seed=seed, intent={"tipo": "ataque", "intencao": "atacar", "alvo": "Ogro"})


def test_bug8_linha_da_furia_diz_o_que_o_motor_faz():
    from app.engine.acao_fontes import _activate_rage

    linha = _activate_rage({}, {"classeId": "furioso", "nivel": 2})[0]
    assert "resistência a dano contundente, perfurante e cortante" in linha and "CA −3" in linha
    assert "bônus no corpo a corpo" not in linha
    com, sem = _golpe_em_furia("f1"), _golpe_em_furia("f1", furia=False)
    assert com["rolagem"]["dano"] == sem["rolagem"]["dano"]  # a Fúria não soma dano (decisão de balanceamento)


def test_bug8_resistencia_da_furia_antes_dos_pv_com_a_conta():
    res = _golpe_em_furia("f2")
    linha = next(linha for linha in res["linhas"] if linha.startswith("🛡️ Ogro ataca") and "acerto" in linha)
    import re as _re
    achado = _re.search(r"· (\d+) → (\d+) contundente \(resistência\)\. Vida (\d+)/60", linha)
    assert achado, linha
    bruto, final, vida = map(int, achado.groups())
    assert final == bruto // 2 and vida == 60 - final


def test_bug8_mesa_mostra_o_dano_antes_e_depois_da_resistencia_do_alvo():
    res = _golpe_em_furia("f3", resistencias=["cortante"])
    dano = next(g for g in res["mesa"]["grupos"] if g.get("danoConta"))["danoConta"]
    assert dano["final"] == dano["bruto"] // 2 and dano["bruto"] > dano["final"]
    assert f"{dano['bruto']} → {dano['final']} cortante (resistência)" in res["linhas"][0]


def test_bug8_furia_e_de_cada_heroi_no_grupo():
    from app.grupo_comum import _devolver, _visao

    mundo = {"grupo": {"herois": {"a": {"vida": 10}, "b": {"vida": 10}}}, "inimigos": []}
    visao = _visao(mundo, mundo["grupo"]["herois"]["a"])
    visao["furiaAtiva"] = True
    _devolver(mundo, "a", visao, "")
    assert _visao(mundo, mundo["grupo"]["herois"]["a"]).get("furiaAtiva")
    assert not _visao(mundo, mundo["grupo"]["herois"]["b"]).get("furiaAtiva")
    visao = _visao(mundo, mundo["grupo"]["herois"]["a"])
    visao.pop("furiaAtiva")
    _devolver(mundo, "a", visao, "")
    assert not _visao(mundo, mundo["grupo"]["herois"]["a"]).get("furiaAtiva")


def test_bug8_simulador_mostra_a_resistencia_da_furia_na_conta():
    furioso = duel.make_profile("furioso", dict(FORTE), 2, nome="Kong")
    rival = duel.make_profile("espadachim", dict(FORTE), 2, nome="Rin")
    log = "\n".join(fight(rival, furioso, seed="r8")["linhas"])
    import re as _re
    contas = _re.findall(r"= (\d+) → (\d+) \(resistência da Fúria\)", log)
    assert contas and all(int(final) == max(1, int(bruto) // 2) for bruto, final in contas)


# ---------------------------------------------------------------- bug 9
from tests.test_bug05_tecnicas import _kong as _kong_deck  # noqa: E402
from tests.test_bug05_tecnicas import _mundo as _mundo_cena  # noqa: E402


def _conjura(texto, intent):
    return resolve_action(character=_kong_deck(), world=_mundo_cena(), action=texto, intent=intent, seed="s",
                          mode="missao", profile="normal", abertura=False, now=0)


def test_bug9_tecnica_ofensiva_fora_da_luta_sem_alvo_pergunta_em_quem():
    for intent in ({"tipo": "tecnica", "intencao": "tecnica"}, {"tipo": "ataque", "intencao": "atacar"}):
        res = _conjura("Lanço Peso do Poço", intent)
        texto = "\n".join(res["linhas"])
        assert "Em quem você usa Peso do Poço?" in texto and "nenhum PE foi gasto" in texto
        assert res["rolagem"] is None and res["mundo"]["pe"] == 6 and not res["mundo"].get("inimigos")
        assert res.get("semRodada") and not res.get("mesa")


def test_bug9_tecnica_no_npc_da_cena_pergunta_antes_e_no_objeto_vale_sem_luta():
    npc = _conjura("Lanço Peso do Poço na Severina", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Severina"})
    assert npc.get("confirmar") and npc["mundo"]["pe"] == 6 and not npc["mundo"].get("inimigos")
    pedra = _conjura("Lanço Peso do Poço na pedra", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "pedra"})
    assert "em pedra" in pedra["linhas"][0] and "nada foi rolado" in pedra["linhas"][0]
    assert pedra["mundo"]["pe"] == 4 and not pedra["mundo"].get("inimigos") and pedra["rolagem"] is None


def test_bug9_tecnica_com_alvo_declarado_vai_nele():
    res = _conjura("Lanço Peso do Poço no bandido", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "bandido"})
    assert [e["nome"] for e in res["mundo"]["inimigos"]] == ["Bandido"]
    assert "Bandido faz salvaguarda" in "\n".join(res["linhas"])


# ---------------------------------------------------------------- bug 10
def _bebe(texto, item, intent, **extra):
    mundo = _mundo_cena(inventario=[item], vida=10, **extra)
    return resolve_action(character=_kong_deck(), world=mundo, action=texto, intent=intent, seed="s", mode="missao",
                          profile="normal", abertura=False, now=0)


def test_bug10_pocao_aplica_o_efeito_sem_teste_mesmo_com_o_arbitro_pedindo_um():
    casos = [("Bebo a Poção do Sumiço", "Poção do Sumiço", "invisível"),
             ("Tomo um gole do Elixir da Saúde Limpa", "Elixir da Saúde Limpa", "Elixir da Saúde Limpa usado"),
             ("Bebo a Poção da Vitalidade", "Poção da Vitalidade", "Toda a vida volta")]
    for texto, item, espera in casos:
        for extra in ({}, {"heroiChave": "a"}):  # missão e campanha em grupo (visão do herói)
            res = _bebe(texto, item, {"tipo": "pericia", "pericia": "medicina", "intencao": "outro", "cd": 15}, **extra)
            assert res["rolagem"] is None, (texto, res["linhas"])
            assert espera in "\n".join(res["linhas"]) and res["mundo"]["inventario"] == []
            assert not any("CD" in linha for linha in res["linhas"])


# ---------------------------------------------------------------- bug 11
from app.engine.resolve import format_locked  # noqa: E402
from app.story import atores_trocados, parse_narration  # noqa: E402


def test_bug11_numero_em_branco_e_falha_de_geracao():
    assert parse_narration("<narrativa>O golpe entra. O dano é de d +  = . Kong cambaleia.</narrativa>").lacunas
    assert not parse_narration("<narrativa>O golpe entra. Kong cambaleia.</narrativa>").lacunas


def test_bug11_missao_troca_a_cena_com_lacuna_pela_reserva_do_motor():
    from app.turno_etapas import ConferenciaCena

    resolved = {"rolagem": {"tipo": "ataque", "resultado": "sucesso", "dano": 7},
                "mundo": {"vida": 10, "inimigos": [{"nome": "Lobo", "vida": 5, "vidaMax": 12}]}}
    antes = {"vida": 10, "inimigos": [{"nome": "Lobo", "vida": 12, "vidaMax": 12}]}
    conf = ConferenciaCena(resolved=resolved, world=antes, abertura=False, texto_jogador="Ataco o lobo", progresso={},
                           conhecimento=None, certezas=None, abertura_gravada="", vida_antes=10)
    parsed = parse_narration("<narrativa>Você avança. O dano é de d +  = . O lobo uiva.</narrativa>")
    cena, _valida = conf.corrigir(parsed, {"lacuna": True}, False)
    assert "Lobo sofre 7 de dano" in cena.narrative


def test_bug11_pv_do_alvo_vao_travados():
    texto = format_locked({"linhas": [], "rolagem": None, "mundo": {"vida": 9, "vidaMax": 20,
                                                                     "inimigos": [{"nome": "Rizzo", "vida": 4, "vidaMax": 18, "ativo": True}]}})
    assert '"alvos": [{"nome": "Rizzo", "vida": 4, "vidaMax": 18}]' in texto


def test_bug11_atores_trocados():
    assert atores_trocados("Rizzo avança e golpeia Kong no ombro.", "Kong", "Rizzo", ator_ferido=False, outro_agiu=False)
    assert atores_trocados("Kong sofre o corte e recua.", "Kong", "Rizzo", ator_ferido=False, outro_agiu=False)
    assert not atores_trocados("Kong golpeia Rizzo, que recua.", "Kong", "Rizzo", ator_ferido=False, outro_agiu=False)
    assert not atores_trocados("Rizzo revida e acerta Kong.", "Kong", "Rizzo", ator_ferido=True, outro_agiu=True)


@pytest.mark.asyncio
async def test_bug11_duelo_recusa_a_cena_com_numero_em_branco(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ids = {}
        for nome in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            ids[nome] = (h, ficha["id"])
        duel_id = (await client.post("/api/duelos", headers=ids["rizzo"][0],
                                     json={"adversario": "sasa", "personagemId": ids["rizzo"][1]})).json()["id"]
        await client.post(f"/api/duelos/{duel_id}/aceitar", headers=ids["sasa"][0], json={"personagemId": ids["sasa"][1]})
        views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=ids[n][0])).json() for n in ids}
        first = next(n for n, v in views.items() if v["suaVez"])
        narrador = app.state.duels.narrator
        original = narrador._gather

        async def gather(route, mensagens, expect="prose", **kw):
            if expect == "prose":
                return "<narrativa>A rolagem é um total de , e o golpe entra. O dano é de d +  = .</narrativa>", "m", 1, 1
            return await original(route, mensagens, expect=expect, **kw)

        narrador._gather = gather
        jogou = (await client.post(f"/api/duelos/{duel_id}/turno", headers=ids[first][0], json={"texto": "Ataco com a espada"})).json()
        cena = next(m["texto"] for m in reversed(jogou["mensagens"]) if m["papel"] == "narrador")
        assert "total de ," not in cena and "d +" not in cena
        assert any(frase in cena for frase in ("de dano.", "escapa do golpe", "sem tirar vida"))
        # Os números da reserva são os do motor: o dano dito é o que saiu da vida do alvo no placar.
        alvo = next(n for n in ids if n != first)
        antes = next(p for p in views[first]["lutadores"] if p["usuario"] == alvo)
        depois = next(p for p in jogou["lutadores"] if p["usuario"] == alvo)
        m = re.search(r": (\d+) de dano\.", cena)
        assert (int(m.group(1)) if m else 0) == int(antes["vida"]) - int(depois["vida"]), cena
        assert f"fica com {depois['vida']} de {depois['vidaMax']} PV" in cena or "cai." in cena, cena
    app.state.store.close()


def test_bug11_lacunas_do_playtest():
    from app.story import sem_lacunas

    assert sem_lacunas("Rizzo acerta. O dano causado é de perfurantes. Kong recua.") == "Rizzo acerta. Kong recua."
    assert sem_lacunas("Rizzo acerta. A vida de kong cai para /. Kong recua.") == "Rizzo acerta. Kong recua."
    for normal in ("A vida de Kong cai para 12/30.", "O dano é de 7 perfurantes.", "Kong sofre dano perfurante e recua.",
                   "Ele e/ou ela segue."):
        assert sem_lacunas(normal) == normal


def test_bug11_reserva_do_duelo_usa_os_numeros_do_motor():
    from app.pvp import narracao_de_reserva_do_duelo

    resolved = {"rolagem": {"tipo": "ataque", "resultado": "sucesso", "dano": 6}}
    texto = narracao_de_reserva_do_duelo(resolved, "Rizzo", "Kong", 20, {"vida": 14, "vidaMax": 30})
    assert texto == "O golpe de Rizzo acerta Kong: 6 de dano. Kong fica com 14 de 30 PV."
    texto = narracao_de_reserva_do_duelo({"rolagem": {"tipo": "ataque", "resultado": "falha"}}, "Rizzo", "Kong", 20,
                                         {"vida": 20, "vidaMax": 30})
    assert texto.startswith("Rizzo ataca, mas Kong escapa") and "20 de 30 PV" in texto
    assert narracao_de_reserva_do_duelo(resolved, "Rizzo", "Kong", 4, {"vida": 0, "vidaMax": 30}).endswith("Kong cai.")


@pytest.mark.asyncio
async def test_bug11_duelo_recusa_a_cena_com_atores_trocados(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        ids = {}
        for nome in ("rizzo", "kong"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            ids[nome] = (h, ficha["id"])
        duel_id = (await client.post("/api/duelos", headers=ids["rizzo"][0],
                                     json={"adversario": "kong", "personagemId": ids["rizzo"][1]})).json()["id"]
        await client.post(f"/api/duelos/{duel_id}/aceitar", headers=ids["kong"][0], json={"personagemId": ids["kong"][1]})
        views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=ids[n][0])).json() for n in ids}
        first = next(n for n, v in views.items() if v["suaVez"])
        outro = next(n for n in ids if n != first).title()
        narrador = app.state.duels.narrator
        original = narrador._gather

        async def gather(route, mensagens, expect="prose", **kw):
            if expect == "prose":
                return f"<narrativa>{outro} avança e golpeia {first.title()} no ombro.</narrativa>", "m", 1, 1
            return await original(route, mensagens, expect=expect, **kw)

        narrador._gather = gather
        jogou = (await client.post(f"/api/duelos/{duel_id}/turno", headers=ids[first][0],
                                   json={"texto": "Observo o adversário com calma"})).json()
        cena = next(m["texto"] for m in reversed(jogou["mensagens"]) if m["papel"] == "narrador")
        assert f"golpeia {first.title()}" not in cena
    app.state.store.close()


# ---------------------------------------------------------------- bug 12
def _curandeiro():
    from app.story import Character as Ch

    deck = ["magia_cura_basica"]
    sheet = {"classeId": "clerigo", "nivel": 2, "reserva": "plena", "viaId": "fe", "peMax": 6,
             "tecnicasConcedidas": list(deck), "deck": list(deck)}
    attrs = {"forca": 10, "agilidade": 10, "vigor": 12, "percepcao": 12, "intelecto": 10, "essencia": 16}
    return Ch("c", "u", "Lume", "Porto", "Curandeira", "", attrs, sheet)


def test_bug12_cura_vai_para_a_mesa_com_o_total_do_motor():
    from app.engine.resolve import resolve_action

    mundo = {"vida": 5, "vidaMax": 30, "pe": 6, "peMax": 6, "energia": 6, "zona": "corpo", "condicoes": [],
             "inventario": [], "inimigos": [], "npcs": [], "lugar": "Arquivo"}
    res = resolve_action(character=_curandeiro(), world=mundo, action="Uso Ponto Firme em mim",
                         intent={"tipo": "tecnica", "intencao": "tecnica", "cura": True}, seed="cura", mode="missao",
                         profile="normal", abertura=False, now=0)
    linha = next(linha for linha in res["linhas"] if " cura " in linha)
    curado = int(re.search(r"cura (\d+) PV", linha).group(1))
    grupo = next(g for g in res["mesa"]["grupos"] if g.get("danoConta"))
    conta = grupo["danoConta"]
    assert conta["efeito"] == "cura" and conta["final"] == curado, (linha, grupo)
    assert conta["mod"] == 3 and sum(d["valor"] for d in grupo["dados"]) + 3 == curado
    assert grupo["rotulo"] == "Sua cura" and grupo["pv"] == {"antes": 5, "depois": res["mundo"]["vida"]}
    assert "de dano" not in grupo["conta"]


def test_bug12_pv_temporarios_sao_rotulados_como_temporarios():
    from tests.test_bug05_tecnicas import _turno

    res = _turno("Uso Pele de Ferro", {"tipo": "tecnica", "intencao": "tecnica"})
    grupo = next(g for g in res["mesa"]["grupos"] if g.get("danoConta"))
    assert grupo["danoConta"]["efeito"] == "temporario" and grupo["rotulo"] == "Seus PV temporários"


def test_bug12_golpe_continua_rotulado_como_dano():
    from tests.test_bug05_tecnicas import _mundo, _turno

    rato = {"nome": "Rato", "vida": 60, "vidaMax": 60, "ca": 1, "zona": "corpo", "ativo": True}
    res = _turno("Ataco o Rato com os punhos", {"tipo": "ataque", "intencao": "atacar", "alvo": "Rato"},
                 _mundo(inimigos=[rato], emCombate=True))
    contas = [g["danoConta"] for g in res["mesa"]["grupos"] if g.get("danoConta") and g["quem"] == "jogador"]
    assert contas and all(c["efeito"] == "dano" for c in contas)


# ---------------------------------------------------------------- bug 13
def test_bug13_rotulo_da_pericia_rolada_e_nao_so_do_atributo():
    from app.engine.dados import resumo_mecanico
    from tests.test_bug05_tecnicas import _turno

    res = _turno("Tento perceber se a Severina mente", {"tipo": "pericia", "pericia": "intuicao", "atributo": "percepcao",
                                                         "dificuldade": "medio", "intencao": "investigar"})
    resumo = resumo_mecanico(res["rolagem"])
    rotulos = [m["rotulo"] for m in resumo["modificadores"]]
    assert rotulos[0] == "Intuição (Percepção)" and resumo["modificadores"][0]["valor"] == 1, resumo
    # Perícia com o mesmo nome do atributo não repete a palavra.
    res = _turno("Olho em volta", {"tipo": "pericia", "pericia": "percepcao", "dificuldade": "medio"})
    assert resumo_mecanico(res["rolagem"])["modificadores"][0]["rotulo"] == "Percepção"


def test_bug13_desvantagem_mostra_a_fonte_na_linha_e_na_mesa():
    from app.engine.dados import resumo_mecanico
    from tests.test_bug05_tecnicas import _mundo, _turno

    # Condição do herói.
    res = _turno("Tento perceber se a Severina mente", {"tipo": "pericia", "pericia": "intuicao", "dificuldade": "medio"},
                 _mundo(condicoes=["envenenado"]))
    roll = res["rolagem"]
    assert roll["modo"] == "desvantagem"
    assert {"lado": "desvantagem", "fonte": "envenenado"} in resumo_mecanico(roll)["lados"]
    # Desvantagem dada pelo árbitro: a fonte é o motivo dele, ou a situação da cena.
    res = _turno("Tento perceber se a Severina mente", {"tipo": "pericia", "pericia": "intuicao", "dificuldade": "medio",
                                                         "vantagem": "desvantagem", "motivoVantagem": "a sala está escura"})
    linha = next(linha for linha in res["linhas"] if linha.startswith("🎲"))
    assert "desvantagem: a sala está escura" in linha, linha
    assert resumo_mecanico(res["rolagem"])["lados"] == [{"lado": "desvantagem", "fonte": "a sala está escura"}]
    res = _turno("Tento perceber se a Severina mente", {"tipo": "pericia", "pericia": "intuicao", "dificuldade": "medio",
                                                         "vantagem": "desvantagem"})
    assert resumo_mecanico(res["rolagem"])["lados"] == [{"lado": "desvantagem", "fonte": "a situação da cena"}]


def test_bug13_toda_vantagem_e_desvantagem_tem_fonte():
    """Qualquer teste com vantagem ou desvantagem tem pelo menos uma fonte do mesmo lado."""
    from tests.test_bug05_tecnicas import _mundo, _turno

    casos = [
        ({"tipo": "pericia", "pericia": "intuicao", "dificuldade": "medio"}, _mundo(condicoes=["amedrontado"])),
        ({"tipo": "pericia", "pericia": "persuasao", "dificuldade": "medio", "intencao": "influenciar", "alvo": "Severina"},
         _mundo(atitudeAlvo="hostil")),
        ({"tipo": "pericia", "pericia": "persuasao", "dificuldade": "medio", "intencao": "influenciar", "alvo": "Severina"},
         _mundo(atitudeAlvo="amigavel")),
        ({"tipo": "pericia", "pericia": "atletismo", "dificuldade": "medio", "vantagem": "vantagem"}, _mundo()),
    ]
    for intent, mundo in casos:
        roll = _turno("Tento", intent, mundo)["rolagem"]
        lados = {d["lado"] for d in roll.get("lados") or []}
        if roll["modo"] in {"vantagem", "desvantagem"}:
            assert roll["modo"] in lados, (intent, roll)
        assert lados, (intent, roll)


def test_bug13_motivo_da_vantagem_do_arbitro_entra_no_pedido():
    from app.engine.resolve import parse_intent

    intent = parse_intent('{"teste": {"tipo": "pericia", "pericia": "intuicao", "vantagem": "desvantagem", '
                          '"motivo_vantagem": "barulho da feira"}}')
    assert intent["motivoVantagem"] == "barulho da feira"


def test_bug3_folhear_o_amanha_carta_e_motor_dizem_a_mesma_leitura():
    from app.engine.acao_inimigos import LEITURA_CLARA
    from app.techniques import TECNICAS, regra
    from tests.test_bug05_tecnicas import _turno

    r = regra(TECNICAS["magia_adivinhacao"], {"nivel": 3, "viaId": "aura", "reserva": "plena"}, {})
    assert r["rolagem"] == "leitura" and r["leituraClara"] == LEITURA_CLARA and r["dados"] is None
    res = _turno("Uso Folhear o Amanhã: a Severina vai me trair?", {"tipo": "tecnica", "intencao": "tecnica"})
    leitura = next(linha for linha in res["linhas"] if linha.startswith("Leitura: "))
    valor = int(re.search(r"Leitura: (\d+)", leitura).group(1))
    assert ("clara" in leitura) == (valor >= LEITURA_CLARA)
    assert not any("dano" in linha for linha in res["linhas"]), res["linhas"]
