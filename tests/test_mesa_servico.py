"""Mesa de dados, fase 2: o servidor diz quais dados rolaram e prende a rolagem ao ponto da saga."""

import hashlib
import json
import random
import sys
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.dados import montar_pedido
from app.engine.rng import registrar_dados, roll_d20, roller, state_seed, turn_key
from app.engine.world import consumable_effect
from app.factory import create_app
from app.llm import FakeGateway, NarratorUnavailable, Piece

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_api import SHEET  # noqa: E402
from test_combate_habilidades import _hero, _resolve, _skill_intent, _world  # noqa: E402


# ------------------------------------------------------------------ motor
def test_registrar_nao_muda_a_sequencia_sorteada():
    for seed in ("a", "s|teste", "duelo|3|1|ataque|2"):
        digest = hashlib.sha256(seed.encode()).digest()
        puro = random.Random(int.from_bytes(digest[:8], "big"))
        lados = (20, 6, 8, 10, 12, 4) * 40
        esperado = [puro.randint(1, n) for n in lados]
        with registrar_dados() as registro:
            g = roller(seed)
            obtido = [g.randint(1, n) for n in lados]
        assert obtido == esperado
        assert [r["valor"] for r in registro] == esperado
        assert all(r["origem"] == seed for r in registro)
    # Fora do bloco nada é anotado.
    roll_d20(roller("x"), False, False)


def test_semente_do_estado_ignora_o_texto():
    assert state_seed("saga", 4) == state_seed("saga", 4)
    assert state_seed("saga", 4) != state_seed("saga", 6)
    assert turn_key("saga", 4, "ataco") != turn_key("saga", 4, "ataco o lobo")


def test_teste_pede_um_d20_e_o_resumo_soma_certo():
    hero = _hero("espadachim")
    res = _resolve(hero, {"vida": 40, "vidaMax": 40}, "Procuro rastros.", _skill_intent(dificuldade="medio", falha="nenhuma"), seed="t1")
    mesa = res["mesa"]
    assert [g["rotulo"] for g in mesa["grupos"]] == ["Teste de Percepção"]
    dados = mesa["grupos"][0]["dados"]
    assert [d["tipo"] for d in dados] == ["d20"]
    assert [d["valor"] for d in dados] == res["rolagem"]["dados"]
    resumo = mesa["resumo"]
    assert resumo["natural"] + sum(m["valor"] for m in resumo["modificadores"]) == resumo["total"]
    assert resumo["cd"] == res["rolagem"]["cd"] and resumo["alvo"] == "CD"
    assert resumo["resultado"] == res["rolagem"]["resultado"]


def test_acao_sem_rolagem_nao_abre_a_mesa():
    res = _resolve(_hero(), {"vida": 40, "vidaMax": 40}, "Olho o céu.", _skill_intent(intencao="nenhuma", tipo="nenhum"))
    assert res["mesa"] is None


def test_ataque_separa_ataque_dano_e_inimigo():
    hero = _hero("espadachim")
    for seed in ("a1", "a2", "a3", "a4", "a5", "a6"):
        res = _resolve(hero, _world(), "Ataco o lobo.", _skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio"), seed=seed)
        grupos = res["mesa"]["grupos"]
        assert grupos[0]["rotulo"] == "Seu ataque" and grupos[0]["quem"] == "jogador"
        assert [d["valor"] for d in grupos[0]["dados"]] == res["rolagem"]["dados"]
        acertou = res["rolagem"]["resultado"] == "sucesso"
        assert any(g["rotulo"] == "Seu dano" for g in grupos) == acertou
        # O ataque do inimigo leva o nome dele e nunca o rótulo do jogador.
        do_inimigo = [g for g in grupos if g["quem"] == "inimigo"]
        assert all(g["rotulo"] in {"Ataque de Lobo", "Dano de Lobo"} for g in do_inimigo)
        assert not any(g["rotulo"] == "Ataque inimigo" for g in grupos)
        # Cada valor é um dado possível daquele tipo.
        for g in grupos:
            for d in g["dados"]:
                assert 1 <= d["valor"] <= int(d["tipo"][1:])


def test_dano_do_inimigo_mostra_a_conta_inteira():
    hero = _hero("espadachim")
    vistos = 0
    for seed in [f"d{i}" for i in range(40)]:
        world = _world()
        world["inimigos"][0].update({"dado": 6, "danoMod": 2, "tipoDano": "contundente"})
        res = _resolve(hero, world, "Ataco o lobo.", _skill_intent(intencao="ataque", tipo="ataque", dificuldade="medio"), seed=seed)
        for g in res["mesa"]["grupos"]:
            if g["rotulo"] != "Dano de Lobo":
                continue
            soma = sum(d["valor"] for d in g["dados"])
            valores = " e ".join(str(d["valor"]) for d in g["dados"])
            rotulo = "dado" if len(g["dados"]) == 1 else "dados"
            assert g["conta"] == f"{len(g['dados'])}d6+2 = {soma + 2} contundente ({rotulo}: {valores})"
            # É o mesmo número que a linha do motor aplicou.
            assert any(f"· {soma + 2} contundente" in linha for linha in res["linhas"])
            vistos += 1
    assert vistos


def test_rotulos_dos_cartoes_dizem_de_quem_e_o_dado():
    registro = [
        {"origem": "s|ataque", "lados": 20, "valor": 15},
        {"origem": "s|ataque", "lados": 8, "valor": 5},
        {"origem": "s|inimigos|0", "lados": 0, "nota": {"nome": "Bandido"}},
        {"origem": "s|inimigos|0", "lados": 20, "valor": 9},
        {"origem": "s|inimigos|0", "lados": 6, "valor": 1},
        {"origem": "s|inimigos|0", "lados": 0, "nota": {"nome": "Bandido", "dano": {"mod": 2, "bruto": 3, "final": 3, "tipo": "contundente"}}},
        {"origem": "s|inimigos|reacao|0", "lados": 0, "nota": {"nome": "Riposta"}},
        {"origem": "s|inimigos|reacao|0", "lados": 20, "valor": 12},
        {"origem": "s|inimigos|sair|0", "lados": 0, "nota": {"nome": "Bandido"}},
        {"origem": "s|inimigos|sair|0", "lados": 20, "valor": 4},
        {"origem": "s|oportunidade|0", "lados": 0, "nota": {"nome": "Lobo"}},
        {"origem": "s|oportunidade|0", "lados": 20, "valor": 11},
        {"origem": "s|teste", "lados": 20, "valor": 7},
    ]
    pedido = montar_pedido(registro, "s", {"tipo": "pericia", "rotulo": "Atletismo"})
    rotulos = [(g["rotulo"], g["quem"]) for g in pedido["grupos"]]
    assert rotulos == [
        ("Seu ataque", "jogador"), ("Seu dano", "jogador"),
        ("Ataque de Bandido", "inimigo"), ("Dano de Bandido", "inimigo"),
        ("Sua reação: Riposta", "reacao"),
        ("Salvaguarda de Bandido", "inimigo"),
        ("Ataque de oportunidade de Lobo", "inimigo"),
        ("Teste de Atletismo", "jogador"),
    ]
    dano = next(g for g in pedido["grupos"] if g["rotulo"] == "Dano de Bandido")
    assert dano["conta"] == "1d6+2 = 3 contundente (dado: 1)"


def test_tecnica_de_cura_nao_pede_o_d20_que_nao_decide_nada():
    registro = [
        {"origem": "s|tecnica", "lados": 20, "valor": 3},
        {"origem": "s|tecnica", "lados": 6, "valor": 4},
        {"origem": "s|tecnica", "lados": 6, "valor": 2},
    ]
    pedido = montar_pedido(registro, "s", {"tipo": "tecnica", "efeito": "cura", "dados": [3], "usado": 3})
    assert [(g["rotulo"], [d["valor"] for d in g["dados"]]) for g in pedido["grupos"]] == [("Efeito da técnica", [4, 2])]


def test_pocao_mostra_os_dados_da_cura():
    world = {"vida": 1, "vidaMax": 30}
    with registrar_dados() as registro:
        linhas = consumable_effect(world, (2, 4, 2), "", "saga|123")
    pedido = montar_pedido(registro, "saga|123")
    assert pedido["grupos"][0]["rotulo"] == "Poção"
    valores = [d["valor"] for d in pedido["grupos"][0]["dados"]]
    assert len(valores) == 2 and world["vida"] == 1 + sum(valores) + 2
    assert f"Cura {sum(valores) + 2}." in linhas[0]


# --------------------------------------------------------------- histórias
class Narrador(FakeGateway):
    """Narrador falso que pode cair depois que o motor já rolou."""

    def __init__(self):
        super().__init__()
        self.cair = False
        self.intencao = None  # JSON fixo do árbitro (o falso padrão acha "ataque" na ficha e sempre rola)

    async def stream(self, route, messages, *, expect="prose", temperature=None):
        if expect != "json" and self.cair:
            raise NarratorUnavailable("narrador fora do ar")
        if expect == "json" and self.intencao is not None:
            yield Piece(text=self.intencao, model="fake")
            return
        async for piece in super().stream(route, messages, expect=expect, temperature=temperature):
            yield piece


@pytest.fixture
async def mesa(tmp_path):
    gateway = Narrador()
    settings = Settings(
        database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
        trial_turns_per_day=50, free_turns_per_day=50,
    )
    app = create_app(settings, gateway=gateway)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        character = await client.post("/api/personagens", headers=headers, json=SHEET)
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": character.json()["id"]})
        saga_id = saga.json()["id"]
        opened = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"abertura": True})
        assert opened.status_code == 200, opened.text
        yield client, headers, saga_id, gateway, app
    app.state.store.close()


def _eventos(texto: str) -> list[tuple[str, dict]]:
    saida = []
    for bloco in texto.split("\n\n"):
        nome = next((linha[7:] for linha in bloco.splitlines() if linha.startswith("event: ")), None)
        dados = "\n".join(linha[5:].strip() for linha in bloco.splitlines() if linha.startswith("data:"))
        if nome:
            saida.append((nome, json.loads(dados) if dados else {}))
    return saida


async def _turno_sse(client, headers, saga_id, texto):
    resp = await client.post(
        f"/api/sagas/{saga_id}/turnos", headers={**headers, "Accept": "text/event-stream"}, json={"texto": texto},
    )
    return _eventos(resp.text)


@pytest.mark.asyncio
async def test_historia_manda_os_dados_antes_da_prosa(mesa):
    client, headers, saga_id, _gw, _app = mesa
    eventos = await _turno_sse(client, headers, saga_id, "Tento persuadir o guarda a me deixar passar.")
    nomes = [n for n, _ in eventos]
    assert "dados" in nomes and "done" in nomes
    assert nomes.index("dados") < nomes.index("done")
    if "token" in nomes:
        assert nomes.index("dados") < nomes.index("token")
    pedido = next(d for n, d in eventos if n == "dados")["mesa"]
    final = next(d for n, d in eventos if n == "done")
    assert final["mesa"] == pedido
    assert pedido["grupos"][0]["dados"][0]["tipo"] == "d20"
    assert pedido["resumo"]["resultado"] in {"sucesso", "falha"}


@pytest.mark.asyncio
async def test_acao_sem_teste_nao_manda_dados(mesa):
    client, headers, saga_id, gateway, _app = mesa
    gateway.intencao = json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"}})
    eventos = await _turno_sse(client, headers, saga_id, "Olho ao redor da praça.")
    assert "dados" not in [n for n, _ in eventos]
    assert next(d for n, d in eventos if n == "done")["mesa"] is None


@pytest.mark.asyncio
async def test_reescrever_a_acao_nao_rerrola(mesa):
    client, headers, saga_id, gateway, app = mesa
    acao = "Tento persuadir o guarda a me deixar passar."
    gateway.cair = True
    gateway.intencao = json.dumps({"intencao": "nenhum", "teste": {"tipo": "nenhum"}, "riscos": {"falha": "nenhum"}})
    sem_dado = await client.post(f"/api/sagas/{saga_id}/turnos", headers=headers, json={"texto": "Olho a praça."})
    assert sem_dado.status_code == 503  # sem dado rolado, nada foi decidido: pode tentar de novo
    gateway.intencao = None
    # Com dados rolados, o narrador caído não trava mais (v98: narração de reserva). A trava antiga
    # ainda nasce quando a conexão cai depois dos dados e antes de gravar: corta o turno ali.
    gateway.cair = False
    user = app.state.store.user_by_username("lia")
    turno = app.state.narrator.play(user, saga_id, texto=acao, abertura=False)
    pedido = None
    async for evento in turno:
        if evento.type == "dados":
            pedido = evento.data["mesa"]
            break
    await turno.aclose()
    assert pedido is not None
    n = len(app.state.store.saga_memory(user.id, saga_id)["mensagens"])
    assert app.state.store.pending_roll(saga_id, n)["action"] == acao
    # Outra frase no mesmo ponto da saga: o turno pendente fecha antes (sem rolagem nova) e a nova segue.
    outra = await _turno_sse(client, headers, saga_id, "Tento convencer o guarda, com jeitinho.")
    nomes = [nome for nome, _ in outra]
    assert "fechado" in nomes and "done" in nomes and nomes.index("fechado") < nomes.index("done")
    fechado = next(d for nome, d in outra if nome == "fechado")
    assert fechado["acao"] == acao
    mensagens = app.state.store.saga_memory(user.id, saga_id)["mensagens"]
    assert [m["content"] for m in mensagens if m["role"] == "player"][-2:] == [acao, "Tento convencer o guarda, com jeitinho."]
    assert app.state.store.pending_roll(saga_id, len(mensagens)) is None
    # O turno fechado usou os dados que o jogador já tinha visto: nada rerrolou.
    from app.engine.rng import turn_key as _tk
    assert app.state.store.get_roll(saga_id, _tk(saga_id, n, acao))["mesa"] == pedido


def test_mesma_situacao_mesmos_dados_com_outra_frase():
    """A semente vem do ponto da saga: reescrever a frase do mesmo teste não troca o d20."""
    hero = _hero("espadachim")
    intent = _skill_intent(dificuldade="medio", falha="nenhuma")
    for ponto in range(2, 40, 2):
        seed = state_seed("saga-x", ponto)
        a = _resolve(hero, {"vida": 40, "vidaMax": 40}, "Procuro rastros no chão.", intent, seed=seed)
        b = _resolve(hero, {"vida": 40, "vidaMax": 40}, "Examino a terra atrás de pegadas.", intent, seed=seed)
        assert a["mesa"] == b["mesa"]


# ------------------------------------------------------------------ duelos
@pytest.mark.asyncio
async def test_duelo_mostra_a_rolagem_para_os_dois(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    duel_sheet = {**SHEET, "atributos": {k: 6 for k in SHEET["atributos"]}}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**duel_sheet, "nome": name.title()})).json()
            p[name] = {"h": h, "c": c["id"]}
        duel_id = (await client.post("/api/duelos", headers=p["rizzo"]["h"], json={"adversario": "sasa", "personagemId": p["rizzo"]["c"]})).json()["id"]
        await client.post(f"/api/duelos/{duel_id}/aceitar", headers=p["sasa"]["h"], json={"personagemId": p["sasa"]["c"]})
        views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=p[n]["h"])).json() for n in p}
        assert all(v["ultimaRolagem"] is None for v in views.values())
        first = next(n for n, v in views.items() if v["suaVez"])
        other = "sasa" if first == "rizzo" else "rizzo"
        played = (await client.post(f"/api/duelos/{duel_id}/turno", headers=p[first]["h"], json={"texto": "ataco com a espada"})).json()
        rolagem = played["ultimaRolagem"]
        assert rolagem["id"] == f"{duel_id}|1|{rolagem['assento']}"
        assert rolagem["mesa"]["grupos"][0]["rotulo"] == "Seu ataque"
        assert rolagem["mesa"]["grupos"][0]["dados"][0]["tipo"] == "d20"
        # A vida de antes do turno vai junto, para o placar não adiantar o resultado.
        inicio = {str(f["assento"]): f["vidaMax"] for f in views[first]["lutadores"]}
        assert rolagem["vidaAntes"] == inicio
        # O oponente vê exatamente a mesma rolagem.
        visto = (await client.get(f"/api/duelos/{duel_id}", headers=p[other]["h"])).json()["ultimaRolagem"]
        assert visto == rolagem
    app.state.store.close()
