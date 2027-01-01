"""Guilda, Fase 4: subir e cair de rank.

Sobe sozinho quando cumpre o rank seguinte (cartão 417: no fim da missão e ao voltar à cidade), uma letra por vez
(S pede 30 dias sem queda); a reavaliação do balcão continua existindo. Cai uma letra com 3 derrotas
seguidas em contratos do próprio rank, 3 abandonos entre os últimos 10 contratos ou 60 dias sem missão (S não
cai por inatividade). Só contratos da Guilda pesam; nunca abaixo de E; nada é apagado.
"""

import time

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.contratos import HORTO
from app.factory import create_app

DIA = guilda.DIA
T0 = 1_800_000_000
FICHA = {"nome": "Trama Vidal", "origem": "Vale", "arquetipo": "Errante", "conceito": "andarilha",
         "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


def _com_rank(rank, nivel=1, quando=T0, feitos=()):
    sheet = {"nivel": nivel, "guilda": {"rank": rank, "ultimaAvaliacao": quando, "historico": [], "criadoNaGuilda": True}}
    return guilda.registrar_feitos(sheet, list(feitos), quando)


def _contrato(tipo, i, rank, em, contrato=True):
    return {"tipo": tipo, "id": f"aventura-{tipo}-{i}", "rank": rank, "nome": "Contrato", "em": em, "contrato": contrato}


def _missoes(rank, n, chefes=0, em=T0 - 10):
    return [{"tipo": "missao", "id": f"m-{rank}-{i}", "rank": rank, "em": em} for i in range(n)] + \
           [{"tipo": "chefe", "id": f"c-{rank}-{i}", "rank": rank, "em": em} for i in range(chefes)]


# --------------------------------------------------------------------------- subir


def test_reavaliacao_sobe_uma_letra_por_vez():
    sheet = _com_rank("E", nivel=12, feitos=_missoes("B", 3, chefes=2) + _missoes("C", 2, chefes=1))
    assert guilda.avaliar(sheet, {})["rankAlcancado"] in {"B", "A"}
    sheet, res = guilda.reavaliar(sheet, {}, agora=T0 + DIA)
    assert res["mudou"] and (res["de"], res["rank"]) == ("E", "D")
    assert guilda.estado(sheet)["rank"] == "D"
    assert "outra reavaliação" in res["motivo"]
    sheet, res = guilda.reavaliar(sheet, {}, agora=T0 + 2 * DIA)
    assert guilda.estado(sheet)["rank"] == "C"
    historico = guilda.estado(sheet)["historico"]
    assert [(h["de"], h["para"]) for h in historico] == [("E", "D"), ("D", "C")]
    assert historico[-1]["motivo"] and historico[-1]["feitos"]
    assert any("Subiu do rank D para o rank C" in c["texto"] for c in guilda.estado(sheet)["cronica"])


def test_reavaliacao_sem_cumprir_nao_muda_e_diz_o_que_falta():
    sheet = _com_rank("E", nivel=1)
    novo, res = guilda.reavaliar(sheet, {}, agora=T0 + DIA)
    assert res["mudou"] is False and res["rank"] == "E" and res["faltam"]
    assert novo == sheet
    assert not guilda.publico(sheet, {})["reavaliacaoDisponivel"]


def test_reavaliacao_nunca_desce():
    sheet = _com_rank("B", nivel=1)
    novo, res = guilda.reavaliar(sheet, {}, agora=T0 + DIA)
    assert res["mudou"] is False and guilda.estado(novo)["rank"] == "B"


def test_s_pede_30_dias_sem_queda():
    feitos = _missoes("A", 3, chefes=2) + _missoes("B", 2, chefes=1) + _missoes("C", 2, chefes=1)
    sheet = _com_rank("A", nivel=20, feitos=feitos)
    queda = {"de": "S", "para": "A", "em": T0 - 10 * DIA, "motivo": "caiu"}
    sheet["guilda"]["historico"] = [queda]
    av = guilda.avaliar(sheet, {})
    assert av["rankAlcancado"] == "S"
    _novo, res = guilda.reavaliar(sheet, {}, agora=T0)
    assert res["mudou"] is False and any("30 dias" in f for f in res["faltam"])
    novo, res = guilda.reavaliar(sheet, {}, agora=T0 + 21 * DIA)
    assert res["mudou"] and guilda.estado(novo)["rank"] == "S"


# --------------------------------------------------------------------------- subir sozinho (cartão 417)


def test_promocao_automatica_sobe_uma_letra_por_vez_ate_onde_cumpre():
    sheet = _com_rank("E", nivel=8, feitos=_missoes("C", 3, chefes=1) + _missoes("D", 2))
    alcancado = guilda.avaliar(sheet, {})["rankAlcancado"]
    novo, linhas = guilda.promover(sheet, {}, agora=T0 + DIA)
    assert guilda.estado(novo)["rank"] == alcancado != "E"
    historico = guilda.estado(novo)["historico"]
    letras = guilda.RANKS[:guilda.indice(alcancado) + 1]
    assert [(h["de"], h["para"]) for h in historico] == list(zip(letras, letras[1:]))
    assert len(linhas) == len(historico) and all("Balança de Aferição" in linha for linha in linhas)
    assert "subiu de E para D" in linhas[0]
    assert not any("reavaliação" in h["motivo"] for h in historico)  # ninguém precisa pedir nada
    # Já no rank que cumpre: nada muda e não há linha.
    assert guilda.promover(novo, {}, agora=T0 + 2 * DIA) == (novo, [])


def test_promocao_automatica_nao_mexe_em_quem_nao_cumpre_nem_em_quem_nao_tem_rank():
    assert guilda.promover(_com_rank("E", nivel=1), {}, agora=T0) == (_com_rank("E", nivel=1), [])
    sem_rank = guilda.registrar_feitos({"nivel": 10}, _missoes("C", 3, chefes=2), T0)
    assert guilda.promover(sem_rank, {}, agora=T0)[1] == []
    assert guilda.estado(guilda.promover(sem_rank, {}, agora=T0)[0])["rank"] is None


def test_promocao_automatica_nao_desfaz_a_queda_sem_feito_novo():
    feitos = _missoes("D", 3) + [_contrato("derrota", i, "C", T0 + i + 1) for i in range(3)]
    sheet = _com_rank("C", nivel=8, feitos=feitos)
    assert guilda.avaliar(sheet, {})["rankAlcancado"] == "C"
    caiu, _ = guilda.aplicar_queda(sheet, {}, agora=T0 + 10)
    assert guilda.estado(caiu)["rank"] == "D"
    assert "sobe o rank sozinha" in guilda.estado(caiu)["motivo"]
    # Os feitos antigos ainda cumprem o C, mas a queda acabou de acontecer: sem feito novo, fica no D.
    assert not guilda.promocao_pendente(caiu, {}, agora=T0 + 20)
    assert guilda.promover(caiu, {}, agora=T0 + 20)[1] == []
    # Uma missão nova depois da queda: volta sozinho ao C.
    voltou = guilda.registrar_feitos(caiu, [{"tipo": "missao", "id": "m-nova", "rank": "D", "em": T0 + 30}], T0 + 30)
    voltou, linhas = guilda.promover(voltou, {}, agora=T0 + 30)
    assert guilda.estado(voltou)["rank"] == "C" and "subiu de D para C" in linhas[0]


def test_promocao_automatica_respeita_os_30_dias_do_s():
    feitos = _missoes("A", 3, chefes=2) + _missoes("B", 2, chefes=1) + _missoes("C", 2, chefes=1)
    sheet = _com_rank("A", nivel=20, feitos=[*feitos, {"tipo": "missao", "id": "m-nova", "rank": "A", "em": T0 - 5 * DIA}])
    sheet["guilda"]["historico"] = [{"de": "S", "para": "A", "em": T0 - 10 * DIA, "motivo": "caiu"}]
    assert guilda.promover(sheet, {}, agora=T0)[1] == []
    novo, linhas = guilda.promover(sheet, {}, agora=T0 + 21 * DIA)
    assert guilda.estado(novo)["rank"] == "S" and linhas


# --------------------------------------------------------------------------- cair


def test_tres_derrotas_seguidas_no_proprio_rank_derrubam_uma_letra():
    feitos = [_contrato("derrota", i, "C", T0 + i + 1) for i in range(3)]
    sheet = _com_rank("C", nivel=6, feitos=feitos)
    novo, linhas = guilda.aplicar_queda(sheet, {}, agora=T0 + 10)
    assert guilda.estado(novo)["rank"] == "D" and linhas
    h = guilda.estado(novo)["historico"][-1]
    assert (h["de"], h["para"]) == ("C", "D") and "derrotas seguidas" in h["motivo"] and len(h["feitos"]) == 3
    assert novo["nivel"] == 6 and len(guilda.estado(novo)["feitos"]) == 3  # nada apagado
    # A mesma sequência não derruba de novo.
    novo2, linhas2 = guilda.aplicar_queda(novo, {}, agora=T0 + 20)
    assert guilda.estado(novo2)["rank"] == "D" and not linhas2


def test_vitoria_no_meio_zera_a_sequencia():
    feitos = [_contrato("derrota", 0, "C", T0 + 1), _contrato("derrota", 1, "C", T0 + 2),
              _contrato("vitoria", 2, "C", T0 + 3), _contrato("derrota", 3, "C", T0 + 4)]
    sheet = _com_rank("C", feitos=feitos)
    assert guilda.gatilho_de_queda(sheet, T0 + 10) is None


def test_derrota_fora_de_contrato_ou_de_outro_rank_nao_conta():
    feitos = [_contrato("derrota", 0, "C", T0 + 1, contrato=False), _contrato("derrota", 1, "D", T0 + 2),
              _contrato("derrota", 2, "C", T0 + 3), _contrato("derrota", 3, "C", T0 + 4)]
    sheet = _com_rank("C", feitos=feitos)
    assert guilda.gatilho_de_queda(sheet, T0 + 10) is None


def test_tres_abandonos_entre_os_ultimos_dez():
    feitos = [_contrato("vitoria", i, "D", T0 + i + 1) for i in range(5)] + \
             [_contrato("abandono", i, "E", T0 + 10 + i) for i in range(3)]
    sheet = _com_rank("D", feitos=feitos)
    novo, _ = guilda.aplicar_queda(sheet, {}, agora=T0 + 50)
    assert guilda.estado(novo)["rank"] == "E"
    # Abandonos antigos, fora da janela dos últimos 10, não contam.
    velhos = [_contrato("abandono", i, "E", T0 + i + 1) for i in range(3)] + \
             [_contrato("vitoria", i, "D", T0 + 10 + i) for i in range(8)]
    assert guilda.gatilho_de_queda(_com_rank("D", feitos=velhos), T0 + 50) is None


def test_inatividade_derruba_menos_o_s_e_nunca_abaixo_de_e():
    sheet = _com_rank("B", feitos=_missoes("B", 1, em=T0))
    assert guilda.gatilho_de_queda(sheet, T0 + 59 * DIA) is None
    novo, _ = guilda.aplicar_queda(sheet, {}, agora=T0 + 60 * DIA)
    assert guilda.estado(novo)["rank"] == "C"
    # Depois da queda, o prazo recomeça.
    assert guilda.gatilho_de_queda(novo, T0 + 61 * DIA) is None
    assert guilda.gatilho_de_queda(_com_rank("S"), T0 + 400 * DIA) is None
    feitos = [_contrato("derrota", i, "E", T0 + i + 1) for i in range(3)]
    assert guilda.gatilho_de_queda(_com_rank("E", feitos=feitos), T0 + 400 * DIA) is None


def test_queda_recente_aparece_no_publico_e_bloqueia_o_s():
    sheet = _com_rank("A", nivel=20)
    sheet["guilda"]["historico"] = [{"de": "S", "para": "A", "em": T0, "motivo": "caiu"}]
    assert guilda.ultima_queda(sheet) == T0


# --------------------------------------------------------------------------- pela API


async def _cliente(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    token = (await client.post("/api/cadastro", json={"usuario": "trama_teste", "senha": "segredo"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    pid = (await client.post("/api/personagens", headers=h, json=FICHA)).json()["id"]
    return app, client, h, pid


def _mudar(app, pid, fn):
    with app.state.store.transaction() as db:
        user_id = db.execute("SELECT user_id FROM characters WHERE id = ?", (pid,)).fetchone()["user_id"]

    def mutate(sheet, _satchel):
        fn(sheet)
        return {"ok": True}

    app.state.store.mutate_character(user_id, pid, mutate)


@pytest.mark.asyncio
async def test_reavaliar_pela_api(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        r = await client.post(f"/api/personagens/{pid}/guilda/reavaliar", headers=h)
        assert r.status_code == 409 and r.json()["codigo"] == "sem_rank"

        def preparar(sheet):
            sheet["nivel"] = 3
            sheet["guilda"] = {"rank": "E", "ultimaAvaliacao": T0, "historico": [],
                               "feitos": [{"tipo": "missao", "id": f"m{i}", "rank": "E", "em": T0} for i in range(3)]}

        _mudar(app, pid, preparar)
        # Cartão 417: cumpriu o D, a volta à cidade já sobe o rank sozinho; ninguém precisa pedir.
        cidade = (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()
        assert cidade["guilda"]["rank"] == "D" and cidade["guilda"]["reavaliacaoDisponivel"] is False
        g = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        assert g["rank"] == "D" and [(x["de"], x["para"]) for x in g["historico"]] == [("E", "D")]
        assert g["linhas"] == []  # a subida já foi mostrada na cidade; não repete
        # O balcão continua respondendo, e diz o que falta para o C.
        r = (await client.post(f"/api/personagens/{pid}/guilda/reavaliar", headers=h)).json()
        assert r["mudou"] is False and r["rank"] == "D" and r["faltam"]
        assert any("Balança de Aferição" in linha for linha in r["linhas"])
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_guilda_sobe_sozinha_pela_api_com_as_linhas(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        def preparar(sheet):
            sheet["nivel"] = 3
            sheet["guilda"] = {"rank": "E", "ultimaAvaliacao": T0, "historico": [],
                               "feitos": [{"tipo": "missao", "id": f"m{i}", "rank": "E", "em": T0} for i in range(3)]}

        _mudar(app, pid, preparar)
        g = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        assert g["rank"] == "D" and g["reavaliacaoDisponivel"] is False
        assert any("subiu de E para D" in linha for linha in g["linhas"])
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_abandonar_tres_contratos_derruba_pela_api(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        _mudar(app, pid, lambda s: s.update({"guilda": {"rank": "D", "ultimaAvaliacao": 1, "historico": []}}))
        respostas = []
        for _ in range(3):
            saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": HORTO.id})).json()
            r = await client.post(f"/api/sagas/{saga['id']}/abandonar", headers=h, json={})
            assert r.status_code == 200, r.text
            respostas.append(r.json())
        assert any("caiu de D para E" in " ".join(x["linhas"]) for x in respostas)
        g = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        assert g["rank"] == "E" and g["historico"][-1]["de"] == "D"
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_missao_de_sempre_abandonada_nao_derruba(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        _mudar(app, pid, lambda s: s.update({"guilda": {"rank": "D", "ultimaAvaliacao": 1, "historico": []}}))
        for _ in range(3):
            saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "livro-do-sal"})).json()
            assert (await client.post(f"/api/sagas/{saga['id']}/abandonar", headers=h, json={})).status_code == 200
        g = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        assert g["rank"] == "D"
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_abandonar_pela_lista_descarta_a_corrida_sem_punicao(tmp_path):
    """Erick, 20/12: o Abandonar de Aventuras é faxina da lista. Três contratos largados por ali não derrubam o rank, a
    corrida some da lista e do progresso, a mochila volta para a ficha e dá para começar de novo."""
    app, client, h, pid = await _cliente(tmp_path)
    try:
        _mudar(app, pid, lambda s: s.update({"guilda": {"rank": "D", "ultimaAvaliacao": int(time.time()), "historico": []}}))
        antes = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        runas = (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()["runas"]
        for _ in range(3):
            saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": HORTO.id})).json()
            await client.post(f"/api/sagas/{saga['id']}/turnos", headers=h, json={"abertura": True})
            r = await client.post(f"/api/sagas/{saga['id']}/abandonar-da-lista", headers=h, json={})
            assert r.status_code == 200 and r.json() == {"ok": True}, r.text
            assert (await client.get("/api/sagas", headers=h)).json() == []
            progresso = (await client.get(f"/api/missoes/progresso?personagemId={pid}", headers=h)).json()
            assert progresso["missoes"] == {}
            mundo = (await client.get(f"/api/sagas/{saga['id']}", headers=h)).json()["mundo"]
            assert mundo["objetivoStatus"] == "abandonada" and mundo["vida"] == mundo["vidaMax"]
        depois = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        assert depois["rank"] == "D" and depois["historico"] == antes["historico"]
        assert (await client.get(f"/api/personagens/{pid}/cidade", headers=h)).json()["runas"] == runas
        with app.state.store.transaction() as db:
            ficha = db.execute("SELECT sheet_json FROM characters WHERE id = ?", (pid,)).fetchone()["sheet_json"]
        assert '"abandono"' not in ficha
    finally:
        await client.aclose()
        app.state.store.close()


@pytest.mark.asyncio
async def test_descartar_so_o_que_e_seu_e_nunca_a_concluida(tmp_path):
    app, client, h, pid = await _cliente(tmp_path)
    try:
        saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()
        outro = (await client.post("/api/cadastro", json={"usuario": "outra_conta", "senha": "segredo"})).json()["token"]
        alheia = await client.post(f"/api/sagas/{saga['id']}/abandonar-da-lista", headers={"Authorization": f"Bearer {outro}"}, json={})
        assert alheia.status_code == 404
        # A que já foi abandonada dentro da missão também sai da lista pelo mesmo botão.
        assert (await client.post(f"/api/sagas/{saga['id']}/abandonar", headers=h, json={})).status_code == 200
        assert (await client.get(f"/api/missoes/progresso?personagemId={pid}", headers=h)).json()["missoes"] == {}
        assert (await client.post(f"/api/sagas/{saga['id']}/abandonar-da-lista", headers=h, json={})).status_code == 200
        assert (await client.get("/api/sagas", headers=h)).json() == []
        feita = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()
        with app.state.store.transaction() as db:
            dono = db.execute("SELECT user_id FROM sagas WHERE id = ?", (feita["id"],)).fetchone()["user_id"]
        mundo = app.state.store.saga_memory(dono, feita["id"])["mundo"]
        mundo["objetivoStatus"] = "concluida"
        app.state.store.save_world(dono, feita["id"], mundo)
        assert (await client.post(f"/api/sagas/{feita['id']}/abandonar-da-lista", headers=h, json={})).status_code == 400
        assert len((await client.get("/api/sagas", headers=h)).json()) == 1
    finally:
        await client.aclose()
        app.state.store.close()


def test_feito_guarda_a_marca_de_contrato_e_a_vitoria_conta_por_aventura():
    sheet = guilda.registrar_feitos({}, [_contrato("vitoria", 1, "E", T0), _contrato("vitoria", 1, "E", T0 + 5),
                                         _contrato("vitoria", 2, "E", T0 + 6)], T0)
    vitorias = [f for f in guilda.estado(sheet)["feitos"] if f["tipo"] == "vitoria"]
    assert len(vitorias) == 2 and all(f["contrato"] for f in vitorias)
    assert guilda.avaliar(sheet, {})["pontos"]["feitos"] == 0  # vitória só zera a sequência; não soma pontos
