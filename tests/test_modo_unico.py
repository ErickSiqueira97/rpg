"""Modo único de dificuldade (decisão do Erick, 20/12): sem seletor, o herói caído segue sendo atacado, sem +50% de XP."""

import json
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from test_chefe_cara_a_cara import d20  # noqa: F401 (fixture)
from test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401 (fixture)
from test_guilda_rank import FICHA_API, _conta
from test_vida_presa import _agir, _caido, _hero

RAIZ = Path(__file__).resolve().parent.parent
ANTIGAS = ({}, {"dificuldade": "normal"}, {"dificuldade": "implacavel"})  # mundo novo e os salvos antes
ESTAVEL = {"sucessos": 0, "falhas": 0, "estavel": True}


def _sem_dificuldade(res):
    """O resultado do motor sem o campo aposentado, para comparar mundos novos e antigos."""
    res = json.loads(json.dumps({k: res.get(k) for k in ("linhas", "rolagem", "mundo")}, default=str))
    res["mundo"].pop("dificuldade", None)
    return res


# ------------------------------------------------------------------ o herói caído


@pytest.mark.parametrize("zona, falhas", [("corpo", 2), ("longe", 1)])
def test_inimigo_de_pe_ataca_o_caido_sem_escolha_previa(zona, falhas):
    world = _caido(morte=dict(ESTAVEL))
    world["inimigos"][0]["zona"] = zona
    res = _agir(world)
    assert any("Guardião ataca você caído" in linha for linha in res["linhas"]), res["linhas"]
    assert "Implacável" not in " ".join(res["linhas"])
    assert res["mundo"]["morte"] == {"sucessos": 0, "falhas": falhas, "estavel": False}
    assert "recuou" not in res["mundo"]["inimigos"][0]


def test_golpe_soma_ao_teste_contra_a_morte_e_vira_derrota(d20):  # noqa: F811
    d20(5)  # falha no teste (1) + crítico de perto (2) = 3 falhas
    res = _agir(_caido())
    assert res["mundo"]["derrota"] is True and res["mundo"]["objetivoStatus"] == "falhou"
    assert any(linha.startswith("Derrota: 3 falhas") for linha in res["linhas"])


def test_20_natural_levanta_mesmo_com_inimigo_de_pe(d20):  # noqa: F811
    d20(20)
    mundo = _agir(_caido())["mundo"]
    assert mundo["vida"] == 1 and "caido" not in mundo["condicoes"]


COLEGA_DE_PE = [{"id": "u2", "nome": "Bia", "perto": True, "dePe": True}]  # quem luta pelo caído (cartão 313)


@pytest.mark.parametrize("modo", [{"pvp": True}, {"heroiChave": "u1", "rodadaGrupo": 3, "aliadosDaMesa": COLEGA_DE_PE},
                                  {"rodadaGrupo": 3, "aliadosDaMesa": COLEGA_DE_PE}])
def test_duelo_e_grupo_nao_golpeiam_o_caido(modo):
    from app.engine.resolve import aviso_caido

    res = _agir(_caido(morte=dict(ESTAVEL), **modo))
    assert res["mundo"]["vida"] == 0 and res["mundo"]["morte"] == ESTAVEL
    assert not any("ataca você caído" in linha for linha in res["linhas"])
    assert "recuou" not in res["mundo"]["inimigos"][0]
    assert "no chão" not in aviso_caido(_caido(**modo))


@pytest.mark.parametrize("antiga", ANTIGAS[1:])
@pytest.mark.parametrize("morte", [ESTAVEL, {"sucessos": 1, "falhas": 0, "estavel": False}])
def test_mundo_antigo_joga_igual_ao_novo(antiga, morte):
    for i in range(12):
        novo = _agir(_caido(morte=dict(morte)), seed=f"n{i}")
        velho = _agir(_caido(morte=dict(morte), **antiga), seed=f"n{i}")
        assert _sem_dificuldade(velho) == _sem_dificuldade(novo)


# ------------------------------------------------------------------ o chefe


@pytest.mark.parametrize("antiga", ANTIGAS)
def test_chefe_toma_a_iniciativa_em_qualquer_mundo(d20, antiga):  # noqa: F811
    from app.missions import STARTER
    from app.story import initial_world
    from test_chefe_cara_a_cara import ATTRS
    from test_chefe_cara_a_cara import _agir as _conversar
    from test_chefe_cara_a_cara import _guardiao
    from test_chefe_cara_a_cara import _hero as _heroi_da_conversa

    d20(19)
    # Herói lento (Agilidade 8): o chefe vence a iniciativa e ataca na hora. Empate ou herói na frente, a vez é do
    # herói (reteste do Bambu, 22/12; os dois ramos em test_chefe_cara_a_cara).
    lento = _heroi_da_conversa({**ATTRS, "agilidade": 8})
    res = _conversar({**initial_world(_hero(), STARTER), **antiga}, "Baixo a arma e proponho um acordo ao Guardião.",
                     heroi=lento)
    linhas = " ".join(res["linhas"])
    assert _guardiao(res["mundo"])["ativo"] is True and "parte para o ataque" in linhas
    assert linhas.index("começa: a conversa falhou") < linhas.index("ataca:")
    assert res["mundo"]["iniciativa"]["ativa"]


# ------------------------------------------------------------------ XP


@pytest.mark.parametrize("antiga", ANTIGAS)
@pytest.mark.parametrize("tipo, xp, ganho", [("missao", 180, 180), ("saga", 360, 306)])
def test_conclusao_paga_o_valor_base(antiga, tipo, xp, ganho):
    from app.sagas import SAGAS
    from app.turno_etapas import _xp_da_conclusao

    roteiro = "farol-de-vespera" if tipo == "missao" else next(iter(SAGAS.values())).atos[0].script.id
    heroi, world = _hero(), {"roteiroId": roteiro, **antiga}
    # Herói com uma conclusão anterior (de outro roteiro): fora da regra da 1ª conclusão
    # do #317, mas dentro do teto diário da faixa 1-4 (1 nível/dia, excedente a 10%) —
    # por isso a saga de 360 ganha 300 + 10% de 60 = 306. O que este teste cobra é o
    # prêmio SEM o bônus de dificuldade: 360 no prêmio, não os 540 do Implacável antigo.
    sheet0 = dict(heroi.sheet)
    sheet0["conclusoesXp"] = {"cripta-de-khorval": 1}
    sheet, premio, _ = _xp_da_conclusao(Settings(), heroi, world, {"tipo": tipo}, "s", sheet0, 0, False)
    assert premio["rank"] == "E" and premio["xp"] == xp
    assert world["xpGanho"] == ganho
    assert int(sheet["xp"]) - int(heroi.sheet.get("xp") or 0) == ganho


def test_guardiao_paga_o_valor_base_em_mundo_antigo():
    from app.missions import STARTER
    from app.poderes_mundo import XP_GUARDIAO, recompensa_do_guardiao
    from app.story import initial_world

    world = {**initial_world(_hero(), STARTER), "dificuldade": "implacavel"}
    world["progressoConclusao"]["guardiaoDerrotado"] = True
    premio = recompensa_do_guardiao(world)
    assert premio["xp"] == XP_GUARDIAO and premio["linha"].startswith(f"Você ganhou {XP_GUARDIAO} XP e encontrou")


# ------------------------------------------------------------------ pela API


@pytest.mark.asyncio
async def test_api_ignora_a_dificuldade_em_missao_e_saga(tmp_path):
    from app.sagas import SAGAS

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "modo_unico")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        uid = store.user_by_username("modo_unico").id
        for roteiro in ("farol-de-vespera", next(iter(SAGAS.values())).atos[0].script.id):
            for corpo in ({}, {"dificuldade": "normal"}, {"dificuldade": "implacavel"}, {"dificuldade": ["lixo"]}):
                r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": roteiro, **corpo})
                assert r.status_code == 200, r.text
                assert "dificuldade" not in store.saga_memory(uid, r.json()["id"])["mundo"]
                await client.post(f"/api/sagas/{r.json()['id']}/abandonar", headers=h, json={})
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_missao_antiga_implacavel_conclui_sem_bonus(tmp_path, dados_no_maximo, monkeypatch):  # noqa: F811
    import test_progressao

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    store = app.state.store
    criar = store.create_saga
    # A missão nasce como nasciam as de antes: com a dificuldade gravada no mundo.
    monkeypatch.setattr(store, "create_saga", lambda uid, heroi, world, *a, **k: criar(uid, heroi, {**world, "dificuldade": "implacavel"}, *a, **k))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "antiga")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        sid = await test_progressao._jogar_farol(client, h, pid)
        mundo = store.saga_memory(store.user_by_username("antiga").id, sid)["mundo"]
        assert mundo["dificuldade"] == "implacavel"
        assert mundo["xpGanho"] == 112  # o mesmo de test_progressao: base 180 pelos 5 de 8 turnos jogados
    store.close()


# ------------------------------------------------------------------ a tela


def test_tela_sem_seletor_nem_envio_de_dificuldade():
    html, app_js = ((RAIZ / "static" / nome).read_text(encoding="utf-8") for nome in ("index.html", "app.js"))
    estilos = "".join((RAIZ / "static" / nome).read_text(encoding="utf-8") for nome in ("ux.css", "gravura.css", "aventuras.js"))
    for texto in (html, app_js, estilos):
        assert "prep-dif" not in texto and "implacavel" not in texto and "Implacável" not in texto
    criar = app_js[app_js.index("async function criarMissao("):]
    criar = criar[:criar.index("\n}\n")]
    assert "dificuldade" not in criar and "criarMissao(personagemId, roteiroId)" in criar
    assert "mundoAtual.dificuldade" not in app_js and "mundo.dificuldade" not in app_js
    assert "#prep-queda" in estilos and "border" not in estilos[estilos.index("#prep-queda"):].split("}")[0]  # regra 10


def test_dica_do_caido_explica_a_regra_unica():
    from app.tutorial import DICAS

    dica = next(d for d in DICAS if d["id"] == "morte")
    assert "segue atacando você no chão" in dica["texto"]
