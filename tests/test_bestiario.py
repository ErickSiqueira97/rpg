"""Fase C1: Bestiário. O catálogo sai dos roteiros (os mesmos números do combate), o motor grava o encontro
e a API só mostra a ficha da criatura encontrada; as outras são "?" sem nome, número nem mundo."""

import json
from pathlib import Path

import httpx
import pytest

from app import bestiario, cacada
from app.config import Settings
from app.engine.prova import boneco
from app.factory import create_app
from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.sagas import SAGAS
from app.story import ficha_do_chefe
from tests.test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401 (fixture)

RAIZ = Path(__file__).resolve().parent.parent
POR_ID = {c.id: c for c in bestiario.CRIATURAS}
# Criaturas das campanhas em grupo: o chefe de cada noite e um por nome de inimigo de frente.
_DE_CAMPANHA = (sum(1 for h in HISTORIAS.values() for a in h.atos if a.script.final_enemy)
                + len({(h.id, e["nome"]) for h in HISTORIAS.values() for a in h.atos for e in a.inimigos_frente}))
# Missões solo fora dos contratos (o Farol, o Livro do Sal e as da Fase C6): um chefe cada.
_DE_MISSAO = sum(1 for s in CATALOG.values() if not s.contrato and s.final_enemy)
# Espécies comuns da rotina (Bestiário 2): uma por modelo e lugar.
_DE_ROTINA = 20
# Sagas com chefe também no Ato 1 (As Fendas do Chamado, Referências F4): um a mais cada.
_ATO_1_COM_CHEFE = sum(1 for s in SAGAS.values() if s.atos[0].script and s.atos[0].script.final_enemy)
_TOTAL = 30 + 5 * (len(SAGAS) - 3) + _ATO_1_COM_CHEFE + _DE_CAMPANHA + _DE_MISSAO + _DE_ROTINA


def test_catalogo_tem_as_criaturas_do_plano():
    contratos = [s for s in CATALOG.values() if s.contrato]
    chefes_de_saga = [a.script for s in SAGAS.values() for a in s.atos if a.script and a.script.final_enemy]
    chefes_de_campanha = [a.script for h in HISTORIAS.values() for a in h.atos if a.script.final_enemy]
    assert len(contratos) == 15 and len(chefes_de_saga) == 14 + 5 * (len(SAGAS) - 3) + _ATO_1_COM_CHEFE and len(chefes_de_campanha) == sum(len(h.atos) for h in HISTORIAS.values())
    for script in [*contratos, *chefes_de_saga, *chefes_de_campanha, CATALOG["farol-de-vespera"], CATALOG["livro-do-sal"]]:
        assert script.final_enemy[0] in POR_ID, script.id
    assert {"boneco_afericao", "afogado", "onda_cinza", "seguranca", "cao_borrado", "escalador"} <= set(POR_ID)
    assert POR_ID["cao_borrado"].ids == ("cao_borrado_bosque", "cao_borrado_rio")
    assert POR_ID["escalador"].ids == ("escalador_muralha", "escalador_cisterna", "escalador_final")
    assert POR_ID["alferes_queimado"].mundo == POR_ID["escalador"].mundo == "Cinzário"

    # A Caçada (SRD 5.2.1, Etapa 3) soma uma por criatura do SRD já gravada; o grupo só aparece com alguma.
    assert len(bestiario.CRIATURAS) == len(POR_ID) == _TOTAL + len(cacada.criaturas())  # nenhuma repetida
    grupos = {g for g, _ in bestiario.GRUPOS} - (set() if cacada.criaturas() else {"cacadas"})
    assert {c.grupo for c in bestiario.CRIATURAS} == grupos


def test_numeros_sao_os_mesmos_do_combate():
    for script in CATALOG.values():
        if not script.contrato:
            continue
        cid, _nome, vida, ca = script.final_enemy
        c, stats = POR_ID[cid], ficha_do_chefe(script.final_enemy_stats)
        assert (c.vida, c.ca, c.ataque, c.dado, c.dano_mod, c.tipo_dano) == (
            vida, ca, stats["ataque"], stats["dado"], stats["danoMod"], stats["tipoDano"])
        assert c.qtd_dados == stats.get("qtdDados", 1)
        assert list(c.resistencias) == stats.get("resistencias", [])
    # Sem ficha no roteiro: o padrão do motor (+4, 1d6+2 contundente).
    guardiao = POR_ID["guardiao_farol"]
    assert (guardiao.ataque, guardiao.dano_texto()) == (4, "1d6+2 contundente")
    b = boneco(1)
    assert (POR_ID["boneco_afericao"].vida, POR_ID["boneco_afericao"].ca) == (b["vida"], b["ca"])
    assert POR_ID["rubra"].dano_texto() == "3d10+6 fogo" and POR_ID["rubra"].mundo == "o Rasgo"
    assert POR_ID["automato_contrapeso"].ficha()["resistencias"] == ["perfurante"]
    assert POR_ID["afogado"].ids == ("afogado_cais", "afogado_salinas", "afogado_farol")


def test_mundo_de_origem():
    assert bestiario.mundo_do_lugar("Horto Borrado, Aquarela") == "Aquarela"
    assert bestiario.mundo_do_lugar("Poço do Avesso, nas Salinas do Relento") == "Avesso"
    assert POR_ID["matriarca_sal_torto"].mundo == "Avesso"
    assert POR_ID["guarda_favo"].mundo == "Metrônomo"
    assert POR_ID["ouvinte"].mundo == "Aquarela"
    assert {c.mundo for c in bestiario.CRIATURAS} <= {"Véspera", "Aquarela", "Metrônomo", "Cinzário", "Avesso", "o Rasgo", "Urdume", "Gume", "Areal das Horas"}


def test_so_o_motor_conta_o_encontro():
    parado = {"id": "rubra", "vida": 130, "vidaMax": 130, "ativo": False, "final": True}
    assert not bestiario.encontrou(parado)
    assert bestiario.encontrou({**parado, "ativo": True})
    assert bestiario.encontrou({**parado, "vida": 120})
    assert bestiario.encontrou({**parado, "superado": True}) and bestiario.derrotou({**parado, "superado": True})
    assert bestiario.encontrou({**parado, "recuou": True}) and not bestiario.derrotou({**parado, "recuou": True})
    assert bestiario.criatura_do_inimigo({"id": "afogado_farol"}).id == "afogado"
    # Bestiário 2: o inimigo da rotina, de qualquer rank, é a espécie comum do modelo e do lugar.
    assert bestiario.criatura_do_inimigo({"id": "rotina_praga_vespera_e"}).id == "rotina_praga_vespera"
    assert bestiario.criatura_do_inimigo({"id": "rotina_praga_vespera_s"}).id == "rotina_praga_vespera"


@pytest.mark.asyncio
async def test_bestiario_pela_api_sem_spoiler(tmp_path, dados_no_maximo):  # noqa: F811
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/api/bestiario")).status_code == 401
        token = (await client.post("/api/cadastro", json={"usuario": "bestia_teste", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        ficha = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "jovem espadachim",
                 "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
        personagem = (await client.post("/api/personagens", headers=h, json=ficha)).json()
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": personagem["id"],
                                                                 "roteiroId": "farol-de-vespera"})).json()
        url = f"/api/sagas/{saga['id']}/turnos"
        await client.post(url, headers=h, json={"abertura": True})

        # Abriu a missão, mas ainda não enfrentou o Guardião: nenhum nome aparece. O que está ao alcance do rank
        # (Bestiário 2, etapa 0) mostra só silhueta, mundo, rank e pista; o resto é "?".
        b = (await client.get("/api/bestiario", headers=h)).json()
        assert (b["total"], b["encontradas"]) == (_TOTAL + len(cacada.criaturas()), 0)
        texto = json.dumps(b, ensure_ascii=False)
        for c in bestiario.CRIATURAS:
            assert c.nome not in texto
        itens = [item for g in b["grupos"] for item in g["itens"]]
        assert all(not item["encontrada"] for item in itens)
        assert all(set(item) <= {"id", "grupo", "mundo", "rank", "pista", "encontrada", "etapa"} for item in itens)
        assert {item["etapa"] for item in itens} == {0, -1}
        assert all(item["rank"] in (None, "E") for item in itens if item["etapa"] == 0)
        assert all(item == {"encontrada": False, "etapa": -1} for item in itens if item["etapa"] == -1)

        for texto_turno in ("Falo com Maíra: o que há na caixa?",
                            "Subo a escadaria do farol e examino o símbolo riscado na porta.",
                            "Baixo a arma e proponho um acordo ao Guardião: mostro o símbolo da caixa."):
            assert (await client.post(url, headers=h, json={"texto": texto_turno})).status_code == 200

        b = (await client.get("/api/bestiario", headers=h)).json()
        assert b["encontradas"] == 1
        missoes = next(g for g in b["grupos"] if g["id"] == "missoes")
        guardiao = next(i for i in missoes["itens"] if i["encontrada"])
        assert guardiao["nome"] == "Guardião do Farol de Véspera" and guardiao["derrotada"] is True
        assert (guardiao["pv"], guardiao["ca"], guardiao["ataque"], guardiao["dano"]) == (16, 12, "+4", "1d6+2 contundente")
        assert guardiao["mundo"] == "Véspera" and guardiao["onde"] == "O sinal do farol"

        # Outro jogador não herda o encontro.
        outro = (await client.post("/api/cadastro", json={"usuario": "bestia_outro", "senha": "segredo"})).json()["token"]
        b2 = (await client.get("/api/bestiario", headers={"Authorization": f"Bearer {outro}"})).json()
        assert b2["encontradas"] == 0


def test_tela_do_bestiario():
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    js = (RAIZ / "static" / "bestiario.js").read_text(encoding="utf-8")
    css = (RAIZ / "static" / "ux.css").read_text(encoding="utf-8")
    assert 'id="perfil-tab-bestiario" aria-controls="perfil-bestiario"' in html
    # Fase 2: o bestiario.js saiu da primeira tela (teto de 240 KB) e baixa sob demanda pelo app.js e pelo perfis.js.
    app_js = (RAIZ / "static" / "app.js").read_text(encoding="utf-8")
    perfis = (RAIZ / "static" / "perfis.js").read_text(encoding="utf-8")
    assert "bestiario.js" not in html
    assert 'BESTIARIO_JS = "/static/bestiario.js?v=2"' in app_js and 'rpgCarregarTardio("/static/bestiario.js?v=2")' in perfis
    assert 'fetch' not in js and 'api("/api/bestiario")' in js
    assert '"Ainda não encontrada"' in js
    # UX5-04 (L2): grade densa de silhuetas, 4 colunas no celular e 8 no computador, com a ficha na folha.
    assert "#perfil-bestiario .bestiario-grade { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));" in css
    assert "rpgFolha.abrir(" in js


def test_mesa_em_grupo_grava_para_todos():
    import sqlite3

    db = sqlite3.connect(":memory:")
    db.executescript(bestiario.TABELA)
    mundo = {"inimigos": [{"id": "afogado_cais", "vida": 3, "vidaMax": 7, "ativo": True},
                          {"id": "afogado_farol", "vida": 7, "vidaMax": 7, "ativo": False},
                          {"id": "eco_3", "vida": 5, "vidaMax": 8, "ativo": True}]}
    bestiario.registrar(db, ["ana", "bia"], mundo, 100)
    bestiario.registrar(db, ["ana"], {"inimigos": [{"id": "afogado_salinas", "vida": 0, "vidaMax": 7, "ativo": True}]}, 200)
    assert db.execute("SELECT user_id, criatura, encontrada_em, derrotada FROM bestiario ORDER BY user_id").fetchall() == [
        ("ana", "afogado", 100, 1), ("bia", "afogado", 100, 0)]
    v = bestiario.visao(db, "bia")
    assert v["encontradas"] == 1
