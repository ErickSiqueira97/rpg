"""As 5 rotinas jogadas até a recompensa (relato do Bambu, 23/12: nenhuma pagou).

Pela API, com um narrador roteirizado que se comporta como um modelo de verdade: conta a chegada no lugar do botão do
mapa (manda o "local" que o botão cita), pede o teste que a ação pede e marca o passo que a ação cumpre. O jogador só
usa o que a tela dá: os botões do mapa e as saídas da decisão final. No fim, a missão concluída e paga (XP e Runas).

O defeito era o mapa da rotina: os 3 objetivos tinham como lugar a região inteira ("Arredores de Véspera"), que o
motor nunca trata como ponto do mapa. O herói ficava no Balcão da Guilda o contrato inteiro, e o que depende do lugar
(o marco do ponto, a pista de rastro do marco, o ator do lugar) nunca valia.
"""

import json
import re

import httpx
import pytest

from app import llm_fake
from app import rotina as R
from app.config import Settings
from app.factory import create_app
from app.llm_respostas import Piece
from app.mapas import destino_declarado, mapa_da_missao, ponto_do_local
from test_guilda_rank import FICHA_API, _conta
from tests.test_fase0_missao_farol import dados_no_maximo  # noqa: F401 (fixture: a luta não depende da sorte)

# Um contrato de cada molde, rank E (o do herói novo), em lugares diferentes.
RIDS = {
    "praga": "rotina-praga-vespera-e",
    "escolta": "rotina-escolta-metronomo-e",
    "achado": "rotina-achado-aquarela-e",
    "recado": "rotina-recado-cinzario-e",
    "caca": "rotina-caca-vespera-e-lobo_cinzento",
}

# A ação que cumpre o passo narrativo de cada molde, como o jogador escreveria no lugar certo.
PASSO_NARRATIVO = {
    "praga": ["Investigo os rastros e os sinais da praga no chão."],
    "achado": ["Investigo o chão e as marcas largadas em volta.", "Sigo o guardião de longe, sem ser visto."],
    "recado": ["Investigo os papéis do lugar atrás de notícias do destinatário."],
    "caca": ["Investigo os rastros da criatura no chão."],
}

_PERICIA = (
    (r"\b(investigo|examino|leio o terreno)\b", ("intelecto", "investigacao")),
    (r"\bpergunto\b", ("essencia", "persuasao")),
    (r"\bsigo\b.*\bsem ser vist", ("agilidade", "furtividade")),
    (r"\bataco\b", None),
)


def _acao(messages) -> str:
    ultima = messages[-1].get("content") or ""
    achadas = re.findall(r"<acao_do_jogador[^>]*>(.*?)</acao_do_jogador>", ultima, re.S)
    if achadas:
        return achadas[-1]
    return ultima.rsplit("AÇÃO", 1)[-1] if "AÇÃO" in ultima else ultima


def _local_do_botao(acao: str) -> str:
    """O narrador conta a chegada ao lugar que o botão do mapa cita ("Sigo para X para ..." / "Volto para X.")."""
    achado = re.search(r"\b(?:Sigo|Volto) para (.+?)(?: para [a-zà-ú].*)?\.\s*$", acao.strip())
    return achado.group(1) if achado else ""


class Narrador:
    """O narrador de um contrato: o roteiro (marcos) e o mundo da vez (para marcar o passo aberto)."""

    def __init__(self):
        self.mundo: dict = {}

    def decidir(self, acao: str) -> tuple[dict, dict]:
        estado = {"beat": "A cena avança.", "quando": "depois"}
        local = _local_do_botao(acao)
        if local:
            estado["local"] = local
        teste = {"tipo": "nenhum", "atributo": "", "pericia": "", "dificuldade": "facil", "vantagem": "nenhuma"}
        intencao = "nenhum"
        for padrao, pericia in _PERICIA:
            if re.search(padrao, acao.lower()):
                if pericia is None:
                    return json.loads(llm_fake.fake_intent([{"content": acao}])), estado
                teste = {"tipo": "pericia", "atributo": pericia[0], "pericia": pericia[1], "dificuldade": "facil",
                         "vantagem": "nenhuma"}
                intencao = "investigar"
                # Um modelo de verdade marca o passo aberto quando o teste da ação passa; o motor decide se vale.
                aberto = next((m for m in (self.mundo.get("marcosConclusao") or [])
                               if m.get("tipo") == "narrativo" and not (self.mundo.get("progressoConclusao") or {}).get(m["id"])),
                              None)
                if aberto:
                    estado["marcos"] = {aberto["id"]: True}
                break
        return ({"intencao": intencao, "teste": teste, "riscos": {"falha": "nenhum", "condicao_na_falha": None},
                 "ganchos": {"sucesso": "a cena avança", "falha": "a cena complica"}}, estado)


@pytest.fixture
async def jogo(tmp_path, monkeypatch):
    narrador = Narrador()

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        decisao, estado = narrador.decidir(_acao(messages))
        if expect == "json":
            if '"narrativa":{"cena"' in (messages[0].get("content") or ""):
                com_teste = decisao["teste"]["tipo"] != "nenhum"
                decisao["narrativa"] = {"cena": "" if com_teste else "A cena avança.",
                                        "sucesso": "A cena avança." if com_teste else "",
                                        "falha": "A cena avança." if com_teste else ""}
                decisao["estado"] = estado
            yield Piece(text=json.dumps(decisao, ensure_ascii=False), model="fake")
            return
        yield Piece(text=f"<narrativa>\nA cena avança.\n</narrativa>\n<estado>\n{json.dumps(estado, ensure_ascii=False)}\n"
                         f"</estado>", model="fake")

    from app.engine import acao_testes

    monkeypatch.setattr(llm_fake.FakeGateway, "stream", stream)
    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: ([18], 18, "normal"))
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client, app, narrador, monkeypatch
    app.state.store.close()


def _botao(mundo: dict, marco: str) -> str:
    no = next(n for n in mundo["mapa"]["nos"] if n["id"] == "obj-" + marco)
    assert (no.get("acao") or {}).get("texto"), no
    return no["acao"]["texto"]


@pytest.mark.parametrize(("molde", "rota"), [
    *((m, None) for m in RIDS if m != "escolta"),
    ("escolta", "curta"), ("escolta", "longa"),
])
async def test_rotina_jogada_ate_o_fim_conclui_e_paga(jogo, molde, rota, dados_no_maximo):  # noqa: F811
    client, app, narrador, monkeypatch = jogo
    rid = RIDS[molde]
    script = R.ROTINAS[rid]
    narrativo, inimigo, final = (m[0] for m in script.markers)
    monkeypatch.setattr(R, "oferta_do_dia", lambda *_a, **_k: [script])
    store = app.state.store
    h = await _conta(client, f"bambu_{molde}")
    pid = (await client.post("/api/personagens", headers=h, json=FICHA_API)).json()["id"]
    uid = store.user_by_username(f"bambu_{molde}").id
    r = await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": rid})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    runas_antes = store.wallet_balance("personagem", pid, "runas", 2_000_000_000)

    async def turno(corpo):
        narrador.mundo = store.saga_memory(uid, sid)["mundo"]
        resp = await client.post(f"/api/sagas/{sid}/turnos", headers=h, json=corpo)
        assert resp.status_code == 200, resp.text
        narrador.mundo = store.saga_memory(uid, sid)["mundo"]
        return resp.json()["mundo"]

    mundo = await turno({"abertura": True})

    # 1. O botão do 1º objetivo leva o herói ao lugar dele (não fica no Balcão da Guilda).
    mundo = await turno({"texto": _botao(mundo, narrativo)})
    assert ponto_do_local(rid, mundo["local"])["id"] == "obj-" + narrativo, mundo["local"]
    if rota:
        # Chegar não decide a rota. Só o botão escolhido credita o marco, sem investigar depois.
        assert not mundo["progressoConclusao"][narrativo]
        opcao = next(o for o in mundo["escolhaAberta"]["opcoes"] if o["id"] == rota)
        mundo = await turno({"texto": opcao["texto"]})
        assert [e["id"] for e in narrador.mundo["escolhasFeitas"] if e["tipo"] == "consequente"] == [rota]
        assert narrador.mundo["progressoConclusao"][narrativo] is True
        assert mundo.get("runasDaEscolha", 0) == (5 if rota == "curta" else 0)
        assert not mundo.get("escolhaAberta")
        assert not mundo["progressoConclusao"][inimigo] and not mundo["progressoConclusao"][final]
    else:
        for acao in PASSO_NARRATIVO[molde]:
            if mundo["progressoConclusao"][narrativo]:
                break
            mundo = await turno({"texto": acao})
    # O passo narrativo fecha pela ação certa no lugar certo: cumprido, não "pulado" pelo chefe.
    assert mundo["progressoConclusao"][narrativo] is True, (mundo["local"], mundo["progressoConclusao"])

    # 2. O botão do 2º objetivo, e a luta até o fim.
    mundo = await turno({"texto": _botao(mundo, inimigo)})
    assert ponto_do_local(rid, mundo["local"])["id"] == "obj-" + inimigo, mundo["local"]
    chefe = next(e for e in mundo["inimigos"] if e.get("final"))
    # O que se prova aqui é o desfecho, não o equilíbrio da luta: o chefe chega com 1 PV (o golpe ainda é do motor).
    salvo = store.saga_memory(uid, sid)["mundo"]
    for e in salvo["inimigos"]:
        if e.get("final"):
            e["vida"] = 1
    store.save_world(uid, sid, salvo)
    for _ in range(10):
        if mundo["progressoConclusao"][inimigo]:
            break
        mundo = await turno({"texto": f"Ataco {chefe['nome']} com a espada."})
    assert mundo["progressoConclusao"][inimigo], mundo["progressoConclusao"]

    if rota:
        assert not mundo["progressoConclusao"][final]

    # 3. O botão do fim leva ao lugar da decisão e apresenta as saídas; a escolha da tela conclui e paga.
    mundo = await turno({"texto": _botao(mundo, final)})
    assert ponto_do_local(rid, mundo["local"])["id"] == "obj-" + final, mundo["local"]
    assert mundo["objetivoStatus"] == "ativa"
    opcoes = mundo["decisaoFinal"]["opcoes"]
    mundo = await turno({"texto": opcoes[0]["texto"]})
    assert mundo["objetivoStatus"] == "concluida", mundo["progressoConclusao"]
    if rota:
        ordem = narrador.mundo["marcosOrdem"]
        assert len(ordem) == 3 and all(m["estado"] == "cumprido" for m in ordem)
        assert ordem[0]["id"] == narrativo and ordem[0]["como"] == "escolha feita"
        assert {m["id"] for m in ordem} == {narrativo, inimigo, final}
        diario = mundo["marcosConclusao"]
        assert len(diario) == 3 and all(mundo["progressoConclusao"][m["id"]] for m in diario)
        assert store.wallet_balance("personagem", pid, "runas", 2_000_000_000) - runas_antes == (30 if rota == "curta" else 25)
    assert mundo.get("xpPago") is True and mundo["xpGanho"] > 0
    assert store.wallet_balance("personagem", pid, "runas", 2_000_000_000) > runas_antes


# --------------------------------------------------------------------------- o mapa da rotina, sem rede


@pytest.mark.parametrize("rid", [s.id for s in R.ROTINAS.values() if s.id.endswith("-e") or "-e-" in s.id])
def test_cada_objetivo_da_rotina_e_um_lugar_proprio(rid):
    """Os 3 objetivos têm lugar próprio, diferente da região e da entrada, e "vou até <lugar>" leva a cada um."""
    mapa = R.mapa(rid)
    lugares = [o["subtitulo"] for o in mapa["objetivos"]]
    assert len(set(lugares)) == 3 and mapa["lugar"] not in lugares, lugares
    for obj in mapa["objetivos"]:
        assert ponto_do_local(rid, obj["subtitulo"])["id"] == "obj-" + obj["marco"], obj
        mundo = {"roteiroId": rid, "local": "Balcão da Guilda"}
        assert (destino_declarado(mundo, f"Vou até {obj['subtitulo']}.") or {}).get("id") == "obj-" + obj["marco"], obj
    # O nome da região sozinho não leva a nenhum objetivo (continua sendo a entrada).
    assert destino_declarado({"roteiroId": rid, "local": "Balcão da Guilda"}, f"Volto para {mapa['lugar']}.") is None
    assert mapa_da_missao(rid) is not None


@pytest.mark.parametrize("rid", [RIDS["praga"], RIDS["caca"]])
def test_pista_de_rastro_vale_no_ponto_real_do_mapa(monkeypatch, rid):
    """Sem trocar ponto_do_local por um falso (como fazia o teste da caçada): no lugar do 1º objetivo, o olho bom lê o
    rastro; no Balcão da Guilda, não."""
    from types import SimpleNamespace

    from app import caca

    monkeypatch.setattr(caca, "percepcao_passiva", lambda *_a: 30)
    heroi = SimpleNamespace(sheet={"nivel": 1})
    primeiro = R.mapa(rid)["objetivos"][0]["subtitulo"]
    longe = {"roteiroId": rid, "local": "Balcão da Guilda", "vida": 10, "progressoConclusao": {}}
    assert caca.depois_da_acao(heroi, longe, "olho em volta", None) == []
    perto = {"roteiroId": rid, "local": primeiro, "vida": 10, "progressoConclusao": {}}
    linhas = caca.depois_da_acao(heroi, perto, "olho em volta", None)
    assert len(linhas) == 1 and linhas[0].startswith("🐾 Você percebe um sinal:"), linhas


# --------------------------------------------------------------------------- a escolha final, sem rede


def _no_desfecho(rid: str) -> dict:
    """Tudo cumprido menos a decisão, e o herói chegou ao lugar dela pelo botão do mapa (o desfecho abre)."""
    from tests.test_conclusao_escolha_final import _botao_do_final, _mundo, _turno

    roteiro = R.ROTINAS[rid]
    world = _mundo(roteiro)
    final = next(m[0] for m in roteiro.markers if m[2] == "final")
    return _turno(world, _botao_do_final(roteiro, world, final))


def test_saidas_da_cacada_sao_o_destino_do_covil():
    """A Caçada ficou fora de OPCOES_POR_ROTULO: os chips saíam da cena do confronto ("Enfrentar", "Atrair para uma
    armadilha"), não do covil. Agora são as saídas da própria cena do covil."""
    from app import desfecho

    tela = desfecho.publico(_no_desfecho(RIDS["caca"]))
    assert [o["rotulo"] for o in tela["opcoes"]] == ["Queimar o covil", "Selar a entrada do covil",
                                                     "Deixar o covil como está e avisar a Guilda"]


# A escolha dita com as palavras da cena ou do chip, sem o "Decido:" do chip.
DECISOES_LIVRES = [
    (RIDS["praga"], "Queimo o ninho."),
    (RIDS["praga"], "Levo os ovos para a Guilda estudar."),
    (RIDS["praga"], "Levo um ovo de prova à Guilda."),
    (RIDS["escolta"], "Entrego a carga ao destinatário."),
    (RIDS["escolta"], "Abro a carga."),
    (RIDS["achado"], "Devolvo o relicário à família."),
    (RIDS["achado"], "Fico com o relicário."),
    (RIDS["recado"], "Entrego o recado lacrado ao destinatário."),
    (RIDS["recado"], "Leio o recado antes de entregar."),
    (RIDS["recado"], "Leio o recado antes."),
    (RIDS["caca"], "Queimo o covil."),
    (RIDS["caca"], "Selo a entrada do covil."),
    (RIDS["caca"], "Deixo o covil como está e aviso a Guilda."),
]


@pytest.mark.parametrize("rid,texto", DECISOES_LIVRES)
def test_escolha_final_dita_com_palavras_proprias_conclui(rid, texto):
    from tests.test_conclusao_escolha_final import _turno

    decidiu = _turno(_no_desfecho(rid), texto)
    assert decidiu["objetivoStatus"] == "concluida" and decidiu["recompensaElegivel"] is True, texto


@pytest.mark.parametrize("molde", list(RIDS))
@pytest.mark.parametrize("texto", ["Olho em volta antes de decidir.", "Preciso decidir o que fazer.",
                                   "Leio as marcas na parede.", "Deixo a mochila no chão e descanso."])
def test_no_desfecho_o_que_nao_e_escolha_nao_conclui(molde, texto):
    from tests.test_conclusao_escolha_final import _turno

    assert _turno(_no_desfecho(RIDS[molde]), texto)["objetivoStatus"] == "ativa"
