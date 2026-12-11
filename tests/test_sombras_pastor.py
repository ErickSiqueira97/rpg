"""Sombras do Pastor de Sombras (feedback do Gustavo, prompt 04): erguer, guardar, chamar, alvo,
crítico, guarda, limites por nível, ficha antiga e o teste de equilíbrio (esperança analítica)."""

import pytest

from app import techniques
from app.engine import sombras
from app.engine.math import modifier, proficiency
from app.engine.resolve import _allies_act, resolve_action
from app.story import Character, format_world
from conftest import em_combate, no_motor  # noqa: E402

ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 16, "intelecto": 10, "essencia": 12}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def pastor(nivel=3, **extra):
    base = {"classeId": "invocador", "subclasse": "Pastor de Sombras", "nivel": nivel, "reserva": "plena",
            "peMax": 12, "fontes": ["invocacao"], "salvaguardas": ["intelecto", "percepcao"]}
    base.update(extra)
    return base


def lobo(nome="Lobo", vida=30, **extra):
    base = {"id": nome.lower(), "nome": nome, "vida": vida, "vidaMax": max(vida, 30), "ca": 10, "ativo": True,
            "zona": "corpo", "ataque": 4, "dado": 6, "danoMod": 2}
    base.update(extra)
    return base


def mundo(*inimigos, **extra):
    base = {"vida": 30, "vidaMax": 30, "pe": 12, "peMax": 12, "energia": 12, "zona": "corpo",
            "inimigos": list(inimigos) or [lobo()]}
    base.update(extra)
    return base


def turno(acao, sheet, world, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Jin", "Porto", "Invocador", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


# ---------------------------------------------------------------- limites

@pytest.mark.parametrize("nivel,esperado", [
    (1, (1, 0, 0)), (2, (1, 0, 0)), (3, (1, 1, 0)), (6, (1, 1, 0)), (7, (2, 2, 0)), (10, (2, 2, 0)),
    (11, (2, 2, 1)), (13, (2, 2, 1)), (14, (2, 2, 2)), (20, (2, 2, 2)),
])
def test_limites_por_nivel(nivel, esperado):
    lim = sombras.limites(nivel)
    assert (lim["ativas"], lim["guardadas"], lim["menores"]) == esperado


def test_quem_e_pastor():
    assert sombras.e_pastor(pastor())
    assert sombras.e_pastor({"classeId": "invocador", "arquetipoKit": "invocador", "nivel": 1})
    assert not sombras.e_pastor({"classeId": "invocador", "subclasse": "Domador de Feras"})
    assert not sombras.e_pastor({"classeId": "grimorista", "subclasse": "Pastor de Sombras"})


# ---------------------------------------------------------------- erguer

def test_erguer_sombra_de_inimigo_derrotado():
    sheet = pastor(3, sombras=[])
    res = turno("ergo a sombra do lobo", sheet, mundo(lobo(vida=0), lobo("Corvo")))
    assert res["linhas"][0].startswith("🌑 A sombra de Lobo se ergue")
    assert res["mundo"]["pe"] == 12 - sombras.CUSTO_ERGUER
    sombra = res["mundo"]["aliados"][0]
    assert sombra["nome"] == "Sombra de Lobo" and sombra["sombra"]
    assert sombra["ataque"] == proficiency(3) + modifier(16)
    assert res["sheet"]["sombras"] == [{"nome": "Sombra de Lobo", "origem": "Lobo"}]
    assert res["mundo"]["inimigos"][0]["sombraErguida"]
    # a mesma sombra não se ergue duas vezes
    de_novo = turno("ergo a sombra", res["sheet"], res["mundo"], seed="t")
    assert "Não há inimigo derrotado" in de_novo["linhas"][0]


def test_erguer_recusa_sem_derrotado_e_sem_pe():
    assert "Não há inimigo derrotado" in turno("ergo a sombra", pastor(), mundo())["linhas"][0]
    sem_pe = turno("ergo a sombra", pastor(), mundo(lobo(vida=0), lobo("Corvo"), pe=2, energia=2))
    assert "PE insuficiente" in sem_pe["linhas"][0]
    assert not sem_pe["mundo"].get("aliados")


def test_so_o_pastor_ergue():
    domador = pastor(subclasse="Domador de Feras")
    res = turno("ergo a sombra do lobo", domador, mundo(lobo(vida=0), lobo("Corvo")))
    assert not any("se ergue" in l for l in res["linhas"])
    assert not (res["mundo"].get("aliados") or [])


def test_nivel_um_luta_mas_nao_guarda():
    res = turno("ergo a sombra do lobo", pastor(1), mundo(lobo(vida=0), lobo("Corvo")))
    assert res["mundo"]["aliados"][0]["nome"] == "Sombra de Lobo"
    assert res["sheet"].get("sombras", []) == []
    # fora de combate, no nível 1, não dá para erguer
    fora = turno("ergo a sombra do lobo", pastor(1), mundo(lobo(vida=0)))
    assert "só se ergue no meio da luta" in fora["linhas"][0]


def test_erguer_depois_da_luta_guarda_sem_lutar():
    res = turno("ergo a sombra do lobo", pastor(3, sombras=[]), mundo(lobo(vida=0)))
    assert res["sheet"]["sombras"][0]["nome"] == "Sombra de Lobo"
    assert not [a for a in res["mundo"].get("aliados") or [] if a.get("sombra")]


def test_limite_de_guardadas_e_soltar():
    cheia = pastor(3, sombras=[{"nome": "Sombra de Rato", "origem": "Rato"}])
    recusa = turno("ergo a sombra do lobo", cheia, mundo(lobo(vida=0)))
    assert "no limite" in recusa["linhas"][0] and recusa["mundo"]["pe"] == 12
    solta = turno("solto a sombra do rato", cheia, mundo(lobo(vida=0)))
    assert solta["sheet"]["sombras"] == []
    guarda = turno("ergo a sombra do lobo", solta["sheet"], solta["mundo"], seed="t")
    assert guarda["sheet"]["sombras"][0]["origem"] == "Lobo"


# ---------------------------------------------------------------- guardadas entre combates

def test_sombras_guardadas_voltam_no_proximo_combate():
    sheet = pastor(7, sombras=[{"nome": "Sombra de Lobo", "origem": "Lobo"}, {"nome": "Sombra de Urso", "origem": "Urso"}])
    res = turno("chamo minhas sombras", sheet, mundo(lobo("Bandido", vida=60)))
    assert res["linhas"][0].startswith("🌑 Do chão sobem Sombra de Lobo, Sombra de Urso")
    assert res["mundo"]["pe"] == 12 - sombras.CUSTO_CHAMAR
    assert [a["nome"] for a in res["mundo"]["aliados"]] == ["Sombra de Lobo", "Sombra de Urso"]
    # as sombras agem na mesma rodada (chamar gasta a ação)
    assert any(l.startswith("🌑 Sombra de Lobo ataca") for l in res["linhas"])
    de_novo = turno("chamo as sombras", res["sheet"], res["mundo"], seed="t")
    assert "já foram chamadas" in de_novo["linhas"][0]


def test_chamar_traz_sombras_menores_no_11():
    sheet = pastor(14, sombras=[{"nome": "Sombra de Lobo", "origem": "Lobo"}])
    res = turno("chamo minhas sombras", sheet, mundo(lobo("Bandido", vida=200)))
    nomes = [a["nome"] for a in res["mundo"]["aliados"]]
    assert nomes == ["Sombra de Lobo", "Sombra menor", "Sombra menor"]


def test_chamar_fora_de_combate_e_sem_guardadas():
    assert "no meio de uma luta" in turno("chamo minhas sombras", pastor(3, sombras=[{"nome": "Sombra de Lobo", "origem": "Lobo"}]),
                                          mundo(lobo(vida=0)))["linhas"][0]
    assert "não tem sombras guardadas" in turno("chamo minhas sombras", pastor(3, sombras=[]), mundo())["linhas"][0]


def test_fim_do_combate_desfaz_as_sombras_e_mantem_a_ficha():
    sheet = pastor(3, sombras=[{"nome": "Sombra de Lobo", "origem": "Lobo"}])
    world = mundo(lobo("Bandido", vida=1, ca=1))
    world["aliados"] = [sombras.nova_sombra("Lobo", sheet, ATTRS)]
    world["sombrasChamadas"] = True
    res = turno("ataco o bandido", sheet, world, intent=ATAQUE)
    assert int(res["mundo"]["inimigos"][0]["vida"]) <= 0
    assert not [a for a in res["mundo"].get("aliados") or [] if a.get("sombra")]
    assert not res["mundo"].get("sombrasChamadas")
    assert res["sheet"]["sombras"] == [{"nome": "Sombra de Lobo", "origem": "Lobo"}]


def test_sombra_nao_some_com_as_rodadas():
    sheet = pastor(3)
    world = mundo(lobo("Bandido", vida=500))
    world["aliados"] = [sombras.nova_sombra("Lobo", sheet, ATTRS)]
    for i in range(5):
        world = turno("observo", sheet, world, seed=f"r{i}")["mundo"]
    assert [a["nome"] for a in world["aliados"]] == ["Sombra de Lobo"]


# ---------------------------------------------------------------- alvo, crítico, resistência, guarda

def _mundo_com_sombra(*inimigos, nivel=3):
    sheet = pastor(nivel)
    world = mundo(*inimigos)
    world["aliados"] = [sombras.nova_sombra("Lobo", sheet, ATTRS)]
    return sheet, world


def test_sem_ordem_ataca_o_de_menos_pv():
    _sheet, world = _mundo_com_sombra(lobo("Forte", vida=40), lobo("Fraco", vida=5))
    linhas = _allies_act(world, "x")
    assert "ataca Fraco" in linhas[0]


def test_empate_vai_no_ultimo_que_atacou():
    _sheet, world = _mundo_com_sombra(lobo("Um", vida=20), lobo("Dois", vida=20))
    world["ultimoAtacante"] = "Dois"
    assert "ataca Dois" in _allies_act(world, "x")[0]


def test_ordem_do_jogador_escolhe_o_alvo_e_nao_gasta_a_rodada():
    sheet, world = _mundo_com_sombra(lobo("Forte", vida=40), lobo("Fraco", vida=5))
    res = turno("sombra, ataque o Forte", sheet, world)
    assert res["linhas"][-1] == "🌑 Suas sombras miram Forte."
    assert res.get("semRodada")
    assert "ataca Forte" in _allies_act(res["mundo"], "x")[0]


def test_ordem_junto_de_um_ataque_segue_com_o_ataque():
    sheet, world = _mundo_com_sombra(lobo("Forte", vida=40), lobo("Fraco", vida=5))
    res = turno("sombra, ataque o Forte e eu ataco o Fraco", sheet, world, intent=ATAQUE)
    assert res["mundo"]["alvoSombras"] == "Forte"
    assert res.get("rolagem")


def test_critico_dobra_os_dados(monkeypatch):
    import app.engine.resolve as r

    _sheet, world = _mundo_com_sombra(lobo("Alvo", vida=100))
    no_motor(monkeypatch, "roll_d20", lambda rng, a, d: ([20], 20, "normal"))
    no_motor(monkeypatch, "roll_die", lambda rng, lados: lados)
    linhas = _allies_act(world, "x")
    # 2d6 no máximo (12) + mod de Percepção (+3), por ser a sombra que lidera
    assert "crítico · 15 necrótico" in linhas[0]
    assert world["inimigos"][0]["vida"] == 85


def test_so_a_primeira_sombra_soma_o_mod_e_a_menor_da_1(monkeypatch):
    import app.engine.resolve as r

    sheet = pastor(11)
    world = mundo(lobo("Alvo", vida=100))
    world["aliados"] = [sombras.nova_sombra("Lobo", sheet, ATTRS), sombras.nova_sombra("Urso", sheet, ATTRS),
                        sombras.nova_sombra("", sheet, ATTRS, menor=True)]
    no_motor(monkeypatch, "roll_d20", lambda rng, a, d: ([15], 15, "normal"))
    no_motor(monkeypatch, "roll_die", lambda rng, lados: 4)
    linhas = _allies_act(world, "x")
    assert "acerto · 7 necrótico" in linhas[0]  # 4 + 3
    assert "acerto · 4 necrótico" in linhas[1]
    assert "acerto · 1 necrótico" in linhas[2]


def test_resistencia_a_necrotico_vale(monkeypatch):
    import app.engine.resolve as r

    _sheet, world = _mundo_com_sombra(lobo("Morto-vivo", vida=100, resistencias=["necrotico"]))
    no_motor(monkeypatch, "roll_d20", lambda rng, a, d: ([15], 15, "normal"))
    no_motor(monkeypatch, "roll_die", lambda rng, lados: 5)
    linhas = _allies_act(world, "x")
    assert "acerto · 4 necrótico" in linhas[0]  # (5 + 3) / 2


def test_sombra_de_guarda_absorve_o_primeiro_golpe(monkeypatch):
    import app.engine.resolve as r

    sheet, world = _mundo_com_sombra(lobo("Bandido", vida=100), lobo("Capanga", vida=100))
    res = turno("sombra, me proteja", sheet, world)
    assert res["mundo"]["guardaSombra"] == "Sombra de Lobo"
    no_motor(monkeypatch, "roll_d20", lambda rng, a, d: ([18], 18, "normal"))
    no_motor(monkeypatch, "roll_die", lambda rng, lados: 3)
    depois = turno("observo o salão", res["sheet"], res["mundo"], seed="g")
    absorvidos = [l for l in depois["linhas"] if "absorve o golpe" in l]
    acertos = [l for l in depois["linhas"] if "— acerto" in l and "ataca você" not in l and l.startswith("🛡️")]
    assert len(absorvidos) == 1  # só o primeiro golpe da rodada
    assert not any(l.startswith("🌑 Sombra de Lobo ataca") for l in depois["linhas"])  # de guarda, não ataca
    assert depois["mundo"]["vida"] < 30 and acertos


# ---------------------------------------------------------------- Eco do Pastor e outras invocações

def test_eco_do_pastor_vira_sombra_ate_o_fim_do_combate():
    res = turno("invoco um eco", pastor(1), mundo(lobo("Bandido", vida=200)))
    assert res["mundo"]["pe"] == 12 - 4
    sombra = res["mundo"]["aliados"][0]
    assert sombra["sombra"] and sombra["nome"] == "Sombra"
    # limite de 1 na luta no nível 1: erguer outra só guarda (e no nível 1 não guarda)
    res["mundo"]["inimigos"].append(lobo("Corvo", vida=0))
    cheia = turno("ergo a sombra do corvo", res["sheet"], res["mundo"], seed="t")
    assert "máximo de sombras" in cheia["linhas"][0]


@pytest.mark.parametrize("subclasse", ["Domador de Feras", "Círculo da Terra", ""])
def test_outras_invocacoes_seguem_com_o_eco_de_sempre(subclasse):
    sheet = pastor(3, subclasse=subclasse, classeId="invocador")
    res = turno("invoco um eco", sheet, mundo(lobo("Bandido", vida=200)))
    eco = res["mundo"]["aliados"][0]
    assert eco == {"nome": "Eco", "rodadas": 3, "ataque": 4, "dado": 8, "danoMod": 2}
    ataque = turno("ataco o bandido", res["sheet"], res["mundo"], intent=ATAQUE, seed="e")
    assert any(l.startswith("👻 Eco ataca") for l in ataque["linhas"])
    assert ataque["mundo"]["aliados"][0]["rodadas"] == 2


# ---------------------------------------------------------------- tela, narrador, ficha antiga

def test_painel_e_narrador():
    sheet = pastor(7, sombras=[{"nome": "Sombra de Urso", "origem": "Urso"}])
    world = mundo(lobo("Bandido", vida=100), lobo("Corvo", vida=0))
    world["aliados"] = [sombras.nova_sombra("Lobo", sheet, ATTRS)]
    world["guardaSombra"] = "Sombra de Lobo"
    painel = sombras.painel(world, sheet, True)
    assert painel["naLuta"] == [{"nome": "Sombra de Lobo", "guarda": True, "menor": False}]
    assert painel["guardadas"] == ["Sombra de Urso"] and painel["limite"]["guardadas"] == 2
    assert painel["podeErguer"] and painel["podeChamar"]
    assert sombras.painel(world, pastor(subclasse="Domador de Feras"), True) is None
    texto = format_world(world)
    assert "SOMBRAS ATIVAS (aliadas do herói, cite-as na cena): Sombra de Lobo (Sombra de Lobo de guarda)." in texto
    assert "SOMBRAS" not in format_world(mundo())


def test_turno_preenche_o_painel_publico():
    res = turno("ergo a sombra do lobo", pastor(3, sombras=[]), mundo(lobo(vida=0), lobo("Corvo")))
    assert res["mundo"]["sombras"]["naLuta"][0]["nome"] == "Sombra de Lobo"
    from app.engine.npcs import mundo_publico

    assert mundo_publico(res["mundo"])["sombras"]["guardadas"] == ["Sombra de Lobo"]


def test_ficha_antiga_ganha_lista_vazia(tmp_path):
    from app.db import Store

    store = Store(str(tmp_path / "rpg.sqlite"))
    user, _token = store.create_user("gustavo", "segredo-123", 0, 30)
    antiga = pastor(5)
    antiga["escala"] = "5e"
    antiga.pop("sombras", None)
    usos = {"missao": {"fonte:invocacao": {"periodo": "missao", "usados": 1}}}
    antiga["usos"] = usos
    char = store.create_character(user.id, "Jin", "Porto", "Invocador", "", dict(ATTRS), 0, sheet=antiga)
    lido = store.get_character(user.id, char.id)
    assert lido.sheet["sombras"] == []
    assert lido.sheet["usos"] == usos
    assert sombras.garantir_ficha(lido.sheet) is False  # já tem: não muda de novo


# ---------------------------------------------------------------- equilíbrio (item 8)

def _mod_do_nivel(nivel):
    """Percepção do Ascendente Solitário: +3 no começo, +4 a partir do 4 e +5 a partir do 8 (aumentos de atributo)."""
    return 3 if nivel < 4 else (4 if nivel < 8 else 5)


def _ca_do_nivel(nivel):
    return 12 + (nivel + 1) // 3


def _tecnica_esperada(nivel):
    """Uma técnica de ataque do maior círculo do Invocador (reserva plena): (círculo + 2)d6 + mod, crítico dobra os dados."""
    circulo = techniques.circulo_maximo({"reserva": "plena", "nivel": nivel, "classeId": "invocador"})
    mod = _mod_do_nivel(nivel)
    ataque = proficiency(nivel) + mod
    acerto = sombras.chance_de_acerto_normal(ataque, _ca_do_nivel(nivel))
    media = (circulo + 2) * 3.5
    return acerto * (media + mod) + 0.05 * (2 * media + mod)


TABELA = []


@pytest.mark.parametrize("nivel", [1, 3, 5, 7, 9, 11, 13, 14, 17, 20])
def test_equilibrio_sombras_por_combate(nivel):
    por_combate = sombras.RODADAS_DE_COMBATE * sombras.dano_esperado_por_rodada(nivel, _mod_do_nivel(nivel), _ca_do_nivel(nivel))
    tecnica = _tecnica_esperada(nivel)
    razao = por_combate / tecnica
    TABELA.append((nivel, round(por_combate, 1), round(tecnica, 1), round(razao, 2)))
    assert 0.8 <= razao <= 1.5, (nivel, por_combate, tecnica, razao)


def test_equilibrio_os_numeros_do_plano():
    esperado = {1: 1.42, 3: 1.12, 5: 1.02, 7: 1.30, 9: 1.20, 11: 1.30, 13: 1.30}
    for nivel, razao in esperado.items():
        por_combate = 3 * sombras.dano_esperado_por_rodada(nivel, _mod_do_nivel(nivel), _ca_do_nivel(nivel))
        assert round(por_combate / _tecnica_esperada(nivel), 2) == razao


# ---------------------------------------------------------------- API: aba Técnicas e turno de verdade

import httpx  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402


@pytest.mark.asyncio
async def test_api_aba_tecnicas_e_sombra_guardada_na_ficha(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "gustavo", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Jin", "origem": "Porto", "arquetipo": "Invocador", "classe": "invocador", "raca": "humano",
                "subclasse": "Pastor de Sombras",
                "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 15, "intelecto": 10, "essencia": 12}}
        cid = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
        user = store.user_by_token(token)
        heroi = store.get_character(user.id, cid)
        heroi.sheet = {**heroi.sheet, "nivel": 3, "fontes": [*(heroi.sheet.get("fontes") or []), "invocacao"]}
        store.update_character(heroi)
        aba = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=headers)).json()
        fonte = next(f for f in aba["fontes"] if f["id"] == "invocacao")
        assert fonte["nome"] == "Sombras do Pastor" and fonte["sombras"] == {"guardadas": [], "limite": 1}

        saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": cid})).json()
        await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"abertura": True})
        mundo = store.saga_memory(user.id, saga["id"])["mundo"]
        mundo["inimigos"] = [*(mundo.get("inimigos") or []), lobo(vida=0, ativo=True)]
        mundo["pe"] = mundo["energia"] = 10
        mundo["peMax"] = mundo["energiaMax"] = 10
        store.save_world(user.id, saga["id"], mundo)
        resposta = await client.post(f"/api/sagas/{saga['id']}/turnos", headers={**headers, "Accept": "application/json"},
                                     json={"texto": "Ergo a sombra do lobo."})
        assert resposta.status_code == 200, resposta.text
        publico = resposta.json()["mundo"]
        assert publico["sombras"]["guardadas"] == ["Sombra de Lobo"]
        assert store.get_character(user.id, cid).sheet["sombras"] == [{"nome": "Sombra de Lobo", "origem": "Lobo"}]
        aba = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=headers)).json()
        assert next(f for f in aba["fontes"] if f["id"] == "invocacao")["sombras"]["guardadas"] == ["Sombra de Lobo"]
    store.close()
