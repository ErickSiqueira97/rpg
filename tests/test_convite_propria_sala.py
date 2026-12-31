"""Cartão 147, parte 1 (decisão 1 do Erick, 24/12): quem abre a sala também recebe o convite da própria sala, no
bloco da sala (não no aviso flutuante), e entra pelo mesmo aceitar() dos convidados. Sem o anfitrião dentro, a
partida não começa; recusar o próprio convite fecha a sala, sem pausa; a sala aberta segue contando como a mesa dele."""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo_comum import SALA_INATIVA_SEGUNDOS

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
HISTORIA = "grupo-corvo-marinho"


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def jogo(tmp_path):
    clock = Clock()
    # Dois heróis por conta: o aceite pode trocar o herói guardado no convite.
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off", characters_free=2), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa", "teemo"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            fichas = [(await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title() + sufixo})).json()["id"]
                      for sufixo in ("", " Segundo")]
            p[nome] = {"h": h, "c": fichas[0], "outra": fichas[1]}
        yield client, p, clock, app
    app.state.store.close()


async def _post(client, p, quem, caminho, corpo=None):
    return await client.post(caminho, headers=p[quem]["h"], json=corpo or {})


async def _abrir(client, p, convidados=(), heroi="c"):
    r = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"][heroi],
                                                       "convidados": list(convidados)})
    assert r.status_code == 200, r.text
    return r.json()


def _eu(d):
    return next(j for j in d["jogadores"] if j["voce"])


def _pausas(app) -> int:
    return app.state.store._db.execute("SELECT COUNT(*) FROM grupo_pausas").fetchone()[0]


@pytest.mark.asyncio
async def test_sala_so_com_o_criador_mostra_o_proprio_convite(jogo):
    client, p, _clock, _app = jogo
    d = await _abrir(client, p, heroi="outra")
    assert d["estado"] == "lobby" and d["anfitriao"] is True and d["meuEstado"] == "convidado"
    eu = _eu(d)
    # O convite dele é a linha dele no saguão: o herói escolhido ao abrir fica guardado e o aceite o confirma.
    assert eu["estado"] == "convidado" and eu["anfitriao"] is True and eu["assento"] == 0
    assert eu["personagemId"] == p["rizzo"]["outra"] and eu["nome"] == "Rizzo Segundo"
    assert eu["pendente"] is False  # "Convite pendente" é como os outros veem quem ainda não abriu
    assert d["titulo"] and d["maxJogadores"] >= 2
    # Cartão 332: o anfitrião já tem o link da sala com o próprio convite aberto (o print do Erick ficava sem).
    assert d["link"]
    # A mesma informação na lista: a sala é dele (a tela de Aventuras leva ao saguão).
    [mesa] = (await client.get("/api/grupos", headers=p["rizzo"]["h"])).json()["mesas"]
    assert mesa["id"] == d["id"] and mesa["meuEstado"] == "convidado" and mesa["anfitriao"] is True
    # A sala própria conta para o herói escolhido ao abrir (cartões 153/156 + 147); o convite de outra pessoa, não.
    assert mesa["personagemId"] == p["rizzo"]["outra"]


@pytest.mark.asyncio
async def test_o_proprio_convite_nao_vai_ao_aviso_flutuante_nem_ao_contador(jogo):
    client, p, _clock, _app = jogo
    await _abrir(client, p)
    assert (await client.get("/api/grupos/convites-novos", headers=p["rizzo"]["h"])).json()["convites"] == []
    assert (await client.get("/api/amigos/avisos", headers=p["rizzo"]["h"])).json()["convites"] == 0


@pytest.mark.asyncio
async def test_aceitar_o_proprio_convite_pelo_fluxo_comum(jogo):
    client, p, _clock, _app = jogo
    d = await _abrir(client, p)
    # O passo comum do convidado: o mesmo /aceitar, e dá para trocar o herói na hora de entrar.
    r = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["rizzo"]["outra"]})
    assert r.status_code == 200, r.text
    dentro = r.json()
    assert dentro["meuEstado"] == "aceito" and _eu(dentro)["estado"] == "aceito"
    assert _eu(dentro)["personagemId"] == p["rizzo"]["outra"]
    # Aceito uma vez, não aceita de novo.
    de_novo = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["rizzo"]["c"]})
    assert de_novo.status_code == 409


@pytest.mark.asyncio
async def test_anfitriao_pendente_nao_comeca_a_partida(jogo):
    client, p, _clock, _app = jogo
    d = await _abrir(client, p, ["sasa", "teemo"])
    for nome in ("sasa", "teemo"):
        assert (await _post(client, p, nome, f"/api/grupos/{d['id']}/aceitar", {"personagemId": p[nome]["c"]})).status_code == 200
    # Dois prontos bastariam pelo mínimo, mas sem o anfitrião dentro a partida não começa.
    r = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/iniciar")
    assert r.status_code == 409 and r.json()["codigo"] == "anfitriao_fora"
    assert r.json()["mensagem"] == "Entre na mesa com o seu herói antes de começar a campanha."
    assert (await client.get(f"/api/grupos/{d['id']}", headers=p["rizzo"]["h"])).json()["estado"] == "lobby"
    assert (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["rizzo"]["c"]})).status_code == 200
    comecou = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/iniciar")
    assert comecou.status_code == 200, comecou.text
    assert comecou.json()["estado"] == "ativo" and [j["nome"] for j in comecou.json()["jogadores"]] == ["Rizzo", "Sasa", "Teemo"]


@pytest.mark.asyncio
async def test_recusar_o_proprio_convite_fecha_a_sala_sem_pausa(jogo):
    client, p, _clock, app = jogo
    d = await _abrir(client, p, ["sasa"])
    # "Agora não" é régua entre pessoas: o anfitrião não pausa a si mesmo.
    adiar = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/adiar")
    assert adiar.status_code == 409 and _pausas(app) == 0
    # Recusar o próprio convite é o "Fechar a sala" que já existe: a sala fecha para todos.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/sair")).status_code == 200
    fechada = (await client.get(f"/api/grupos/{d['id']}", headers=p["rizzo"]["h"])).json()
    assert fechada["estado"] == "cancelado" and fechada["fechamento"] == "anfitriao"
    assert _pausas(app) == 0
    # Sem pausa e sem mesa: ele abre outra na hora, e chama a mesma pessoa.
    outra = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": ["sasa"]})
    assert outra.status_code == 200, outra.text


@pytest.mark.asyncio
async def test_convidado_chamado_na_criacao_segue_o_fluxo_de_hoje(jogo):
    client, p, _clock, _app = jogo
    d = await _abrir(client, p, ["sasa"])
    sasa = next(j for j in d["jogadores"] if j["usuario"] == "sasa")
    assert sasa["estado"] == "convidado" and sasa["pendente"] is True and sasa["assento"] == 1
    visto = (await client.get(f"/api/grupos/{d['id']}", headers=p["sasa"]["h"])).json()
    assert visto["meuEstado"] == "convidado" and visto["anfitriao"] is False
    [mesa_sasa] = (await client.get("/api/grupos", headers=p["sasa"]["h"])).json()["mesas"]
    assert mesa_sasa["personagemId"] == ""
    aceitou = await _post(client, p, "sasa", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["sasa"]["c"]})
    assert aceitou.status_code == 200 and aceitou.json()["meuEstado"] == "aceito"
    # A Sasa entrou antes do anfitrião: ele segue com o próprio convite aberto.
    anfitriao = next(j for j in aceitou.json()["jogadores"] if j["usuario"] == "rizzo")
    assert anfitriao["estado"] == "convidado" and anfitriao["anfitriao"] is True


@pytest.mark.asyncio
async def test_sala_propria_pendente_conta_como_a_mesa_dele(jogo):
    client, p, _clock, _app = jogo
    d = await _abrir(client, p)
    # A régua de uma mesa por vez não muda: com a sala aberta, ele não abre outra nem aceita o convite de outra mesa.
    outra = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": []})
    assert outra.status_code == 409 and outra.json()["codigo"] == "mesas_abertas"
    assert "(esperando jogadores)" in outra.json()["mensagem"]
    sala_sasa = (await _post(client, p, "sasa", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["sasa"]["c"],
                                                                "convidados": ["rizzo"]})).json()
    entrar = await _post(client, p, "rizzo", f"/api/grupos/{sala_sasa['id']}/aceitar", {"personagemId": p["rizzo"]["c"]})
    assert entrar.status_code == 409 and entrar.json()["codigo"] == "mesas_abertas"
    # A própria sala nunca o bloqueia.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["rizzo"]["c"]})).status_code == 200


@pytest.mark.asyncio
async def test_anfitriao_olhando_a_sala_com_o_convite_aberto_a_mantem_aberta(jogo):
    client, p, clock, _app = jogo
    d = await _abrir(client, p)
    for _ in range(3):  # 75 min olhando o saguão, sem aceitar ainda
        clock.t += SALA_INATIVA_SEGUNDOS - 5 * 60
        visto = (await client.get(f"/api/grupos/{d['id']}", headers=p["rizzo"]["h"])).json()
        assert visto["estado"] == "lobby" and visto["meuEstado"] == "convidado"


def test_saguao_mostra_o_proprio_convite_e_comecar_espera_o_anfitriao():
    js = Path("static/grupo.js").read_text(encoding="utf-8")
    saguao = js.split("function saguao(d) {")[1].split("\n  }\n")[0]
    # O texto do convite vale para quem abriu a sala também, antes do texto do anfitrião.
    assert 'const convite = Boolean(eu && eu.estado === "convidado");' in saguao
    assert saguao.index('convite ? "Escolha o herói que vai levar para entrar na mesa."') < saguao.index("prontos. Comece quando")
    # O herói da criação vem escolhido; o aceite é o mesmo /aceitar. Cartão 384 (R52): o anfitrião não tem "Recusar"
    # na própria sala (fechar é o "Fechar a sala" de sempre); o convidado segue com o "Recusar", que sai da sala.
    assert "sel.value = eu.personagemId" in saguao and 'post("/aceitar", { personagemId: sel.value })' in saguao
    assert saguao.count('post("/aceitar"') == 1
    assert "if (d.anfitriao) meu.replaceChildren(rotulo, sel, entrar);" in saguao
    convidado = saguao.split("if (d.anfitriao) meu.replaceChildren(rotulo, sel, entrar);")[1].split("\n")[1]
    assert convidado.lstrip().startswith('else meu.replaceChildren(rotulo, sel, entrar, botao("Recusar"')
    assert 'post("/sair", {})' in convidado and saguao.count('botao("Recusar"') == 1
    assert "iniciar.disabled = convite ||" in saguao and "Entre na mesa com o seu herói para começar." in saguao
    # Na lista de Aventuras, a sala própria é "Ir para a sala", não "Convite de".
    assert 'const convidado = m.meuEstado === "convidado" && !m.anfitriao;' in js
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    assert 'const conviteDeOutro = (m) => m.meuEstado === "convidado" && !m.anfitriao;' in aventuras
    # O aviso flutuante não ganha o convite da própria sala.
    assert "anfitriao" not in Path("static/convite-mesa.js").read_text(encoding="utf-8")
