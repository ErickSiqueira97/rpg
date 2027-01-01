"""Árvore de Habilidades, Lote A1, PR4: a tela da Árvore (teia), o selo por técnica e as rotas.

Travam: o mapa de selos cobre todo nó e nenhum selo repete outro (aceite do Erick, 21/12 20:57); a teia respira
(nenhum par de nós a menos de `ESPACO`, aceite de 21/12 20:47); a carta diz exatamente o que o motor diria (estado e
motivo nó a nó contra `aprender_no`); as rotas recusam com o motivo do motor sem mutar; e flag desligada = o jogo de
hoje (rotas inexistentes, `/api/saude` e `/tecnicas` sem campo novo)."""

import json
import math
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from app import arvore, arvore_selos, arvore_tela
from app.arvore import MESTRES, aprender_no, arvore_nova, nos
from app.config import Settings
from app.engine import habilidades
from app.factory import create_app
from app.techniques import TECNICAS, estado_tecnicas

RAIZ = Path(__file__).resolve().parent.parent
ALTOS = {a: 16 for a in ("forca", "agilidade", "vigor", "intelecto", "percepcao", "essencia")}
BAIXOS = {a: 10 for a in ("forca", "agilidade", "vigor", "intelecto", "percepcao", "essencia")}


@pytest.fixture
def ligada(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")


def heroi(nivel=1, acesos=None, mestres=(), gastos=None, **extra):
    arv = arvore_nova()
    arv["nos"] = {tid: {"origem": origem} for tid, origem in (acesos or {}).items()}
    arv["gastos"] = sum(1 for o in (acesos or {}).values() if o == "ponto") if gastos is None else gastos
    arv["mestres"] = {m: {"em": 0, "runas": 0} for m in mestres}
    base = {"classeId": "grimorista", "nivel": nivel, "reserva": "plena", "viaId": "grimorio", "arvore": arv,
            "peMax": 14}
    base.update(extra)
    return base


# ------------------------------------------------------------------ selos por técnica


def test_mapa_de_selos_versionado_e_o_que_o_gerador_produz_agora():
    gerado = arvore_selos.mapa_em_texto(arvore_selos.gerar_selos())
    assert gerado == arvore_selos.SELOS_PATH.read_text(encoding="utf-8")
    saida = subprocess.run([sys.executable, "scripts/gerar_selos.py", "--conferir"], cwd=RAIZ, capture_output=True,
                           text=True)
    assert saida.returncode == 0, saida.stdout + saida.stderr


def test_todo_no_da_arvore_tem_selo_proprio():
    selos = arvore_selos.mapa()["selos"]
    ids = [no["id"] for no in arvore.tabela()["nos"]]
    assert len(ids) == 209 and set(selos) == set(ids)
    for spec in selos.values():
        assert spec["familia"] in arvore_selos.FAMILIAS
        assert spec["forma"] in arvore_selos.FORMAS and spec["detalhe"] in arvore_selos.DETALHES
        assert spec["moldura"] in arvore_selos.MOLDURAS


def test_nenhuma_tecnica_repete_o_selo_de_outra():
    selos = arvore_selos.mapa()["selos"]
    chaves = [arvore_selos.chave(s) for s in selos.values()]
    assert len(set(chaves)) == len(chaves)
    # Mais forte que o pedido: nem o miolo (família × forma × detalhe) se repete, mesmo em camadas diferentes.
    miolos = [c[:3] for c in chaves]
    assert len(set(miolos)) == len(miolos)


def test_moldura_e_a_camada_e_a_familia_segue_o_tema():
    indice = nos()
    for tid, spec in arvore_selos.mapa()["selos"].items():
        assert spec["moldura"] == arvore_selos.MOLDURAS[indice[tid]["camada"]]
    selos = arvore_selos.mapa()["selos"]
    fogo = [tid for tid, t in TECNICAS.items() if t.get("dano") == "fogo"]
    assert fogo and all(selos[tid]["familia"] == "fogo" for tid in fogo)
    assert all(selos[tid]["familia"] == "cura" for tid, t in TECNICAS.items() if t["modo"] == "cura" and not t.get("dano"))
    assert len(arvore_selos.mapa()["familias"]) >= 20  # linguagem compartilhada, não 1 família por técnica


# ------------------------------------------------------------------ a teia respira


def test_nenhum_par_de_nos_mais_perto_que_o_espaco_minimo():
    pos = arvore_tela.layout()["nos"]
    assert set(pos) == set(nos())
    assert arvore_tela.distancia_minima(pos) >= arvore_tela.ESPACO
    # Cada nó cabe no espaço: o nó visual mais o rótulo (2 linhas) nunca encostam no vizinho.
    assert max(p["r"] for p in pos.values()) * 2 + 12 < arvore_tela.ESPACO


def test_portoes_dos_mestres_tem_anel_livre_e_ficam_nas_fronteiras_c2_c4_c5():
    lay = arvore_tela.layout()
    assert set(lay["portoes"]) == {m["camada"] for m in MESTRES} == {2, 4, 5}
    aneis = {a["camada"]: a for a in lay["camadas"]}
    for camada, raio in lay["portoes"].items():
        assert aneis[camada - 1]["ate"] < raio < aneis[camada]["de"]
        for p in lay["nos"].values():
            assert abs(math.hypot(p["x"], p["y"]) - raio) >= arvore_tela.ESPACO * 0.9
    for p in lay["nos"].values():
        assert math.hypot(p["x"], p["y"]) - p["r"] > arvore_tela.RAIO_MEDALHAO + 40


def test_cada_no_fica_no_setor_do_seu_tronco_e_no_anel_da_sua_camada():
    lay = arvore_tela.layout()
    aneis = {a["camada"]: a for a in lay["camadas"]}
    for tid, p in lay["nos"].items():
        no = nos()[tid]
        raio = math.hypot(p["x"], p["y"])
        assert aneis[no["camada"]]["de"] - 1 <= raio <= aneis[no["camada"]]["ate"] + 1
        centro = lay["centros"][no["tronco"]]
        desvio = (math.atan2(p["y"], p["x"]) - centro + math.pi) % (2 * math.pi) - math.pi
        assert abs(desvio) <= lay["larguras"][no["tronco"]] / 2


# ------------------------------------------------------------------ a carta diz o que o motor diria


def _confere_com_o_motor(sheet, attrs, runas):
    estado = arvore_tela.estado_arvore(sheet, attrs, runas)
    for no in estado["nos"]:
        if no["estado"] in {"aceso", "heranca", "suspenso", "concedida"}:
            continue
        s, mochila = json.loads(json.dumps(sheet)), {"runas": runas}
        resposta = aprender_no(s, mochila, attrs, no["id"])
        assert no["podeAprender"] == resposta["ok"], no["id"]
        if not resposta["ok"]:
            assert no["motivo"] == resposta["linhas"][0], no["id"]
            assert no["motivo"] in [f["texto"] for f in no["faltas"]]
    return estado


@pytest.mark.parametrize("nivel,attrs,runas,mestres", [
    (1, BAIXOS, 0, ()), (5, ALTOS, 0, ()), (5, ALTOS, 500, ()), (9, ALTOS, 2000, ("1",)), (12, BAIXOS, 80, ("1",)),
])
def test_estado_e_motivo_de_cada_no_batem_com_aprender_no(ligada, nivel, attrs, runas, mestres):
    acesos = {"grimorio_centelha": "ponto", "grimorio_sopro_geada": "heranca", "grimorio_vida_falsa": "ponto",
              "grimorio_raio_gelo": "caminho"}
    _confere_com_o_motor(heroi(nivel=nivel, acesos=acesos, mestres=mestres), attrs, runas)


def test_estados_aceso_heranca_caminho_suspenso_disponivel_travado(ligada):
    acesos = {"grimorio_centelha": "ponto", "grimorio_sopro_geada": "heranca", "grimorio_raio_gelo": "caminho"}
    alto = next(tid for tid, t in TECNICAS.items() if t["via"] == "grimorio" and t["circulo"] == 3)
    acesos[alto] = "heranca"
    estado = {n["id"]: n for n in arvore_tela.estado_arvore(heroi(nivel=3, acesos=acesos), ALTOS, 0)["nos"]}
    assert estado["grimorio_centelha"]["estado"] == "aceso" and estado["grimorio_centelha"]["utilizavel"]
    assert estado["grimorio_sopro_geada"]["estado"] == "heranca"
    # A14: caminho de herança acende e abre o pré-requisito, mas não é técnica utilizável.
    assert estado["grimorio_raio_gelo"]["estado"] == "caminho" and not estado["grimorio_raio_gelo"]["utilizavel"]
    assert estado[alto]["estado"] == "suspenso" and estado[alto]["motivo"] == arvore.suspensao(heroi(nivel=3), alto)
    assert estado[alto]["motivo"].startswith("Você já sabe, falta fôlego")
    assert estado["grimorio_vida_falsa"]["estado"] == "disponivel" and estado["grimorio_vida_falsa"]["podeAprender"]
    travado = estado["grimorio_relampago"]
    assert travado["estado"] == "travado" and travado["faltas"]
    assert [f["tipo"] for f in travado["faltas"]] == ["mestre"]  # nível 3 pleno já alcança C2; falta o 1º Mestre


def test_o_que_falta_vem_itemizado_ponto_caminho_atributo_camada_mestre_taxa(ligada):
    sem_ponto = heroi(nivel=1, acesos={"grimorio_centelha": "ponto"})
    no = nos()["grimorio_relampago"]
    tipos = [f["tipo"] for f in arvore_tela.faltas(sem_ponto, {"runas": 0}, BAIXOS, no, nos())]
    assert tipos == ["ponto", "caminho", "atributo", "camada", "mestre"]
    pronto = heroi(nivel=5, acesos={t: "ponto" for t in ("grimorio_centelha", "grimorio_sopro_geada",
                                                          "grimorio_vida_falsa", "grimorio_raio_gelo")}, gastos=0)
    tipos = [f["tipo"] for f in arvore_tela.faltas(pronto, {"runas": 10}, ALTOS, no, nos())]
    assert tipos == ["taxa"]


def test_dip_aparece_na_carta_do_no_de_outra_via(ligada):
    estado = {n["id"]: n for n in arvore_tela.estado_arvore(heroi(nivel=3), ALTOS, 0)["nos"]}
    fe = next(n for n in estado.values() if n["tronco"] == "fe" and n["abertura"])
    assert fe["faltas"][0]["tipo"] == "dip" and "1º Mestre" in fe["motivo"]


def test_cabecalho_saldo_pe_progresso_e_mestres(ligada):
    acesos = {"grimorio_centelha": "ponto", "grimorio_sopro_geada": "ponto", "grimorio_vida_falsa": "ponto"}
    estado = arvore_tela.estado_arvore(heroi(nivel=5, acesos=acesos), ALTOS, 40)
    assert estado["saldo"] == 2 and estado["pontosTotais"] == 5 and estado["pe"] == {"atual": 14, "max": 14}
    grim = next(p for p in estado["progresso"] if p["tronco"] == "grimorio")
    assert grim["acesos"] == 3 and grim["total"] == sum(1 for n in nos().values() if n["tronco"] == "grimorio")
    assert sum(p["total"] for p in estado["progresso"]) == 209
    m1, m2, m3 = estado["mestres"]
    assert m1["estado"] == "falta_taxa" and "75" in m1["motivo"]
    assert m2["estado"] == "falta_anterior" and m3["estado"] == "falta_anterior"
    rico = arvore_tela.estado_arvore(heroi(nivel=5, acesos=acesos, mestres=("1",)), ALTOS, 40)
    assert [m["estado"] for m in rico["mestres"]] == ["concluido", "falta_investimento", "falta_anterior"]


def test_o_painel_da_via_traz_o_texto_do_catalogo_sem_inventar(ligada):
    # Erick (23/12 17:44): tocar no emblema explica a Via. O texto é o da tabela "Vias de Energia" de docs/catalogo.md,
    # palavra por palavra; Energia e Qualquer Via não estão lá, então não têm "sabor" (só a regra do motor).
    from app.catalog import VIAS

    estado = arvore_tela.estado_arvore(heroi(), ALTOS, 0)
    vias = estado["vias"]
    troncos = {p["tronco"] for p in estado["progresso"]}
    assert troncos == set(vias) == {v["id"] for v in VIAS} | {"", "*"}
    linhas = {ln.split("|")[1].strip(): ln for ln in (RAIZ / "docs/catalogo.md").read_text().splitlines() if ln.startswith("| ")}
    for v in VIAS:
        linha = linhas[v["nome"]]
        for chave in ("sabor", "atributo", "regra", "custo"):
            assert f"| {vias[v['id']][chave]} |" in linha, (v["id"], chave)
    assert vias[""]["sabor"] is None and vias["*"]["sabor"] is None
    assert vias[""]["regra"] and vias["*"]["regra"]
    # A reserva do herói (para o painel da Via dele): o nome e o nível de cada círculo, da tabela do motor.
    assert estado["reserva"] == {"id": "plena", "nome": "Plena", "niveis": {"0": 1, "1": 1, "2": 3, "3": 5, "4": 7, "5": 9}}
    assert arvore_tela.estado_arvore(heroi(reserva="marcial"), ALTOS, 0)["reserva"]["niveis"] == {"0": 1, "1": 1}
    assert arvore_tela.estado_arvore(heroi(reserva="nenhuma", viaId=None), ALTOS, 0)["reserva"] is None


def test_caminho_ate_o_alvo_e_os_que_faltam(ligada):
    sheet = heroi(nivel=1, acesos={"grimorio_centelha": "ponto"})
    estado = arvore_tela.estado_arvore(sheet, ALTOS, 0, alvo="grimorio_relampago")
    assert estado["caminho"]["ids"] == ["grimorio_centelha", "grimorio_raio_gelo", "grimorio_relampago"]
    assert estado["caminho"]["faltam"] == ["grimorio_raio_gelo", "grimorio_relampago"]
    assert arvore_tela.estado_arvore(sheet, ALTOS, 0, alvo="nao_existe")["caminho"] is None


def test_no_publico_traz_selo_arte_custo_de_pe_e_posicao(ligada):
    estado = arvore_tela.estado_arvore(heroi(), ALTOS, 0)
    assert len(estado["nos"]) == 209
    centelha = next(n for n in estado["nos"] if n["id"] == "grimorio_centelha")
    assert centelha["selo"] == arvore_selos.selo("grimorio_centelha")
    assert {"url", "provisorio", "todo"} <= set(centelha["arte"]) and centelha["custoPe"] == 0
    assert {"x", "y", "r"} <= set(centelha) and centelha["abertura"]
    assert sum(1 for n in estado["nos"] if n["apice"]) == sum(1 for n in nos().values() if n["camada"] == 5)


def test_ficha_sem_arvore_ve_a_teia_so_para_ler(ligada):
    estado = arvore_tela.estado_arvore({"classeId": "grimorista", "nivel": 3, "reserva": "plena",
                                        "viaId": "grimorio"}, ALTOS, 0)
    assert estado["temArvore"] is False and estado["saldo"] == 0
    assert all(not n["podeAprender"] and n["motivo"] == "Esta ficha ainda não tem Árvore." for n in estado["nos"])


# ------------------------------------------------------------------ rotas


def _app(tmp_path, ligada_flag):
    return create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                               feature_arvore=ligada_flag))


async def _heroi_api(client, store, sheet_extra=None, runas=0):
    token = (await client.post("/api/cadastro", json={"usuario": "arv" + str(id(client))[-6:], "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lis", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
            "classe": "grimorista", "raca": "longevo", "via": "grimorio",
            "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
            "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    cid = (await client.post("/api/personagens", headers=h, json=body)).json()["id"]
    user = store.get_user_by_token(token) if hasattr(store, "get_user_by_token") else None
    character = next(c for c in _todas(store) if c.id == cid)
    if sheet_extra is not None:
        character.sheet = {**(character.sheet or {}), **sheet_extra}
        store.update_character(character)
    if runas:
        store.wallet_apply("personagem", cid, "runas", runas, reason="teste", source_type="teste", key=f"r{cid}", now=1)
    return h, cid, user


def _todas(store):
    rows = store._db.execute("SELECT user_id, id FROM characters").fetchall()
    return [store.get_character(r["user_id"], r["id"]) for r in rows]


def _ficha(store, cid):
    return next(c for c in _todas(store) if c.id == cid)


@pytest.mark.asyncio
async def test_flag_desligada_rotas_nao_existem_e_saude_e_tecnicas_iguais(tmp_path, monkeypatch):
    monkeypatch.delenv("FEATURE_ARVORE", raising=False)
    app = _app(tmp_path, False)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, _ = await _heroi_api(client, app.state.store)
        inexistente = await client.get(f"/api/personagens/{cid}/rota-que-nao-existe", headers=h)
        for metodo, caminho in (("GET", "arvore"), ("POST", "arvore/aprender"), ("POST", "arvore/mestre")):
            r = await client.request(metodo, f"/api/personagens/{cid}/{caminho}", headers=h, json={"no": "grimorio_centelha"})
            assert r.status_code in {404, 405} and r.content == (inexistente.content if r.status_code == 404 else r.content)
            assert r.status_code == 404 or metodo == "POST"
        saude = (await client.get("/api/saude")).json()
        assert "arvore" not in saude
        tecnicas = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=h)).json()
        ficha = _ficha(app.state.store, cid)
        # Com a flag desligada, nada da Árvore vaza: as técnicas são as de antes. Só os dons do herói (item 9 do QA,
        # 22/12) vêm junto — são as habilidades sem PE, que valem com ou sem a Árvore.
        dons = tecnicas.pop("dons")
        assert tecnicas == json.loads(json.dumps(estado_tecnicas(ficha.sheet, ficha.attributes)))
        assert dons == json.loads(json.dumps(habilidades.publicas(ficha.sheet)))
        assert "arvore" not in tecnicas and "heroi" not in tecnicas
    app.state.store.close()


@pytest.mark.asyncio
async def test_flag_ligada_estado_aprender_e_cada_recusa(tmp_path, ligada):
    app = _app(tmp_path, True)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/api/saude")).json()["arvore"] is True
        h, cid, _ = await _heroi_api(client, store, {"arvore": arvore_nova(), "nivel": 3})
        estado = (await client.get(f"/api/personagens/{cid}/arvore?alvo=grimorio_raio_gelo", headers=h)).json()
        assert estado["temArvore"] and estado["saldo"] == 3 and len(estado["nos"]) == 209
        assert estado["caminho"]["ids"] == ["grimorio_centelha", "grimorio_raio_gelo"]
        # O centro da teia é o retrato do herói (QA do Erick, 22/12): nome, retrato, raça e corpo vêm no estado.
        assert estado["heroi"] == {"nome": "Lis", "retrato": None, "racaId": "longevo", "corpo": _ficha(store, cid).sheet.get("corpo") or ""}
        ficha = _ficha(store, cid)
        ficha.sheet = {**ficha.sheet, "retrato": {"tipo": "upload", "url": "/api/retratos/x.jpg"}}
        store.update_character(ficha)
        assert (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()["heroi"]["retrato"] == {"tipo": "upload", "url": "/api/retratos/x.jpg"}
        # Os dons do herói (item 9 do QA, caso do Wendel): "Golpe Pleno" vem com origem, o que faz e como usar, na Árvore
        # e na lista de técnicas da missão; não vira nó e não muda os pontos.
        ficha = _ficha(store, cid)
        ficha.sheet = {**ficha.sheet, "habilidades": [*(ficha.sheet.get("habilidades") or []), "golpe_carregado"]}
        store.update_character(ficha)
        com_dom = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
        golpe = next(d for d in com_dom["dons"] if d["id"] == "golpe_carregado")
        assert golpe["nome"] == "Golpe Pleno" and golpe["origem"] and "dano dobrado" in golpe["regra"] and "carrego o golpe" in golpe["comoUsar"]
        assert len(com_dom["nos"]) == 209 and com_dom["saldo"] == 3 and not any(n["id"] == "golpe_carregado" for n in com_dom["nos"])
        tecnicas = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=h)).json()
        assert any(d["id"] == "golpe_carregado" and d["nome"] == "Golpe Pleno" for d in tecnicas["dons"])

        async def aprender(no):
            return await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": no})

        antes = json.dumps(_ficha(store, cid).sheet, sort_keys=True)
        r = await aprender("grimorio_raio_gelo")  # pré-requisito apagado
        assert r.status_code == 400 and r.json()["mensagem"] == "Antes, acenda Centelha."
        r = await aprender("nao_existe")
        assert r.status_code == 400 and r.json()["mensagem"] == "Esse nó não existe na Árvore."
        fe = next(n["id"] for n in estado["nos"] if n["tronco"] == "fe" and n["abertura"])
        r = await aprender(fe)  # dip sem 1º Mestre
        assert r.status_code == 400 and "1º Mestre" in r.json()["mensagem"]
        assert json.dumps(_ficha(store, cid).sheet, sort_keys=True) == antes  # recusa não muta

        r = await aprender("grimorio_centelha")
        assert r.status_code == 200 and r.json()["no"] == "grimorio_centelha"
        no = next(n for n in r.json()["arvore"]["nos"] if n["id"] == "grimorio_centelha")
        assert no["estado"] == "aceso" and r.json()["arvore"]["saldo"] == 2
        assert "grimorio_centelha" in arvore.utilizaveis(_ficha(store, cid).sheet)
        r = await aprender("grimorio_centelha")
        assert r.status_code == 400 and "já está acesa" in r.json()["mensagem"]
        assert (await aprender("grimorio_raio_gelo")).status_code == 200
        assert (await aprender("grimorio_sopro_geada")).status_code == 200
        r = await aprender("grimorio_vida_falsa")  # saldo zerado
        assert r.status_code == 400 and r.json()["mensagem"] == arvore.MOTIVO_SEM_PONTO
    store.close()


@pytest.mark.asyncio
async def test_portao_de_mestre_cobra_a_taxa_na_carteira_ou_recusa_sem_runas(tmp_path, ligada):
    app = _app(tmp_path, True)
    store = app.state.store
    acesos = {t: {"origem": "ponto"} for t in ("grimorio_centelha", "grimorio_sopro_geada", "grimorio_vida_falsa",
                                                "grimorio_raio_gelo")}
    arv = {**arvore_nova(), "nos": acesos, "gastos": 4}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, _ = await _heroi_api(client, store, {"arvore": arv, "nivel": 6}, runas=50)
        store_attrs = _ficha(store, cid)
        store_attrs.attributes = {**(store_attrs.attributes or {}), "intelecto": 16}
        store.update_character(store_attrs)
        r = await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": "grimorio_relampago"})
        assert r.status_code == 400 and r.json()["mensagem"] == "O 1º Mestre cobra 75 Runas; você tem 50."
        assert store.wallet_balance("personagem", cid, "runas", 2) == 50
        store.wallet_apply("personagem", cid, "runas", 50, reason="teste", source_type="teste", key="mais", now=1)
        r = await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": "grimorio_relampago"})
        assert r.status_code == 200 and r.json()["mestre"] == "1" and r.json()["runasCobradas"] == 75
        assert store.wallet_balance("personagem", cid, "runas", 2) == 25
        assert r.json()["arvore"]["mestres"][0]["estado"] == "concluido"
    store.close()


@pytest.mark.asyncio
async def test_concluir_mestre_pela_rota_e_atributo_baixo_recusa(tmp_path, ligada):
    app = _app(tmp_path, True)
    store = app.state.store
    acesos = {t: {"origem": "ponto"} for t in ("grimorio_centelha", "grimorio_sopro_geada", "grimorio_vida_falsa",
                                                "grimorio_raio_gelo")}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, _ = await _heroi_api(client, store, {"arvore": {**arvore_nova(), "nos": acesos, "gastos": 0},
                                                      "nivel": 6}, runas=100)
        ficha = _ficha(store, cid)
        ficha.attributes = {**(ficha.attributes or {}), "intelecto": 11}
        store.update_character(ficha)
        r = await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": "grimorio_relampago"})
        assert r.status_code == 400 and r.json()["mensagem"] == "A camada III (Maestria inicial) pede Intelecto 12; você tem 11."
        r = await client.post(f"/api/personagens/{cid}/arvore/mestre", headers=h, json={"mestre": "1"})
        assert r.status_code == 200 and r.json()["mestre"] == "1"
        assert store.wallet_balance("personagem", cid, "runas", 2) == 25
        r = await client.post(f"/api/personagens/{cid}/arvore/mestre", headers=h, json={"mestre": "1"})
        assert r.status_code == 400 and "já foi concluído" in r.json()["mensagem"]
    store.close()


@pytest.mark.asyncio
async def test_porta_migra_o_heroi_novo_no_primeiro_aprender_e_camada_alta_recusa(tmp_path, ligada):
    # Desde a virada (PR6), não existe mais "ficha sem Árvore" nas rotas: a porta migra o herói no
    # primeiro contato — a Centelha, que ele já usava pela trilha, nasce acesa de herança.
    app = _app(tmp_path, True)
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h, cid, _ = await _heroi_api(client, store)
        r = await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": "grimorio_centelha"})
        assert r.status_code == 400 and r.json()["mensagem"] == "Essa técnica já está acesa na sua Árvore."
        estado = (await client.get(f"/api/personagens/{cid}/arvore", headers=h)).json()
        assert estado["temArvore"] is True
        acesos = {t: {"origem": "ponto"} for t in ("grimorio_centelha", "grimorio_sopro_geada", "grimorio_vida_falsa",
                                                    "grimorio_raio_gelo")}
        ficha = _ficha(store, cid)
        ficha.sheet = {**ficha.sheet, "nivel": 2, "arvore": {**arvore_nova(), "nos": acesos, "gastos": 0}}
        ficha.attributes = {**(ficha.attributes or {}), "intelecto": 16}
        store.update_character(ficha)
        r = await client.post(f"/api/personagens/{cid}/arvore/aprender", headers=h, json={"no": "grimorio_relampago"})
        assert r.status_code == 400 and r.json()["mensagem"] == "Falta fôlego: destrava no nível 3."
        outro = await client.get("/api/personagens/nao-e-meu/arvore", headers=h)
        assert outro.status_code == 404 and outro.json()["mensagem"] == "Ficha não encontrada."
    store.close()


def test_palavra_de_rumo_gratis_na_arvore_ficha_e_motor():
    from app.rotas_comum import _character_detail
    from app.techniques import TECNICAS, carta, custo_da_tecnica

    tecnica = TECNICAS["fe_palavra_rumo"]
    sheet = heroi(viaId="fe", acesos={tecnica["id"]: "ponto"}, deck=[tecnica["id"]])
    estado = arvore_tela.estado_arvore(sheet, ALTOS, 0)
    no = next(n for n in estado["nos"] if n["id"] == tecnica["id"])
    ficha = carta(tecnica, sheet, ALTOS, "aprendida")
    deck = _character_detail(ALTOS, sheet, "Errante")["poderes"]["deck"]
    assert deck["itens"] == ["Palavra de Rumo"]
    assert deck["custosPe"] == [0]
    assert no["custoPe"] == ficha["custoPe"] == custo_da_tecnica(tecnica, sheet) == 0
