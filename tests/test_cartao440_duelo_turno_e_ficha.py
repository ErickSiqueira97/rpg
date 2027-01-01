"""Cartão 440 (QA jogando em produção, 01/01 15:35): na Arena, a luta andava e terminava sem a vez do jogador, e o
herói usou uma técnica que não estava na ficha dele.

Causa de cada perna, no mecanismo comum:

1. ``/api/arena`` chamava ``engine/duel.fight()``, que resolve a luta inteira na entrada (as duas pontas jogadas pelo
   servidor). Agora a Arena abre uma sessão do mecanismo turno a turno do Treino (``app/treino_patio.py``, peça por
   peça da ranqueada): a vez do herói só anda com a carta do jogador; o servidor joga só a vez do oponente.
2. O perfil de luta do herói (``engine/duel.profile_from_character``) montava uma ficha só com classe, nível e Via e
   perguntava ``aprendidas()``: sem a Árvore, o legado devolvia a Via inteira até o círculo do nível, e ``fight()``
   escolhia sozinha a mais forte. E no motor comum (ranqueada, Treino, missão), ``techniques.escolher`` caía na técnica
   genérica assim que o deck estava vazio (o caso de toda ficha com Árvore), sem olhar os nós acesos e sem recusar a
   técnica citada de fora da ficha.

Prova: (a) a vez do jogador exige a ação dele, nada resolve sozinho (Arena e ranqueada); (b) técnica fora da ficha não
é usável nem escolhida automaticamente (perfil, simulação, escolha do motor e carta do Treino).
"""
import ast
import json
import uuid
from contextlib import closing
from pathlib import Path

import httpx
import pytest

from app.arvore import ORIGEM_PONTO, migrar
from app.db import Store
from app.engine import duel
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from app.techniques import TECNICAS, aprendidas_legado, escolher
from app.treino_patio import TreinoErro, TreinoService, opcoes_da_arena

RAIZ = Path(__file__).resolve().parents[1]
NOW = 1_800_000_000
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
DEVOTA = {"forca": 10, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 16}
# A ficha da Devota tem só estas duas técnicas acesas na Árvore (e o deck vazio, como toda ficha desde o PR6).
ACESAS = ("fe_chama_sagrada", "fe_maos_curam")


class Relogio:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def store(tmp_path):
    with closing(Store(str(tmp_path / "rpg.sqlite"))) as s:
        yield s


@pytest.fixture
def servico(store, relogio):
    return TreinoService(store, relogio)


def _heroi(store, nome="ana", classe="espadachim", attrs=FORTE, nivel=5, sheet=None):
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    ficha = sheet or blank_sheet(classe, attrs, level=nivel)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(attrs), NOW, ficha)
    store.get_character(user.id, character.id)
    return user, character.id


def _ficha_da_devota(nivel: int = 5) -> dict:
    """Devota da Fé no nível 5 (círculo 3 aberto): a Via inteira abriria Lança de Luz e Lança da Aurora, mas a Árvore
    dela só tem a Chama Sagrada (ataque) e as Mãos que Curam acesas."""
    sheet = blank_sheet("devoto", DEVOTA, level=nivel)
    sheet.update({"viaId": "fe", "deck": []})
    sheet = migrar(sheet)["sheet"]
    sheet["arvore"]["nos"] = {tid: {"origem": ORIGEM_PONTO, "em": 0} for tid in ACESAS}
    sheet["deck"] = []
    return sheet


def _fora_da_ficha(sheet: dict) -> set[str]:
    """Técnicas de ataque que o legado (a Via inteira no nível) daria e que a ficha NÃO tem."""
    return {TECNICAS[t]["nome"] for t in aprendidas_legado({**sheet, "arvore": None})
            if TECNICAS[t]["modo"] in {"ataque", "area"}} - {TECNICAS[t]["nome"] for t in ACESAS}


# ------------------------------------------------------------------ (a) a vez do jogador exige a ação dele
def test_arena_abre_sem_resolver_nada(store, servico):
    user, cid = _heroi(store)
    s = servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 11, "oponente": "tanque"}))
    assert s["modo"] == "arena" and s["estado"] == "ativa" and s["resultado"] is None and s["fim"] is None
    assert [m["papel"] for m in s["mensagens"]] == ["sistema"]  # só a iniciativa: nenhum golpe de ninguém
    eu, ele = s["lutadores"]
    assert eu["vida"] == eu["vidaMax"] and ele["vida"] == ele["vidaMax"]
    assert eu["nivel"] == 11 and ele["nivel"] == 11 and ele["nome"] == "Tanque"
    assert s["arena"]["avisoNivel"].startswith("Herói nivelado ao 11")


def test_o_servidor_nunca_joga_a_vez_do_heroi(store, servico, relogio):
    """Pedir a vez do oponente quando a vez é do herói não anda a luta: nenhum lance, nenhuma rodada, nenhuma vida."""
    user, cid = _heroi(store)
    s = servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 5, "oponente": "espelho"}))
    if s["vezDoAdversario"]:
        s = servico.vez_do_adversario(user, s["id"])
    assert s["suaVez"] and s["estado"] == "ativa"
    antes = json.dumps({k: s[k] for k in ("mensagens", "rodada", "lutadores", "ultimaRolagem")}, sort_keys=True)
    for _ in range(20):
        relogio.t += 60
        s = servico.vez_do_adversario(user, s["id"])
        assert servico.ver(user, s["id"])["suaVez"]
    assert json.dumps({k: s[k] for k in ("mensagens", "rodada", "lutadores", "ultimaRolagem")}, sort_keys=True) == antes


@pytest.mark.parametrize("oponente", ["espelho", "tanque", "conjurador"])
def test_arena_so_termina_com_as_jogadas_do_heroi(store, servico, relogio, oponente):
    """Cada lance do herói no registro corresponde a uma carta que o jogador mandou; o fim vem dessas jogadas."""
    user, cid = _heroi(store)
    s = servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 5, "oponente": oponente, "dificuldade": "padrao"}))
    cartas = 0
    for _ in range(300):
        if s["estado"] != "ativa":
            break
        relogio.t += 5
        if s["suaVez"]:
            s = servico.jogar(user, s["id"], "atacar")
            cartas += 1
        else:
            s = servico.vez_do_adversario(user, s["id"])
    assert s["estado"] == "encerrada" and s["resultado"] in {"vitoria", "derrota"}
    lances_do_heroi = [m for m in s["mensagens"] if m["papel"] == "jogador" and m["assento"] == 0]
    assert cartas >= 1 and len(lances_do_heroi) == cartas
    (linha,) = servico.caderno(user)
    assert linha["adversario"] == s["adversario"] and linha["rodadas"] == s["rodada"]


def test_oponente_da_arena_tem_os_mesmos_numeros_de_qualquer_luta(store, servico, relogio):
    """Decisão da mesa (01/01): sem o Aprendiz, o desconto escondido de defesa e dano que só existia na Arena. O pedido
    antigo cai no padrão, e o oponente tem a defesa da ficha dele e bate o dano que o motor rolou."""
    from app.engine.duel import ARCHETYPES
    from app.treino_patio import foto_do_oponente_da_arena

    assert opcoes_da_arena({"nivel": 5, "dificuldade": "aprendiz"})["dificuldade"] == "padrao"
    user, cid = _heroi(store)
    s = servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 5, "oponente": "dano", "dificuldade": "aprendiz"}))
    heroi = servico.ver(user, s["id"])["lutadores"][0]
    mesma = foto_do_oponente_da_arena({**heroi, "sheet": {}}, {"nivel": 5, "oponente": "dano", "dificuldade": "padrao"})
    assert s["lutadores"][1]["ca"] == mesma["ca"] and ARCHETYPES["dano"]["ca_extra"] == 0
    for _ in range(300):
        if s["estado"] != "ativa":
            break
        relogio.t += 5
        s = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
        assert not any("Aprendiz" in m["texto"] for m in s["mensagens"])


def test_arena_recusa_nivel_fora_da_lista_e_uma_luta_por_vez(store, servico):
    user, cid = _heroi(store)
    with pytest.raises(TreinoErro) as erro:
        opcoes_da_arena({"nivel": 7})
    assert erro.value.code == "arena"
    servico.abrir(user, cid)  # um treino no Pátio aberto
    with pytest.raises(TreinoErro) as erro:
        servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 5}))
    assert erro.value.code == "treino_aberto"


def test_reiniciar_a_arena_volta_ao_mesmo_oponente(store, servico, relogio):
    user, cid = _heroi(store)
    s = servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 17, "oponente": "transformador"}))
    relogio.t += 5
    s = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
    s = servico.reiniciar(user, s["id"])
    assert s["modo"] == "arena" and s["arena"]["oponente"] == "transformador"
    assert s["lutadores"][1]["nome"] == "Transformador" and s["lutadores"][1]["nivel"] == 17
    assert [m["papel"] for m in s["mensagens"]] == ["sistema"]


def test_nenhum_modulo_do_jogo_chama_a_luta_simulada():
    """`fight()` resolve as duas pontas sozinha: só o simulador de balanceamento (CLI) pode usá-la."""
    permitidos = {"app/engine/duel.py", "app/simular.py"}
    achados = []
    for caminho in sorted((RAIZ / "app").rglob("*.py")):
        rel = caminho.relative_to(RAIZ).as_posix()
        if rel in permitidos:
            continue
        arvore = ast.parse(caminho.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom) and no.module == "app.engine.duel" and any(a.name == "fight" for a in no.names):
                achados.append(rel)
    assert achados == []


@pytest.mark.asyncio
async def test_rota_da_arena_devolve_a_luta_aberta_e_nao_o_resultado(tmp_path):
    from app.config import Settings
    from app.factory import create_app
    from tests.test_grupo import SHEET

    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=Relogio())
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "qa440", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        cid = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": "Neve"})).json()["id"]
        r = await client.post("/api/arena", headers=h, json={"personagemId": cid, "nivel": 5, "oponente": "dano"})
        assert r.status_code == 200, r.text
        sessao = r.json()
        assert sessao["modo"] == "arena" and sessao["estado"] == "ativa"
        assert "vencedor" not in sessao and "linhas" not in sessao
        aberto = (await client.get("/api/treino", headers=h)).json()["atual"]
        assert aberto["id"] == sessao["id"] and [m["papel"] for m in aberto["mensagens"]] == ["sistema"]
    app.state.store.close()


@pytest.mark.asyncio
async def test_ranqueada_so_anda_com_a_acao_de_quem_tem_a_vez(tmp_path):
    """O duelo entre jogadores usa as mesmas peças: olhar a luta não joga ninguém, texto vazio não é jogada, e quem
    não tem a vez é barrado. A vez só muda com a ação escrita de quem a tem (ou pelo prazo de 24 h, W.O.)."""
    from app.config import Settings
    from app.factory import create_app
    from tests.test_duelos import _duelo_aceito
    from tests.test_grupo import SHEET, Clock

    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for nome in ("rizzo", "sasa"):
            token = (await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            c = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": nome.title()})).json()
            p[nome] = {"h": h, "c": c["id"]}
        duel_id, _ = await _duelo_aceito(client, p)
        views = {n: (await client.get(f"/api/duelos/{duel_id}", headers=p[n]["h"])).json() for n in p}
        vez = next(n for n, v in views.items() if v["suaVez"])
        outro = next(n for n in p if n != vez)
        antes = (views[vez]["rodada"], len(views[vez]["mensagens"]))
        for _ in range(5):
            clock.t += 3600  # horas olhando a luta, dentro do prazo
            for n in p:
                (await client.get(f"/api/duelos/{duel_id}", headers=p[n]["h"])).raise_for_status()
        v = (await client.get(f"/api/duelos/{duel_id}", headers=p[vez]["h"])).json()
        assert v["suaVez"] and (v["rodada"], len(v["mensagens"])) == antes
        vazio = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"], json={"texto": "   "})
        assert vazio.status_code == 400
        fora = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[outro]["h"], json={"texto": "ataco"})
        assert fora.status_code == 409
        jogada = await client.post(f"/api/duelos/{duel_id}/turno", headers=p[vez]["h"], json={"texto": "Ataco com a espada."})
        assert jogada.status_code == 200, jogada.text
        # A jogada escrita é o que anda a luta (a vez pode ficar, se abrir a oferta de Inspiração).
        assert len(jogada.json()["mensagens"]) > antes[1]
    app.state.store.close()


# ------------------------------------------------------------------ (b) técnica fora da ficha
def test_perfil_do_heroi_so_tem_as_tecnicas_da_ficha():
    sheet = _ficha_da_devota()
    fora = _fora_da_ficha(sheet)
    assert fora, "a Via inteira no nível 5 precisa abrir técnica que a ficha não tem (senão o teste não prova nada)"
    heroi = Character("c", "u", "Luna", "Porto", "Devota", "", dict(DEVOTA), sheet)
    nomes = {t["nome"] for t in duel.profile_from_character(heroi)["tecnicas"]}
    assert nomes == {"Chama Sagrada"}
    # Nivelado (Arena no 11): o que a ficha tem, não o que o nível abriria.
    assert {t["nome"] for t in duel.profile_from_character(heroi, 11)["tecnicas"]} == {"Chama Sagrada"}


def test_luta_simulada_nunca_conjura_tecnica_fora_da_ficha():
    sheet = _ficha_da_devota()
    fora = _fora_da_ficha(sheet)
    heroi = duel.profile_from_character(Character("c", "u", "Luna", "Porto", "Devota", "", dict(DEVOTA), sheet))
    heroi["nome"] = "Luna"
    alvo = duel.archetype_profile("tanque", 5)
    conjurou = set()
    for semente in range(40):
        for linha in duel.fight(heroi, alvo, f"440|{semente}")["linhas"]:
            if linha.startswith("✨ Luna: "):
                conjurou.add(linha.removeprefix("✨ Luna: ").split(" (")[0])
    assert conjurou <= {"Chama Sagrada"} and not conjurou & fora


def test_motor_escolhe_so_da_ficha_com_o_deck_vazio():
    sheet = _ficha_da_devota()
    # Sem citar nome: a técnica de ataque acesa na Árvore, não a genérica da Via.
    assert escolher(sheet, "uso uma técnica no lobo", False)["tecnica"]["id"] == "fe_chama_sagrada"
    # Citando uma técnica da Via que a ficha não tem: recusa, sem gastar nada.
    for nome in ("Lança de Luz", "Lança da Aurora"):
        escolha = escolher(sheet, f"uso {nome} no lobo", False)
        assert "tecnica" not in escolha and "Nada foi gasto" in escolha["erro"], escolha


def test_ranqueada_recusa_tecnica_fora_da_ficha_sem_gastar_pe():
    """No mundo do duelo (pvp), a técnica citada de fora da ficha não sai e o PE fica."""
    sheet = _ficha_da_devota()
    heroi = Character("c", "u", "Luna", "Porto", "Devota", "", dict(DEVOTA), sheet)
    mundo = {"vida": 30, "vidaMax": 30, "pe": 8, "peMax": 8, "energia": 8, "energiaMax": 8, "zona": "corpo",
             "condicoes": [], "inventario": [], "pvp": True, "perfil": "normal", "lugar": "Arena de duelos",
             "inimigos": [{"id": "oponente", "nome": "Rizzo", "vida": 40, "vidaMax": 40, "ca": 12, "ataque": 4,
                           "dado": 8, "danoMod": 2, "tipoDano": "cortante", "ativo": True, "zona": "corpo"}]}
    res = resolve_action(character=heroi, world=json.loads(json.dumps(mundo)), action="Uso Lança de Luz contra Rizzo.",
                         intent={"tipo": "tecnica", "intencao": "tecnica", "alvo": "Rizzo"}, seed="440",
                         mode="missao", profile="normal", abertura=False, now=0)
    assert int(res["mundo"]["pe"]) == 8
    assert int(res["mundo"]["inimigos"][0]["vida"]) == 40
    assert any("não aprendeu Lança de Luz" in linha for linha in res["linhas"]), res["linhas"]


def test_carta_do_treino_recusa_tecnica_fora_da_ficha(store, servico):
    user, cid = _heroi(store, "luna", classe="devoto", attrs=DEVOTA, sheet=_ficha_da_devota())
    s = servico.abrir(user, cid, arena=opcoes_da_arena({"nivel": 5, "oponente": "tanque"}))
    cartas = {t["id"] for t in s["lutadores"][0]["tecnicas"]}
    assert cartas >= set(ACESAS) and "fe_lanca_luz" not in cartas
    if not s["suaVez"]:
        s = servico.vez_do_adversario(user, s["id"])
    with pytest.raises(TreinoErro) as erro:
        servico.jogar(user, s["id"], "tecnica", "fe_lanca_luz")
    assert erro.value.code == "tecnica"
