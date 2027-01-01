"""Carrossel, Fase 2: o catálogo de missões traz a recompensa só de leitura que o cartão mostra.
A ordem, a névoa e o cartão concluído no navegador estão em tests/js/carrossel-missoes.test.mjs."""

from app.missions import CATALOG
from app.progressao import RUNAS_POR_RANK, XP_POR_RANK
from app.poderes_mundo import RECOMPENSA_GUARDIAO, RECOMPENSAS_PODER, recompensa_publica


def test_recompensa_publica_tira_das_tabelas_e_nao_inventa():
    from app.items import LENDARIOS_DA_CICATRIZ, descrever

    for roteiro in CATALOG:
        itens = recompensa_publica(roteiro)["itens"]
        # Fase 1e: os lendários da Cicatriz aparecem como épicos no cartão.
        esperado = [f"{n} (épico)" if descrever(n)["id"] in LENDARIOS_DA_CICATRIZ else n
                    for n in RECOMPENSAS_PODER.get(roteiro, {}).get("itens", [])]
        if RECOMPENSA_GUARDIAO.get(roteiro) and RECOMPENSA_GUARDIAO[roteiro] not in esperado:
            esperado.append(RECOMPENSA_GUARDIAO[roteiro])
        assert itens == esperado
    assert recompensa_publica("roteiro-que-nao-existe") == {"itens": []}
    # Com rank: XP e Runas base da tabela (primeira vez, sem freio); saga paga 2× XP e 1,5× Runas.
    assert recompensa_publica("farol-de-vespera", "D") == {**recompensa_publica("farol-de-vespera"), "xp": 480, "runas": 80}
    assert recompensa_publica("x", "E", "saga") == {"itens": [], "xp": 360, "runas": 75}


def test_recompensa_publica_devolve_lista_nova():
    itens = recompensa_publica("livro-do-sal")["itens"]
    itens.append("mexida")
    assert "mexida" not in RECOMPENSAS_PODER["livro-do-sal"]["itens"]
    assert "mexida" not in recompensa_publica("livro-do-sal")["itens"]


import httpx  # noqa: E402
import pytest  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402


@pytest.mark.asyncio
async def test_api_missoes_traz_recompensa_com_e_sem_heroi(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        missoes = {m["id"]: m for m in (await client.get("/api/missoes")).json()["missoes"]}
        livro = missoes["livro-do-sal"]
        assert livro["recompensa"] == recompensa_publica("livro-do-sal", livro["rank"])
        assert (livro["recompensa"]["xp"], livro["recompensa"]["runas"]) == (XP_POR_RANK[livro["rank"]], RUNAS_POR_RANK[livro["rank"]])
        token = (await client.post("/api/cadastro", json={"usuario": "carrossel_m", "senha": "segredo1"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Lia", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
        com_heroi = (await client.get(f"/api/missoes?personagemId={pid}", headers=h)).json()["missoes"]
        assert all("recompensa" in m and isinstance(m["recompensa"]["itens"], list) for m in com_heroi)
    app.state.store.close()


def test_413_previa_do_heroi_aplica_repeticao_nivel_e_teto_sem_consumir_saldo():
    from copy import deepcopy
    from types import SimpleNamespace
    from app.progressao import CAMPO_CONCLUSOES, CAMPO_XP_DIA, recompensa_de_conclusao, teto_no_premio
    from app.rotas_sagas import _previa_da_missao
    from app.guilda import rank_de_roteiro

    script = CATALOG["livro-do-sal"]
    rank = rank_de_roteiro(script)
    sheet = {"nivel": 17, CAMPO_CONCLUSOES: {script.id: 1}, CAMPO_XP_DIA: {"dia": "hoje", "ganho": 999999, "nivel": 17}}
    antes = deepcopy(sheet)
    premio = recompensa_de_conclusao(rank, "missao", 17, 1)
    xp, _, pago = teto_no_premio(sheet, premio, premio["xp"], "hoje")
    previa = _previa_da_missao(script, SimpleNamespace(sheet=sheet), "hoje")
    assert (previa["xp"], previa["runas"], previa["motivo"]) == (xp, pago["runas"], pago["motivo"])
    assert previa["xp"] < XP_POR_RANK[rank] and previa["runas"] < RUNAS_POR_RANK[rank]
    assert sheet == antes
