"""Guilda e rank, Fase 1: o motor do rank (conta, travas, teto, feitos e fichas antigas)."""

import httpx
import pytest

from app import guilda
from app.config import Settings
from app.factory import create_app
from app.sagas import CICATRIZ

from test_fase0_missao_farol import NarradorRoteirizado, dados_no_maximo  # noqa: F401 (fixture)

ATRIBUTOS_MEDIOS = {"forca": 14, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 8}
ATRIBUTOS_FORTES = {"forca": 20, "agilidade": 18, "vigor": 18, "percepcao": 16, "intelecto": 14, "essencia": 14}


def _ficha(nivel=1, **extra):
    return {"escala": "5e", "classeId": "espadachim", "nivel": nivel, "pericias": ["atletismo", "intimidacao"], **extra}


def _missoes(rank, n, prefixo="m"):
    return [{"tipo": "missao", "id": f"{prefixo}-{rank}-{i}", "rank": rank, "nome": f"Contrato {rank}{i}"} for i in range(n)]


def _chefes(rank, n):
    return [{"tipo": "chefe", "id": f"chefe-{rank}-{i}", "rank": rank, "nome": f"Chefe {rank}{i}"} for i in range(n)]


# --------------------------------------------------------------------------- escala e conta


def test_rank_da_missao_segue_as_faixas_de_nivel():
    assert [guilda.rank_por_nivel(n) for n in (1, 2, 3, 4, 5, 7, 8, 10, 11, 16, 17, 20)] == \
        ["E", "E", "D", "D", "C", "C", "B", "B", "A", "A", "S", "S"]
    assert guilda.RANKS == ("E", "D", "C", "B", "A", "S")


def test_heroi_novo_de_nivel_1_e_rank_E_e_sabe_o_que_falta():
    av = guilda.avaliar(_ficha(1), ATRIBUTOS_MEDIOS)
    assert av["pontos"]["nivel"] == 3
    assert av["pontos"]["ficha"] == {"atributos": 4, "pericias": 2, "tecnicas": 0, "total": 6}
    assert av["rankAlcancado"] == "E"
    assert av["proximo"]["rank"] == "D"
    assert "chegar ao nível 3" in av["proximo"]["faltam"]
    assert 'concluir 2 missões de rank E ou acima (as de "Só hoje" não contam)' in av["proximo"]["faltam"]


def test_a_conta_e_deterministica():
    ficha = guilda.registrar_feitos(_ficha(6), _missoes("D", 3) + _chefes("C", 1), agora=100)
    assert guilda.avaliar(ficha, ATRIBUTOS_MEDIOS) == guilda.avaliar(ficha, ATRIBUTOS_MEDIOS)


def test_nivel_trava_o_rank_mesmo_com_muitos_pontos():
    # Herói de nível 5 cheio de feitos: os pontos dariam B, o nível 5 trava em C.
    ficha = guilda.registrar_feitos(_ficha(5), _missoes("D", 6) + _missoes("C", 3) + _chefes("C", 3), agora=1)
    av = guilda.avaliar(ficha, ATRIBUTOS_FORTES)
    assert av["pontos"]["total"] >= guilda.FAIXAS["B"]
    assert av["rankAlcancado"] == "C"
    assert av["proximo"] == {"rank": "B", "faltam": ["chegar ao nível 8"]}


def test_feitos_obrigatorios_travam_mesmo_com_nivel_alto():
    # Nível 12 sem nenhum feito: o nível sozinho não passa de E (D pede 2 missões).
    av = guilda.avaliar(_ficha(12), ATRIBUTOS_FORTES)
    assert av["rankAlcancado"] == "E"


def test_A_so_depois_de_missoes_B_e_teto_B_na_prova():
    base = _missoes("D", 2) + _missoes("C", 2) + _chefes("C", 1)
    sem_b = guilda.registrar_feitos(_ficha(12), base, agora=1)
    assert guilda.avaliar(sem_b, ATRIBUTOS_FORTES)["rankAlcancado"] == "B"
    com_b = guilda.registrar_feitos(sem_b, _missoes("B", 2) + _chefes("B", 1), agora=2)
    assert guilda.avaliar(com_b, ATRIBUTOS_FORTES)["rankAlcancado"] == "A"
    # A Prova nunca entrega A, mesmo para quem já cumpre A.
    prova = guilda.rank_inicial(com_b, ATRIBUTOS_FORTES)
    assert prova["rankAlcancado"] == "B"
    assert prova["proximo"]["rank"] == "A"
    assert "reavaliação" in prova["proximo"]["faltam"][0]


def test_S_pede_missoes_A_e_um_chefe_A():
    feitos = (_missoes("D", 2) + _missoes("C", 2) + _chefes("C", 1) + _missoes("B", 2) + _chefes("B", 1)
              + _missoes("A", 2))
    ficha = guilda.registrar_feitos(_ficha(18), feitos, agora=1)
    av = guilda.avaliar(ficha, ATRIBUTOS_FORTES)
    assert av["rankAlcancado"] == "A"
    assert "vencer 1 chefe de rank A ou acima" in av["proximo"]["faltam"]
    ficha = guilda.registrar_feitos(ficha, _chefes("A", 1), agora=2)
    assert guilda.avaliar(ficha, ATRIBUTOS_FORTES)["rankAlcancado"] == "S"


def test_nao_existe_rank_fora_da_escala():
    ficha = _ficha(20, guilda={"rank": "SS"})
    assert guilda.estado(ficha)["rank"] is None
    feitos = guilda.registrar_feitos(_ficha(1), [{"tipo": "missao", "id": "x", "rank": "S+"}], agora=1)
    assert guilda.estado(feitos)["feitos"][0]["rank"] is None


# --------------------------------------------------------------------------- feitos


def test_feitos_contam_uma_vez_e_nao_mudam_o_rank():
    ficha = _ficha(3, guilda={"rank": "E"})
    uma = guilda.registrar_feitos(ficha, _missoes("E", 1), agora=10)
    duas = guilda.registrar_feitos(uma, _missoes("E", 1), agora=20)
    assert guilda.estado(duas)["feitos"] == guilda.estado(uma)["feitos"]
    assert len(guilda.estado(duas)["feitos"]) == 1
    assert guilda.estado(duas)["rank"] == "E"  # só a Prova ou a reavaliação mudam o rank
    assert "guilda" not in ficha or ficha["guilda"] == {"rank": "E"}  # não altera a ficha de entrada


def test_feitos_da_missao_so_contam_o_chefe_que_o_motor_confirmou():
    mundo = {"roteiroId": "farol-de-vespera", "objetivoStatus": "concluida",
             "inimigos": [{"id": "guardiao_farol", "nome": "Guardião do Farol de Véspera", "final": True, "vida": 0}],
             "marcosConclusao": [{"id": "guardiaoDerrotado", "tipo": "inimigo"}, {"id": "escolhaFinal", "tipo": "final"}],
             "progressoConclusao": {"guardiaoDerrotado": False, "escolhaFinal": "entregou"}}
    feitos = guilda.feitos_da_missao(mundo, rank="E", nome="O sinal do farol")
    assert [f["tipo"] for f in feitos] == ["missao"]
    mundo["progressoConclusao"]["guardiaoDerrotado"] = True
    assert [f["tipo"] for f in guilda.feitos_da_missao(mundo, rank="E")] == ["missao", "chefe"]
    mundo["inimigos"][0]["vida"] = 8  # superado de pé: convencido ou rendido
    assert [f["tipo"] for f in guilda.feitos_da_missao(mundo, rank="E")] == ["missao", "chefe", "semLuta"]
    assert [f["tipo"] for f in guilda.feitos_da_missao(mundo, rank="D", tipo_missao="saga")][:2] == ["missao", "ato"]


def test_feitos_antigos_vem_dos_atos_concluidos_e_das_aventuras():
    ficha = _ficha(5, campanhas={CICATRIZ.id: {"concluidos": [1, 2, 6]}})
    antigos = guilda.feitos_antigos(ficha)
    chefes = {f["id"]: f["rank"] for f in antigos if f["tipo"] == "chefe"}
    assert chefes == {"vigia_treze": "E", "desfiadora": "C"}  # o Ato 1 não tem inimigo final
    assert {f["id"] for f in antigos if f["tipo"] == "ato"} == {"cicatriz-ato-1", "cicatriz-ato-2", "cicatriz-ato-6"}
    aventura = {"roteiroId": "livro-do-sal", "mundo": {
        "objetivoStatus": "concluida", "inimigos": [{"id": "suspeito_sal", "nome": "Contrabandista de Sal", "final": True, "vida": 0}],
        "marcosConclusao": [{"id": "suspeitoVencido", "tipo": "inimigo"}], "progressoConclusao": {"suspeitoVencido": True}}}
    abandonada = {"roteiroId": "farol-de-vespera", "mundo": {"objetivoStatus": "abandonada"}}
    feitos = guilda.feitos_antigos({}, [aventura, abandonada])
    assert {(f["tipo"], f["id"]) for f in feitos} == {("missao", "livro-do-sal"), ("chefe", "suspeito_sal")}


def test_derrota_e_abandono_ficam_no_registro_sem_somar_pontos():
    ficha = guilda.registrar_feitos(_ficha(1), [{"tipo": "derrota", "id": "aventura-1", "rank": "E"},
                                                {"tipo": "abandono", "id": "aventura-2", "rank": "E"}], agora=1)
    assert len(guilda.estado(ficha)["feitos"]) == 2
    assert guilda.avaliar(ficha, ATRIBUTOS_MEDIOS)["pontos"]["feitos"] == 0


# --------------------------------------------------------------------------- gravação e texto


def test_aplicar_rank_grava_historico_data_e_motivo():
    ficha = guilda.registrar_feitos(_ficha(3), _missoes("E", 2), agora=1)
    av = guilda.rank_inicial(ficha, ATRIBUTOS_MEDIOS)
    texto = guilda.motivo(av)
    assert texto.startswith("A Balança de Aferição marcou rank")
    gravada = guilda.aplicar_rank(ficha, av, motivo_texto=texto, agora=500)
    estado = guilda.estado(gravada)
    assert estado["rank"] == av["rankAlcancado"]
    assert estado["ultimaAvaliacao"] == 500 and estado["motivo"] == texto
    assert estado["historico"] == [{"de": None, "para": av["rankAlcancado"], "em": 500, "motivo": texto,
                                    "pontos": av["pontos"]["total"]}]
    assert len(estado["feitos"]) == 2  # os feitos continuam


def test_motivo_em_linguagem_simples():
    ficha = guilda.registrar_feitos(_ficha(3), _missoes("E", 1) + [
        {"tipo": "missao", "id": "livro-do-sal", "rank": "E", "nome": "O livro-caixa do Mercado de Sal"},
        {"tipo": "chefe", "id": "suspeito_sal", "rank": "E", "nome": "Contrabandista de Sal"}], agora=1)
    av = guilda.avaliar(ficha, ATRIBUTOS_MEDIOS)
    texto = guilda.motivo(av, de="E")
    assert texto.startswith("Seu rank subiu de E para D")
    assert "O livro-caixa do Mercado de Sal" in texto and "venceu Contrabandista de Sal" in texto
    assert "Para C falta: chegar ao nível 5" in texto


def test_ficha_antiga_sem_guilda_continua_sem_rank():
    antiga = {"nivel": 2, "xp": 400, "classeId": "sombra", "pericias": ["furtividade"], "feitos": ["primeiro_rasgo"]}
    vista = guilda.publico(antiga, ATRIBUTOS_MEDIOS)
    assert vista["semRank"] is True and vista["rank"] is None and vista["historico"] == []
    assert vista["explicacao"].startswith("Se você fizesse a Prova agora")
    assert vista["reavaliacaoDisponivel"] is False
    assert antiga == {"nivel": 2, "xp": 400, "classeId": "sombra", "pericias": ["furtividade"], "feitos": ["primeiro_rasgo"]}
    # Ficha vazia ou quebrada também não derruba a conta.
    assert guilda.publico({}, {})["rankAlcancado"] == "E"
    assert guilda.publico({"guilda": "lixo", "nivel": "x"}, None)["semRank"] is True


def test_reavaliacao_disponivel_quando_a_ficha_ja_cumpre_o_proximo():
    ficha = guilda.registrar_feitos(_ficha(3, guilda={"rank": "E", "motivo": "Prova"}), _missoes("E", 2), agora=1)
    vista = guilda.publico(ficha, ATRIBUTOS_MEDIOS)
    assert vista["rank"] == "E" and vista["rankAlcancado"] == "D" and vista["reavaliacaoDisponivel"] is True
    assert vista["explicacao"] == "Prova"


# --------------------------------------------------------------------------- API

FICHA_API = {"nome": "Caju Valente", "origem": "Porto", "arquetipo": "Errante", "conceito": "jovem espadachim",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}


async def _conta(client, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


@pytest.mark.asyncio
async def test_api_heroi_novo_sem_rank_e_ficha_de_outro_da_404(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "rank_novo")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        r = await client.get(f"/api/personagens/{pid}/guilda", headers=h)
        assert r.status_code == 200
        corpo = r.json()
        assert corpo["guilda"] == "Guilda do Arremate"
        assert corpo["semRank"] is True and corpo["rank"] is None
        assert corpo["rankAlcancado"] == "E" and corpo["proximo"]["rank"] == "D"
        assert corpo["pontos"]["total"] == corpo["pontos"]["nivel"] + corpo["pontos"]["ficha"]["total"] + corpo["pontos"]["feitos"]
        outro = await _conta(client, "rank_outro")
        assert (await client.get(f"/api/personagens/{pid}/guilda", headers=outro)).status_code == 404
        client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
        assert (await client.get(f"/api/personagens/{pid}/guilda")).status_code == 401
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_abandonar_registra_abandono_sem_mudar_rank(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "rank_larga")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "livro-do-sal"})).json()["id"]
        await client.post(f"/api/sagas/{sid}/turnos", headers=h, json={"abertura": True})
        assert (await client.post(f"/api/sagas/{sid}/abandonar", headers=h, json={})).status_code == 200
        store = app.state.store
        sheet = store.get_character(store.user_by_username("rank_larga").id, pid).sheet
        estado = guilda.estado(sheet)
        assert estado["rank"] is None
        assert [(f["tipo"], f["id"], f["rank"]) for f in estado["feitos"]] == [("abandono", sid, "E")]
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_missao_concluida_vira_feito_e_conta_na_balanca(tmp_path, dados_no_maximo):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "rank_farol")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        antes = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        sid = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": "farol-de-vespera"})).json()["id"]
        url = f"/api/sagas/{sid}/turnos"
        await client.post(url, headers=h, json={"abertura": True})
        for texto in ("Falo com Maíra: o que há na caixa?",
                      "Subo a escadaria do farol e examino o símbolo riscado na porta.",
                      "Baixo a arma e proponho um acordo ao Guardião: mostro o símbolo da caixa.",
                      "Subo ao topo do farol.",
                      "Decido: deixo a caixa lacrada sob a guarda do Guardião, aqui no farol."):
            r = await client.post(url, headers=h, json={"texto": texto})
            assert r.status_code == 200, r.text
        assert r.json()["mundo"]["objetivoStatus"] == "concluida"
        depois = (await client.get(f"/api/personagens/{pid}/guilda", headers=h)).json()
        tipos = {(f["tipo"], f["id"]) for f in depois["feitos"]}
        assert ("missao", "farol-de-vespera") in tipos and ("chefe", "guardiao_farol") in tipos
        assert ("semLuta", "farol-de-vespera") in tipos  # o Guardião foi convencido, não derrubado
        assert depois["pontos"]["feitos"] == antes["pontos"]["feitos"] + 1 + 1 + 1
        assert depois["contagem"]["missoes"]["E"] == 1
        assert depois["semRank"] is True  # concluir missão não dá rank: só a Prova
        # O feito ficou gravado na ficha (não só calculado das aventuras).
        store = app.state.store
        sheet = store.get_character(store.user_by_username("rank_farol").id, pid).sheet
        assert ("missao", "farol-de-vespera") in {(f["tipo"], f["id"]) for f in guilda.estado(sheet)["feitos"]}
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_campanha_em_grupo_vencida_vira_feito_de_cada_heroi(tmp_path):
    from test_grande_contencao import Clock, _comecar, gravar, mundo, rodada
    from test_grande_contencao import SHEET as FICHA_GRUPO

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**FICHA_GRUPO, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"], "uid": app.state.store.user_by_token(token).id}
        gid, _m = await _comecar(client, p)
        w, dados, _a = mundo(app, gid)
        app.state.store._db.execute("UPDATE grupos SET ato = 2 WHERE id = ?", (gid,))
        w.update(objetivoStatus="concluida", recompensaElegivel=True)
        gravar(app, gid, w, dados)
        fim = await rodada(client, p, gid)
        assert fim["resultado"] == "vitoria"
        for nome in ("rizzo", "sasa", "teemo"):
            sheet = app.state.store.get_character(p[nome]["uid"], p[nome]["c"]).sheet
            estado = guilda.estado(sheet)
            assert [(f["tipo"], f["id"], f["rank"]) for f in estado["feitos"]] == [("missao", "grupo-contencao-3", "D")]
            assert estado["rank"] is None
    app.state.store.close()


@pytest.mark.asyncio
async def test_api_respec_nao_apaga_rank_nem_feitos(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        h = await _conta(client, "rank_respec")
        pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
        store = app.state.store
        personagem = store.get_character(store.user_by_username("rank_respec").id, pid)
        bloco = {"rank": "D", "motivo": "Prova", "ultimaAvaliacao": 5, "historico": [{"de": None, "para": "D"}],
                 "feitos": [{"tipo": "missao", "id": "livro-do-sal", "rank": "E", "nome": "", "em": 1}]}
        personagem.sheet = {**(personagem.sheet or {}), "guilda": bloco, "respecGratis": True}
        store.update_character_sheet(personagem)
        r = await client.post(f"/api/personagens/{pid}/respec", headers=h, json=FICHA_API)
        assert r.status_code == 200, r.text
        assert store.get_character(personagem.user_id, pid).sheet["guilda"] == bloco
    app.state.store.close()


def test_falta_de_missao_avisa_que_rotina_nao_conta():
    # Achado jogando em 30/12: o herói fez uma missão "Só hoje" (rotina) e o rank D seguia pedindo
    # "concluir 1 missão de rank E", como se a dele tivesse sumido. Rotina não conta, e a frase agora diz.
    from app.guilda import faltas

    uma = [{"tipo": "missao", "id": "farol", "rank": "E"}]
    linhas = faltas("D", nivel=3, pontos=999, feitos=uma)
    assert linhas == ['concluir 1 missão de rank E ou acima (as de "Só hoje" não contam)']
    assert faltas("D", nivel=3, pontos=999, feitos=[*uma, {"tipo": "missao", "id": "outra", "rank": "E"}]) == []
