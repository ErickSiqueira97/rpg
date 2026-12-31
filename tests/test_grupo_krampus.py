"""A mesa do Krampus (evento Grimdale, batida 2): docs/fases/fase-grimdale-krampus-mesa.md e o puzzle fechado em
docs/fases/puzzle-grimdale-krampus.md, com o adendo do Erick de 21/12 22:06 (o bait da vida).

Cada regra do puzzle tem o seu teste: o bait (barra desce, restaura no zero, desliga para sempre depois do puzzle),
os elos que quebram só pelo desfazer deles, as pistas com mais de um caminho, os elos da mesa e os sinos, a conta da
couraça, a Caçada (níveis 1 a 3 e a levada), a fúria pela balança, o Saco e a conclusão só na escolha final. E a
mesa de verdade: o contexto do narrador com as diretivas de terror e a sala de 8 cheia pelo link.
"""

from __future__ import annotations

import copy
import json

import httpx
import pytest

from app import mesa_couraca as mc
from app.config import Settings
from app.engine.npcs import _alvo, _fold, liberar_pista, preparar_atores
from app.factory import create_app
from app.grupo_historias import HISTORIAS, historias_publicas
from app.grupo_krampus import COURACA, ID, KRAMPUS, ROTEIRO
from app.items import ITEMS
from app.story import markers_satisfied
from tests import test_grupo_c5 as c5

ATO = KRAMPUS.atos[0]
NOMES = {"u1": "Ana", "u2": "Bia", "u3": "Caio"}


def _mundo(locais=("vila", "vila", "circulo")) -> dict:
    chefe = {"id": "krampus", "nome": "o Krampus", "final": True, "vida": 110, "vidaMax": 110, "ca": 19, "danoMod": 7,
             "ativo": False, "frente": "circulo"}
    herois = {uid: {"vida": 120, "vidaMax": 120, "local": local} for uid, local in zip(NOMES, locais)}
    mundo = {"roteiroId": ID, "inimigos": [chefe], "progressoConclusao": {k: False for k, _r, _t in ROTEIRO.markers},
             "grupo": {"herois": herois, "ordem": list(NOMES), "frentes": [list(f) for f in ATO.frentes], "n": 3},
             "pistas": [], "marcosConclusao": [{"id": k, "rotulo": r, "tipo": t} for k, r, t in ROTEIRO.markers]}
    preparar_atores(mundo, ROTEIRO.atores)
    return mundo


def _chefe(mundo):
    return next(i for i in mundo["inimigos"] if i.get("final"))


def _descobrir(mundo, ator_id, pistas=None):
    ator = next(a for a in mundo["segredos"]["atores"] if a["id"] == ator_id)
    for pista in pistas or [p["id"] for p in ator["pistas"]][:2]:
        liberar_pista(mundo, ator_id, pista)
    return ator


def _acao(mundo, dados, uid, texto, intent=None, resultado=None, rodada=1):
    rolagem = {"tipo": "teste", "resultado": resultado} if resultado else None
    return mc.apos_acao(mundo, dados, ATO, uid, NOMES, texto, intent or {"tipo": "pericia"}, {"rolagem": rolagem}, rodada)


# --------------------------------------------------------------------------- registro


def test_campanha_registrada_no_padrao_das_mesas_de_topo(monkeypatch):
    monkeypatch.setattr(c5, "NOVAS", {ID: ("A", 15, 1, "sino_da_noite_longa", "o Krampus", 110)})
    c5.test_campanha_registrada_com_noites_frentes_objetivos_e_pinturas(ID)
    c5.test_recompensa_so_de_historia_e_nomes_sem_mar(ID)
    assert HISTORIAS[ID] is KRAMPUS and (KRAMPUS.minimo, KRAMPUS.maximo) == (2, 8)
    assert [f for f, _n in ATO.frentes] == ["vila", "encosta", "circulo"] and ATO.final_frente == "circulo"
    assert KRAMPUS.selo_mesa == {"nome": "Quem Ouviu os Sinos", "tipo": "titulo"}  # exclusivo: título, nunca poder
    assert ITEMS["sino_da_noite_longa"]["mecanica"] == {}


def test_cada_elo_da_vila_tem_tres_caminhos_e_os_nomes_sao_nossos():
    atores = {a["id"]: a for a in ROTEIRO.atores}
    for elo in COURACA["elos"]:
        ator = atores[elo["ator"]]
        assert {p["metodo"] for p in ator["pistas"]} == {"conversar", "investigar", "arredores"}
        assert ator["pistasParaIdentificar"] == 2 and all(int(p.get("peso", 1)) == 1 for p in ator["pistas"])
        assert ator["revelacao"].startswith("O " + elo["nome"])
    assert len(COURACA["elos"]) == 5 and sum(1 for e in COURACA["elos"] if e.get("central")) == 1
    assert len(COURACA["elosMesa"]) == 3 and COURACA["tetoElosMesa"] == 2


# --------------------------------------------------------------------------- o bait da vida (adendo de 22:06)


def test_dano_parcial_desce_a_barra_de_verdade():
    mundo, dados = _mundo(), {}
    _chefe(mundo)["vida"] = 41
    assert mc.guardar(mundo, COURACA, mc.estado(dados), "u3", "Caio") == []
    assert _chefe(mundo)["vida"] == 41


def test_vida_no_zero_restaura_cheia_duas_vezes_seguidas_com_sinal_e_a_corrente_revida():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    for vez in (1, 2):
        _chefe(mundo)["vida"] = 0
        linhas = mc.guardar(mundo, COURACA, est, "u3", "Caio")
        assert _chefe(mundo)["vida"] == 110 and _chefe(mundo)["ativo"] is True
        assert any("devia cair, e não cai" in linha for linha in linhas)
        assert est["restauracoes"] == vez
    heroi = mundo["grupo"]["herois"]["u3"]
    assert heroi["vida"] == 120 - 2 * 24  # revide de 20% da vida máxima em quem deu o golpe
    assert est["cacada"]["ticks"] == 6  # cada restauração pelo golpe sobe a Caçada um nível inteiro (3 rodadas)


def test_rendicao_convencimento_e_marco_do_chefe_sao_desfeitos_antes_do_puzzle():
    mundo, dados = _mundo(), {}
    chefe = _chefe(mundo)
    chefe.update(vida=0, ativo=False, rendido=True)
    mundo["progressoConclusao"]["krampusSuperado"] = True
    mundo["objetivoStatus"] = "concluida"
    mc.depois_do_patch(mundo, dados, ATO, NOMES)
    assert chefe["vida"] == 110 and not chefe.get("rendido") and chefe["ativo"]
    assert not mundo["progressoConclusao"].get("krampusSuperado") and mundo["objetivoStatus"] == "ativa"
    chefe.update(superado=True, convencido=True)
    mc.depois_do_patch(mundo, dados, ATO, NOMES)
    assert not chefe.get("superado") and not chefe.get("convencido")


def test_depois_do_puzzle_a_restauracao_desliga_para_sempre():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    est["quebrados"] = ["sino", "pao", "porteira"]
    est["sinos"] = 4  # limiar = max(3, 5 − 2) = 3
    assert mc.conferir_queda(mundo, COURACA, est)
    assert est["caida"] and mundo["progressoConclusao"]["couracaRompida"] is True
    # Retomada da mesa: os dados voltam do banco e nada rearma.
    dados = json.loads(json.dumps(dados))
    est = mc.estado(dados)
    _chefe(mundo)["vida"] = 0
    assert mc.guardar(mundo, COURACA, est, "u3", "Caio") == []
    for _ in range(4):  # Caçada, fúria e Saco rodando depois do puzzle
        mc.apos_rodada(mundo, dados, ATO, NOMES, 9)
        mc.depois_do_patch(mundo, dados, ATO, NOMES)
        _acao(mundo, dados, "u3", "ataco o Krampus com tudo", {"tipo": "ataque"})
    assert _chefe(mundo)["vida"] == 0 and mc.estado(dados)["caida"] is True


# --------------------------------------------------------------------------- elos da vila e as pistas


def test_pistas_com_tres_caminhos_dois_quaisquer_revelam_o_elo():
    for par in (("vergonha", "pagina"), ("vergonha", "sem_badalo"), ("pagina", "sem_badalo")):
        mundo = _mundo()
        ator = _descobrir(mundo, "elo_sino", par)
        assert ator["revelado"] and any("Elo do Sino Calado" in p for p in [ator["revelacao"]])
    mundo = _mundo()
    assert not _descobrir(mundo, "elo_sino", ("vergonha",))["revelado"]  # um caminho só ainda é lenda


def test_a_acao_cai_no_elo_certo_pelas_chaves_mesmo_com_cinco_atores_na_frente():
    mundo = _mundo()
    mundo["local"] = "vila"
    casos = {"examino o livro da capela": "elo_sino", "procuro no registro de batismo": "elo_nome",
             "subo no moinho e olho o celeiro": "elo_pao", "leio o livro do pedagio": "elo_porteira",
             "vou ao posto da palicada": "elo_vigilia", "converso com a viuva do sineiro": "elo_sino"}
    for texto, esperado in casos.items():
        assert _alvo(mundo, _fold(texto))["id"] == esperado, texto


def test_elo_so_quebra_pelo_desfazer_dele_descoberto_e_na_frente_certa():
    mundo, dados = _mundo(), {}
    texto = "Pego o badalo no baú e devolvo o badalo ao sino da capela, e toco."
    _acao(mundo, dados, "u1", texto)
    assert mc.estado(dados)["quebrados"] == []  # sem descobrir o ato, desfazer não vale
    _descobrir(mundo, "elo_sino")
    _acao(mundo, dados, "u3", texto)  # Caio está no Círculo: o sino é na vila
    _acao(mundo, dados, "u1", texto, resultado="falha")  # teste falhado não quebra
    _acao(mundo, dados, "u1", "Abro o celeiro e reparto o pão na praça.")  # o desfazer de OUTRO elo
    _acao(mundo, dados, "u1", "Vou até a torre do sino.")  # só andar
    assert mc.estado(dados)["quebrados"] == []
    linhas = _acao(mundo, dados, "u1", texto, resultado="sucesso")
    assert mc.estado(dados)["quebrados"] == ["sino"] and any("Sino Calado se parte" in linha for linha in linhas)
    _acao(mundo, dados, "u1", texto)
    assert mc.estado(dados)["quebrados"] == ["sino"]  # uma vez só


def test_bater_no_krampus_nunca_quebra_elo():
    mundo, dados = _mundo(), {}
    for _ in range(5):
        _chefe(mundo)["vida"] = 0
        _acao(mundo, dados, "u3", "ataco o Krampus", {"tipo": "ataque"})
    est = mc.estado(dados)
    assert total_quebrados(est) == 0 and not est["caida"]


def total_quebrados(est):
    return mc.total_quebrados(est)


# --------------------------------------------------------------------------- o Julgamento (elos da mesa e sinos)


def test_ato_egoista_forja_elo_da_mesa_ate_o_teto_e_o_desfazer_quebra():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    _acao(mundo, dados, "u1", "Saqueio a casa vazia dos levados.")
    _acao(mundo, dados, "u2", "Digo que ele vai falar ou eu quebro a mão dele",
          {"tipo": "pericia", "pericia": "intimidacao"})
    _acao(mundo, dados, "u1", "Recuso abrigo à viúva e fecho a porta.")  # o terceiro passa do teto
    assert est["mesa"] == ["saque", "ameaca"]
    assert mc.limiar(COURACA, est) == 7
    _acao(mundo, dados, "u1", "Devolvo tudo o que saqueamos à casa.")
    assert est["mesaQuebrados"] == ["saque"] and est["mesa"] == ["saque", "ameaca"]
    assert mc.balanca(est) == -2  # o ato aconteceu: a balança lembra


def test_consertar_nao_forja_e_ato_generoso_toca_sino():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    _acao(mundo, dados, "u1", "Devolvo o que roubaram à viúva.")  # quem conserta não rouba
    assert est["mesa"] == []
    _acao(mundo, dados, "u1", "Ajudo a mãe a procurar a criança na neve.")
    _acao(mundo, dados, "u2", "Protejo os moradores na capela.", resultado="falha")  # falhou: sem sino
    _acao(mundo, dados, "u2", "Ataco o correntado para proteger a vila", {"tipo": "ataque"})  # luta não é sino
    assert est["sinos"] == 1


def test_conta_da_couraca_segue_a_formula_com_o_minimo_de_tres():
    est = mc.estado({})
    assert mc.limiar(COURACA, est) == 5
    est["sinos"] = 4
    assert mc.limiar(COURACA, est) == 3
    est["sinos"] = 30
    assert mc.limiar(COURACA, est) == 3  # generosidade alivia, nunca pula o puzzle
    est.update(sinos=0, mesa=["saque", "porta"])
    assert mc.limiar(COURACA, est) == 7  # egoísmo aumenta o trabalho
    est["mesaQuebrados"] = ["saque", "porta"]
    est["quebrados"] = ["sino", "pao", "porteira", "nome"]
    mundo = _mundo()
    assert mc.conferir_queda(mundo, COURACA, est) == []  # 6 de 7
    est["quebrados"].append("vigilia")
    assert mc.conferir_queda(mundo, COURACA, est) and est["caida"]


@pytest.mark.parametrize("sinos, mesa, furia, dano, invoca", [(2, [], "contida", 5, False), (0, ["saque"], "total", 9, True)])
def test_furia_pela_balanca(sinos, mesa, furia, dano, invoca):
    mundo = _mundo()
    est = mc.estado({})
    est.update(sinos=sinos, mesa=list(mesa), mesaQuebrados=list(mesa), quebrados=["sino", "pao", "porteira", "nome", "vigilia"])
    linhas = mc.conferir_queda(mundo, COURACA, est)
    assert est["furia"] == furia and _chefe(mundo)["danoMod"] == dano and bool(_chefe(mundo).get("invocador")) is invoca
    assert any(("contida" if furia == "contida" else "inteira") in linha for linha in linhas)


# --------------------------------------------------------------------------- a Caçada e a levada


def test_cacada_sobe_sem_progresso_e_entrega_pista_no_2_e_a_levada_no_3():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    linhas = []
    for rodada in range(1, 4):
        linhas += mc.apos_rodada(mundo, dados, ATO, NOMES, rodada)
    assert est["cacada"]["nivel"] == 1 and est["emboscadas"] == 1
    emboscada = mundo["inimigos"][-1]
    assert emboscada["id"] == "correntado_cacada_1" and emboscada["ativo"] and emboscada["frente"] == "vila"
    for rodada in range(4, 7):
        linhas += mc.apos_rodada(mundo, dados, ATO, NOMES, rodada)
    assert est["cacada"]["nivel"] == 2
    sino = next(a for a in mundo["segredos"]["atores"] if a["id"] == "elo_sino")
    assert next(p for p in sino["pistas"] if p["id"] == "vergonha")["revelada"]  # o NPC em fuga trouxe a pista
    assert any("Dona Celeste" in linha for linha in linhas) and not est["levada"]
    for rodada in range(7, 10):
        linhas += mc.apos_rodada(mundo, dados, ATO, NOMES, rodada)
    nome = next(a for a in mundo["segredos"]["atores"] if a["id"] == "elo_nome")
    assert est["levada"] and est["levadaRodada"] == 9 and nome["revelado"]
    assert mundo["progressoConclusao"]["levadaTestemunhada"] is True
    assert "CENA DE PALCO NESTA RODADA: A LEVADA" in mc.contexto(ATO, dados, NOMES, 9)


def test_elo_quebrado_segura_a_cacada_e_a_levada_vem_no_segundo_elo():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    _descobrir(mundo, "elo_sino")
    _descobrir(mundo, "elo_pao")
    for rodada in (1, 2):
        _acao(mundo, dados, "u1", "Devolvo o badalo ao sino e toco." if rodada == 1 else "Abro o celeiro e reparto o pão.",
              rodada=rodada)
        mc.apos_rodada(mundo, dados, ATO, NOMES, rodada)
    assert est["cacada"]["ticks"] == 0  # rodadas com elo quebrado não sobem a Caçada
    assert est["levada"] and est["levadaRodada"] == 2 and mundo["progressoConclusao"]["levadaTestemunhada"]
    antes = copy.deepcopy(est)
    mc.levada(mundo, COURACA, est, 5)
    assert est == antes  # a levada acontece uma vez só


def test_marcos_do_motor_nao_aceitam_o_narrador_antes_da_hora():
    mundo, dados = _mundo(), {}
    mundo["progressoConclusao"].update(couracaRompida=True, levadaTestemunhada=True)
    mc.depois_do_patch(mundo, dados, ATO, NOMES)
    assert not mundo["progressoConclusao"].get("couracaRompida") and not mundo["progressoConclusao"].get("levadaTestemunhada")


# --------------------------------------------------------------------------- o Saco e a conclusão


def test_caido_vai_para_o_saco_vivo_e_volta_pelo_resgate_no_circulo():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    ana = mundo["grupo"]["herois"]["u1"]
    ana.update(vida=0, morto=True, morte={"falhas": 3})
    linhas = mc.recolher_ao_saco(mundo, est, NOMES)
    assert est["saco"] == ["u1"] and "morto" not in ana and "morte" not in ana and "Saco" in linhas[0]
    ana["vida"] = 30  # cura de fora não tira ninguém do Saco
    mc.recolher_ao_saco(mundo, est, NOMES)
    assert ana["vida"] == 0
    _acao(mundo, dados, "u2", "Rasgo o saco e tiro a Ana")  # Bia está na vila: o Saco está no Círculo
    assert est["saco"] == ["u1"]
    _acao(mundo, dados, "u3", "Rasgo o saco e tiro a Ana de lá", resultado="falha")
    assert est["saco"] == ["u1"]
    linhas = _acao(mundo, dados, "u3", "Rasgo o saco e tiro a Ana de lá")
    assert est["saco"] == [] and ana["vida"] == 30 and any("sai do Saco" in linha for linha in linhas)


def test_levados_so_saem_do_saco_depois_da_couraca():
    mundo, dados = _mundo(), {}
    est = mc.estado(dados)
    _acao(mundo, dados, "u3", "Abro o saco e liberto as crianças levadas")
    assert not est["levadosLivres"]
    est.update(quebrados=["sino", "pao", "porteira", "nome", "vigilia"])
    mc.conferir_queda(mundo, COURACA, est)
    _acao(mundo, dados, "u3", "Abro o saco e liberto as crianças levadas")
    assert est["levadosLivres"]


def test_mesa_inteira_no_saco_e_captura_e_conclusao_so_na_escolha_final():
    assert "capturado" in KRAMPUS.derrota and "morr" not in KRAMPUS.derrota.replace("Ninguém morreu", "")
    assert [t for _k, _r, t in ROTEIRO.markers][-1] == "final"
    mundo = _mundo()
    progresso = {"levadaTestemunhada": True, "couracaRompida": True, "krampusSuperado": True}
    assert not markers_satisfied(mundo, progresso)
    assert markers_satisfied(mundo, {**progresso, "destinoDoKrampus": "mandamos o Krampus de volta à serra"})


# --------------------------------------------------------------------------- a mesa de verdade

NOMES_8 = ("ana", "bia", "caio", "duda", "edu", "fabi", "gil", "hana")


@pytest.fixture
async def mesa8(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=c5.Clock())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        players = {}
        for name in NOMES_8:
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            ch = (await client.post("/api/personagens", headers=headers, json={**c5.SHEET, "nome": name.title()})).json()
            uid = app.state.store.user_by_token(token).id
            ficha = app.state.store.get_character(uid, ch["id"])
            ficha.sheet = {**(ficha.sheet or {}), "nivel": 15, "guilda": {**((ficha.sheet or {}).get("guilda") or {}), "rank": "A"}}
            app.state.store.update_character_sheet(ficha)
            players[name] = {"h": headers, "c": ch["id"], "uid": uid}
        yield client, players, app
    app.state.store.close()


@pytest.mark.asyncio
async def test_sala_do_krampus_enche_os_8_assentos_pelo_link_e_o_chefe_escala(mesa8):
    client, p, app = mesa8
    sala = (await client.post("/api/grupos", headers=p["ana"]["h"], json={
        "historiaId": ID, "personagemId": p["ana"]["c"], "convidados": []})).json()
    gid = sala["id"]
    # Cartão 147: quem abre a sala entra pelo próprio convite, como os convidados; o link é de quem está pronto
    # (parte 2), então vem na resposta do aceite.
    link = (await client.post(f"/api/grupos/{gid}/aceitar", headers=p["ana"]["h"], json={"personagemId": p["ana"]["c"]})).json()["link"]
    assert link
    for nome in NOMES_8[1:]:
        entrou = await client.post("/api/salas/entrar", headers=p[nome]["h"], json={"token": link})
        assert entrou.status_code == 200, entrou.text
        assert entrou.json()["meuEstado"] == "aceito"
    vista = (await client.get(f"/api/grupos/{gid}", headers=p["ana"]["h"])).json()
    assert [j["estado"] for j in vista["jogadores"]] == ["aceito"] * 8
    m = (await client.post(f"/api/grupos/{gid}/iniciar", headers=p["ana"]["h"])).json()
    assert m["estado"] == "ativo" and len(m["jogadores"]) == 8
    w, dados, _ato = c5._mundo(app, gid)
    chefe = next(i for i in w["inimigos"] if i.get("final"))
    assert w["grupo"]["n"] == 8 and chefe["vidaMax"] == round(110 * 6.4) and chefe["ca"] == 21
    assert mc.estado(dados)["caida"] is False  # a abertura já montou o estado da corrente


@pytest.mark.asyncio
async def test_rodada_real_restaura_o_krampus_e_o_narrador_recebe_o_terror(mesa8, monkeypatch):
    client, p, app = mesa8
    from app.grupo_narracao import NarracaoDaMesa

    pedidos: list[str] = []
    original = NarracaoDaMesa._cena_da_rodada

    async def capturar(self, rota, narracao, *args, **kw):
        pedidos.append(narracao[1]["content"])
        return await original(self, rota, narracao, *args, **kw)

    monkeypatch.setattr(NarracaoDaMesa, "_cena_da_rodada", capturar)
    gid, _m = await c5._comecar(client, p, ID, list(NOMES_8[:2]))
    abertura = pedidos[0]
    for diretiva in ("BÍBLIA DO MESTRE", "O SOM VEM ANTES DA IMAGEM", "INTEIRO só no Círculo de Correntes",
                     "NUNCA violência gráfica contra criança", "O GRITO É O CENTRO", "GANCHOS DE DADO NO TEMA",
                     "FECHAMENTO DO ATO", "A CORRENTE DO KRAMPUS", "ele NÃO PODE CAIR"):
        assert diretiva in abertura, diretiva
    assert "Não mostre o Krampus" in abertura  # a abertura do roteiro: som antes da imagem, sem o Krampus
    # O golpe que zeraria o Krampus antes do puzzle: o servidor o põe de pé de novo.
    w, _d, _a = c5._mundo(app, gid)
    for heroi in w["grupo"]["herois"].values():
        heroi["local"] = "circulo"
    next(i for i in w["inimigos"] if i.get("final"))["vida"] = 0
    c5._gravar(app, gid, w)
    fim = await c5._rodada(client, p, gid, list(NOMES_8[:2]), texto="Observo o círculo de correntes")
    w, dados, _a = c5._mundo(app, gid)
    chefe = next(i for i in w["inimigos"] if i.get("final"))
    assert chefe["vida"] == chefe["vidaMax"] and w.get("objetivoStatus") != "concluida"
    assert any("devia cair, e não cai" in m["texto"] for m in fim["mensagens"])
    assert "A CORRENTE DO KRAMPUS" in pedidos[-1] and "devia cair, e não cai" in pedidos[-1]


def test_historias_publicas_marcam_a_mesa_com_es():
    publica = next(h for h in historias_publicas() if h["id"] == ID)
    assert publica["sigla"] == "ES" and publica["rankMinimo"] == "A"
    # A pintura mostra o Krampus inteiro: o cartão usa a gravura da vila (tests/test_krampus_sem_spoiler.py, 23/12).
    assert "imagem" not in publica["banner"] and "sino" in publica["banner"]["motivos"]
    assert "imagem" not in publica["listaAtos"][0]["banner"]
    assert all(h.get("sigla") is None for h in historias_publicas() if h["id"] != ID)


# --------------------------------------------------------------------------- o mapa pintado e o evento


def test_mapa_pintado_da_mesa_com_nevoa_e_os_lugares_das_frentes():
    from app.mapas import _dados, mapa_da_missao, ponto_atual, validar_mapas

    previa = mapa_da_missao(ID)
    assert previa["fundo"].startswith("/static/img/mapas/grupo-krampus-vau.svg?v=") and previa["nevoa"] is not None
    objetivos = [n for n in previa["nos"] if n["tipo"] == "objetivo"]
    assert [n["id"] for n in objetivos] == [f"obj-{k}" for k, _r, _t in ROTEIRO.markers]
    assert all(0 < n["x"] < previa["coord"]["largura"] and 0 < n["y"] < previa["coord"]["altura"] for n in previa["nos"])
    # A frente do herói é um lugar do mapa: a vila é a entrada; a encosta e o círculo, os pontos deles.
    assert ponto_atual(ID, {"roteiroId": ID, "local": "vila"})["id"] == "entrada"
    assert ponto_atual(ID, {"roteiroId": ID, "local": "encosta"})["id"] == "obj-levadaTestemunhada"
    assert ponto_atual(ID, {"roteiroId": ID, "local": "circulo"})["id"].startswith("obj-")
    # As outras campanhas seguem com o mapa montado dos marcos (a ponte só lê arquivo que existe).
    assert _dados("missao-grupo-corvo-marinho")["entrada"]["titulo"] == "Chegada do grupo"
    assert not [e for e in validar_mapas() if "krampus" in e]
    from pathlib import Path

    for nome in ("grupo-krampus-vau.svg", "grupo-krampus-vau-revelado.svg"):
        svg = Path(__file__).resolve().parents[1] / "static" / "img" / "mapas" / nome
        assert svg.stat().st_size < 600_000 and "data:image/webp;base64," in svg.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- o mapa repintado: a troca na revelação

SEM_ELE = "/static/img/mapas/grupo-krampus-vau.svg?v="
COM_ELE = "/static/img/mapas/grupo-krampus-vau-revelado.svg?v="


def test_mapa_repintado_na_proporcao_da_arte_sem_corte_nem_distorcao():
    # As duas artes aprovadas (22/12) são 1671×941. Em vez de cortar a vila ou a Pedra do Sino (recorte para 10:7) ou
    # inventar borda (preenchimento), o espaço lógico da carta acompanha a arte: 1000×563, e o invólucro guarda a arte
    # inteira em 1600×901 — a mesma proporção, sem esticar.
    import base64
    import io
    import re
    from pathlib import Path

    from PIL import Image

    from app.mapas import _dados

    dados = _dados(f"missao-{ID}")
    assert dados["coord"] == {"largura": 1000, "altura": 563} and dados["nevoa"]["raio"] == 95
    raiz = Path(__file__).resolve().parents[1]
    for url in (dados["fundo"], dados["revelacao"]["fundo"]):
        texto = (raiz / url.split("?")[0].lstrip("/")).read_text(encoding="utf-8")
        webp = Image.open(io.BytesIO(base64.b64decode(re.search(r"base64,([A-Za-z0-9+/\n=]+)", texto).group(1))))
        assert webp.size == (1600, 901) and 'width="1600" height="901"' in texto
        assert abs(webp.width / webp.height - 1671 / 941) < 0.002  # a proporção da arte original: nada esticado
    # As paradas ficam sobre os lugares da arte: a vila no canto inferior esquerdo, a Pedra no superior direito, e o
    # Círculo é o centro do anel, onde a clareira da revelação se abre.
    pos = {o["marco"]: (o["x"], o["y"]) for o in dados["objetivos"]}
    assert (dados["entrada"]["x"], dados["entrada"]["y"]) == (215, 389)
    assert pos == {"levadaTestemunhada": (539, 248), "couracaRompida": (664, 215), "krampusSuperado": (757, 142),
                   "destinoDoKrampus": (889, 66)}
    clareira = dados["revelacao"]["clareira"]
    assert (clareira["x"], clareira["y"]) == pos["krampusSuperado"] and clareira["raio"] > dados["nevoa"]["raio"]


def test_fundo_inicial_e_sem_ele_e_a_arte_revelada_nao_sai_antes_do_marco():
    from app.mapas import mapa_da_missao

    previa = mapa_da_missao(ID)
    assert previa["fundo"].startswith(SEM_ELE)
    assert "revelado" not in json.dumps(previa) and "revelacao" not in json.dumps(previa)
    assert "clareiras" not in (previa["nevoa"] or {})
    # Na mesa, até o clímax: os marcos anteriores cumpridos não trocam o fundo.
    mundo = _mundo()
    mundo["progressoConclusao"].update(levadaTestemunhada=True, couracaRompida=True)
    mapa = mapa_da_missao(ID, mundo)
    assert mapa["fundo"].startswith(SEM_ELE) and "clareiras" not in (mapa["nevoa"] or {})
    # Marco pulado não é o Krampus aparecendo: segue sem ele.
    from app.desfecho import CONTORNADO

    mundo["progressoConclusao"]["krampusSuperado"] = CONTORNADO
    assert mapa_da_missao(ID, mundo)["fundo"].startswith(SEM_ELE)


def test_krampus_superado_troca_o_fundo_e_abre_a_nevoa_no_circulo():
    from app.mapas import mapa_da_missao

    mundo = _mundo()
    mundo["progressoConclusao"]["krampusSuperado"] = True
    mapa = mapa_da_missao(ID, mundo)
    assert mapa["fundo"].startswith(COM_ELE)
    circulo = next(n for n in mapa["nos"] if n["id"] == "obj-krampusSuperado")
    assert circulo["icone"] != "nevoa" and circulo["estado"] == "concluido"
    # Ainda há ponto sob a névoa (a orla, nunca visitada): o véu existe e a clareira da revelação vai junto.
    assert mapa["nevoa"] is not None
    assert mapa["nevoa"]["clareiras"] == [{"x": circulo["x"], "y": circulo["y"], "raio": 150}]
    # Persiste: vem do progressoConclusao do mundo salvo. Recarregar (o mesmo mundo de novo, ou ida e volta em JSON,
    # como no save) dá o mesmo fundo; a prévia da aventura em andamento (progresso sem mundo) também.
    recarregado = json.loads(json.dumps(mundo))
    assert mapa_da_missao(ID, recarregado)["fundo"] == mapa["fundo"]
    assert mapa_da_missao(ID, progresso={"krampusSuperado": True})["fundo"].startswith(COM_ELE)
    # Com tudo explorado não há véu: a figura já está à vista, sem clareira a abrir.
    mundo["progressoConclusao"].update({k: True for k, _r, _t in ROTEIRO.markers})
    tudo = mapa_da_missao(ID, mundo)
    assert tudo["fundo"].startswith(COM_ELE) and tudo["nevoa"] is None


def test_evento_aceita_a_campanha_em_grupo_e_a_chamada_segue_na_missao_solo():
    from app import eventos

    cfg = Settings(eventos="grimdale-natal")
    natal = 1_798_210_800  # 25/12/2026 ao meio-dia, em Brasília
    no_ar = eventos.no_ar(cfg, natal)
    assert no_ar and no_ar[0]["missoes"] == ["longa-geada-de-vau-das-candeias", ID]
    assert eventos.do_topo(cfg, natal)["missaoId"] == "longa-geada-de-vau-das-candeias"
    assert eventos.sigla_da_missao(ID) == "ES"
    # O evento continua exigindo missão que existe: id inventado não entra.
    assert eventos._missoes_no_catalogo({"missoes": ["grupo-que-nao-existe", ID]}) == [ID]


def test_cartao_da_campanha_em_aventuras_leva_a_sigla():
    from pathlib import Path

    js = (Path(__file__).resolve().parents[1] / "static" / "aventuras.js").read_text(encoding="utf-8")
    campanha = js[js.index("function daCampanha"):js.index("function conteudos")]
    assert "sigla: c.sigla || null" in campanha


@pytest.mark.asyncio
@pytest.mark.parametrize("historia", sorted(HISTORIAS))
async def test_campanha_solo_sem_saguao(mesa8, historia):
    client, p, app = mesa8
    ficha = app.state.store.get_character(p["ana"]["uid"], p["ana"]["c"])
    ficha.sheet["guilda"]["rank"] = "S"
    app.state.store.update_character_sheet(ficha)
    h = p["ana"]["h"]
    resposta = await client.post("/api/grupos", headers=h, json={
        "historiaId": historia, "personagemId": p["ana"]["c"], "solo": True})
    assert resposta.status_code == 200, resposta.text
    mesa = resposta.json()
    assert mesa["estado"] == "ativo" and mesa["solo"] and mesa["sozinhoDecidido"]
    assert len(mesa["jogadores"]) == 1
    url = "/api/grupos/" + mesa["id"]
    rodada = await client.post(url + "/acao", headers=h, json={"texto": "Examino a praça.", "pronto": True})
    assert rodada.json()["rodada"] == 2, rodada.text
    assert (await client.get(url, headers=h)).json()["solo"]
