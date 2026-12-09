"""Fase C6 (Referências, Fase 2): 3 missões solo e 2 campanhas em grupo, distintas das Fases C2, C4 e C5.

As missões são jogadas de ponta a ponta pela API com o narrador roteirizado (o mesmo ensaio das sagas). As
campanhas passam pelas mesmas conferências das da Fase C5: mesa com 2 e com 6 heróis, chefe que cresce com o grupo,
reforço do chefe invocador e o item do fim."""

import httpx
import pytest

from app import guilda, mapas
from app.banners import _PREVISTAS
from app.bestiario import CRIATURAS
from app.config import Settings
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.missoes_c6 import MISSOES_C6
from app.validar_historias import validar_roteiro
from tests import test_grupo_c5 as c5
from tests.test_fase1_sagas_api import NarradorRoteirizado, _passo, _roteiro_do_ato, dados_no_maximo  # noqa: F401
from tests.test_grupo_c5 import mesa6  # noqa: F401

GRUPO_C6 = {
    "grupo-resgate-da-re": ("D", 4, 2, "martelo_absolvido", "Carcereiro de Ferro", 24),
    "grupo-escadaria-doze-horas": ("S", 17, 2, "ponteiro_da_meia_noite", "Guardião da Sexta Hora", 120),
}
# missão -> (rank, nível, decisão final do jogador, mundo no bestiário)
SOLO_C6 = {
    "missao-urna-da-companhia": ("D", 4, "Decido levar as cinzas de Celeste para o vale de Lúcia.", "Véspera"),
    "missao-familia-de-rufino": ("C", 7, "Decido ajudar a família de Rufino a fugir: Odete e Clara vão para longe.", "Véspera"),
    "missao-hora-que-se-repete": ("B", 10, "Decido acordar o relógio e deixar o bairro voltar ao tempo.", "Metrônomo"),
}
# Títulos e lugares já usados nas fases anteriores: nada de C6 repete.
JA_USADOS = ("caderno", "cartas ao ontem", "estalagem", "cacada", "leilao", "cerco", "eras", "areia", "urdume", "ferrugem")


def test_missoes_solo_registradas_no_rank_certo_com_mapa_e_pintura():
    assert {m.id for m in MISSOES_C6} == set(SOLO_C6)
    for m in MISSOES_C6:
        rank, nivel, _decisao, mundo = SOLO_C6[m.id]
        assert CATALOG[m.id] is m and not m.contrato
        assert (m.rank_minimo, m.recommended_level, guilda.rank_por_nivel(m.recommended_level)) == (rank, nivel, rank)
        assert validar_roteiro(m) == [], m.id
        assert mapas.mapa_da_missao(m.id) is not None and m.id in _PREVISTAS
        criatura = next(c for c in CRIATURAS if c.id == m.final_enemy[0])
        assert (criatura.grupo, criatura.mundo) == ("missoes", mundo)


def test_nada_repete_as_fases_anteriores():
    titulos = [m.title for m in MISSOES_C6] + [HISTORIAS[h].title for h in GRUPO_C6]
    for t in titulos:
        assert not any(u in c5._fold(t) for u in JA_USADOS), t
    todos = [s.title for s in CATALOG.values()] + [h.title for h in HISTORIAS.values()]
    assert len(todos) == len(set(todos))


# As mesmas conferências das campanhas da Fase C5, com as campanhas desta fase.
@pytest.mark.parametrize("hid", list(GRUPO_C6))
def test_campanha_registrada(hid, monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", GRUPO_C6)
    c5.test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(hid)
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(hid)


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(GRUPO_C6))
async def test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid, monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", GRUPO_C6)
    await c5.test_chefe_cresce_com_2_e_com_6_herois(mesa6, hid)


@pytest.mark.asyncio
@pytest.mark.parametrize("hid", list(GRUPO_C6))
async def test_campanha_inteira_com_6_herois(mesa6, hid, monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", GRUPO_C6)
    await c5.test_campanha_inteira_com_6_herois_ate_o_item(mesa6, hid)


@pytest.mark.asyncio
@pytest.mark.parametrize("mid", list(SOLO_C6))
async def test_missao_solo_de_ponta_a_ponta(tmp_path, dados_no_maximo, mid):
    script = CATALOG[mid]
    rank, _nivel, decisao, _mundo = SOLO_C6[mid]
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    narrador = NarradorRoteirizado()
    app.state.narrator.gateway = app.state.gateway = narrador
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "ensaio_c6", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        p = (await client.post("/api/personagens", headers=h, json={
            "nome": "Lia Prumo", "origem": "Véspera", "arquetipo": "Errante", "conceito": "andarilha",
            "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}})).json()
        store = app.state.store
        ficha = store.get_character(store.user_by_username("ensaio_c6").id, p["id"])
        ficha.sheet = {**(ficha.sheet or {}), "guilda": {"rank": rank}}
        store.update_character_sheet(ficha)
        narrador.roteiro = _roteiro_do_ato(script)
        r = await client.post("/api/sagas", headers=h, json={"personagemId": p["id"], "roteiroId": mid})
        assert r.status_code == 200, r.text
        url = f"/api/sagas/{r.json()['id']}/turnos"

        async def agir(texto):
            resp = await client.post(url, headers=h, json={"texto": texto})
            assert resp.status_code == 200, (texto, resp.text)
            return resp.json()

        await client.post(url, headers=h, json={"abertura": True})
        ator = script.atores[0]
        marco = ator["marcoAoIdentificar"]
        ponto = next(pt for pt in mapas.pontos_da_missao(mid) if pt["id"] == f"obj-{marco}")
        narrador.roteiro["vou até"] = _passo(estado={"local": ponto["nome"]})
        assert (await agir(f"Vou até {ponto['nome']}."))["mundo"]["local"] == ponto["nome"]
        jeitos = ("examino as pistas sobre", "reparo bem em", "pergunto com jeito a", "olho em volta de")
        feito = False
        for tentativa in range(8):
            r = await agir(f"Eu {jeitos[tentativa % 4]} {ator['referencia']}.")
            if r["mundo"]["progressoConclusao"].get(marco):
                feito = True
                break
        assert feito, mid
        r = await agir(f"Baixo a arma e proponho uma trégua a {script.final_enemy[1]}.")
        inimigo = next(m[0] for m in script.markers if m[2] == "inimigo")
        assert r["mundo"]["progressoConclusao"][inimigo] is True, r["mundo"]["progressoConclusao"]
        final = await agir(decisao)
        assert final["mundo"]["objetivoStatus"] == "concluida", final["mundo"]["progressoConclusao"]
    app.state.store.close()
