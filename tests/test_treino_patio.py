"""Pátio de Treinamento, lote P0 (``app/treino_patio.py``): o Treino jogável, turno a turno, no motor da ranqueada.

Prova os critérios do brief:
1. A entrada não resolve a luta; a luta anda turno a turno (cartas do herói e vez do instrutor) até o fim.
2. Depois de uma sessão completa (e de um abandono no meio), todas as tabelas fora de ``treino_*`` estão iguais,
   linha a linha: ficha (PV/PE/itens/recursos/progresso), carteira, liga, XP, cota de IA.
3. Pausar, continuar, reiniciar e sair funcionam sem erro e sem efeito fora da sessão.
4. A sessão interrompida volta no mesmo estado (outro Store, mesmo banco), e expira depois de 24 h sem lance.
5. Nenhuma rota do treino chama LLM, consome turno do dia, dá XP/Fragmento/Respeito/moeda ou gasta item.
"""

import json
import sqlite3
import uuid
from contextlib import closing

import httpx
import pytest

from app import treino_patio
from app.config import Settings
from app.db import Store
from app.engine.sheet import blank_sheet
from app.techniques import deck_inicial
from app.factory import create_app
from app.treino_patio import INSTRUTOR_NOME, RETOMADA_SEGUNDOS, TreinoErro, TreinoService

NOW = 1_800_000_000
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 10, "essencia": 10}
MAGO = {"forca": 8, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 18, "essencia": 12}


class Relogio:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t


@pytest.fixture(scope="module")
def caminho(tmp_path_factory):
    return tmp_path_factory.mktemp("treino_patio") / "rpg.sqlite"


@pytest.fixture(scope="module")
def store(caminho):
    with closing(Store(str(caminho))) as s:
        yield s


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def servico(store, relogio):
    return TreinoService(store, relogio)


def heroi(store, nome, *, classe="espadachim", attrs=FORTE, nivel=5):
    """Herói com arma equipada, poção na mochila e Inspiração: tudo o que o treino NÃO pode gastar."""
    user, _token = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = {**blank_sheet(classe, attrs, level=nivel), "inspiracao": True}
    if classe == "grimorista":
        sheet["viaId"] = "grimorio"
        sheet["deck"] = deck_inicial(sheet, attrs)
    character = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(attrs), NOW, sheet)

    def equipar(satchel):
        satchel["inventario"] = ["Poção de Cura", "um pertence pessoal"]
        satchel["equipados"] = {"arma": {"id": "adaga"}}
        return {"ok": True}

    store.mutate_satchel(user.id, character.id, equipar)
    # A 1ª leitura do Store completa a ficha recém-criada e grava (é do Store, com qualquer leitor): antes da foto.
    store.get_character(user.id, character.id)
    return user, character.id


def fora_do_treino(caminho) -> dict:
    """Todas as tabelas que não são do treino, linha a linha (ficha, carteira, liga, XP, cota, lutas, missões)."""
    with closing(sqlite3.connect(caminho)) as db:
        tabelas = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                            "AND name NOT LIKE 'treino_%' AND name NOT LIKE 'sqlite_%'")]
        return {t: sorted(map(repr, db.execute(f'SELECT * FROM "{t}"').fetchall())) for t in tabelas}


def lutar(servico, relogio, user, sessao, limite=200):
    """Joga até o fim: carta de ataque na vez do herói, vez do instrutor na vez dele. Devolve (fim, lances)."""
    lances = {0: 0, 1: 0}
    for _ in range(limite):
        if sessao["estado"] != "ativa":
            return sessao, lances
        relogio.t += 5
        antes = len(sessao["mensagens"])
        if sessao["suaVez"]:
            sessao = servico.jogar(user, sessao["id"], "atacar")
        else:
            assert sessao["vezDoAdversario"]
            sessao = servico.vez_do_adversario(user, sessao["id"])
            novas = sessao["mensagens"][antes:]
            assert sum(m["papel"] == "jogador" and m["assento"] == 1 and m["texto"].startswith("Ataco ")
                       for m in novas) == 1
        for m in sessao["mensagens"][antes:]:
            if m["papel"] == "jogador":
                lances[m["assento"]] += 1
    raise AssertionError("o treino não acabou")


# ------------------------------------------------------------------ 1. a entrada não resolve, a luta é jogada
def test_entrar_no_treino_abre_a_luta_sem_resolver(store, servico):
    user, cid = heroi(store, "ana")
    s = servico.abrir(user, cid)
    assert s["estado"] == "ativa" and s["resultado"] is None and s["fim"] is None
    assert [m["papel"] for m in s["mensagens"]] == ["sistema"]  # só a iniciativa, nenhum golpe
    eu, ele = s["lutadores"]
    assert eu["voce"] and eu["vida"] == eu["vidaMax"] and ele["vida"] == ele["vidaMax"]
    assert ele["nome"] == INSTRUTOR_NOME and s["adversario"] == INSTRUTOR_NOME
    assert s["suaVez"] != s["vezDoAdversario"]
    assert servico.caderno(user) == []


def test_luta_turno_a_turno_ate_o_fim_com_os_dois_lados(store, servico, relogio):
    user, cid = heroi(store, "bia")
    fim, lances = lutar(servico, relogio, user, servico.abrir(user, cid))
    assert fim["estado"] == "encerrada" and fim["resultado"] in {"vitoria", "derrota"}
    assert lances[0] > 1 and lances[1] > 1 and fim["rodada"] > 1
    eu, ele = fim["lutadores"]
    assert (eu["vida"] <= 0) == (fim["resultado"] == "derrota") and (ele["vida"] <= 0) == (fim["resultado"] == "vitoria")
    # O registro é o do motor (rolagem contra a defesa), sem narrador.
    narracoes = [m["texto"] for m in fim["mensagens"] if m["papel"] == "narrador"]
    assert any("vs defesa" in t for t in narracoes)
    (linha,) = servico.caderno(user)
    assert linha["resultado"] == fim["resultado"] and linha["adversario"] == INSTRUTOR_NOME
    assert linha["rodadas"] == fim["rodada"] and linha["personagemId"] == cid
    # Encerrado: nenhuma carta mais vale.
    with pytest.raises(TreinoErro) as erro:
        servico.jogar(user, fim["id"], "atacar")
    assert erro.value.code == "estado"


def test_fora_da_vez_e_carta_desconhecida_sao_recusadas(store, servico, relogio):
    user, cid = heroi(store, "caio")
    s = servico.abrir(user, cid)
    if s["suaVez"]:
        s = servico.jogar(user, s["id"], "atacar")
    if s["estado"] == "ativa" and s["vezDoAdversario"]:
        with pytest.raises(TreinoErro) as erro:
            servico.jogar(user, s["id"], "atacar")
        assert erro.value.code == "vez"
        s = servico.vez_do_adversario(user, s["id"])
    if s["estado"] == "ativa" and s["suaVez"]:
        with pytest.raises(TreinoErro) as erro:
            servico.jogar(user, s["id"], "golpe-secreto")
        assert erro.value.code == "carta"


# ------------------------------------------------------------------ 2. ficha real intacta
def test_sessao_completa_nao_muda_nada_fora_do_treino(store, servico, relogio, caminho):
    user, cid = heroi(store, "duda")
    ficha = store.get_character(user.id, cid)
    antes = fora_do_treino(caminho)
    fim, _ = lutar(servico, relogio, user, servico.abrir(user, cid))
    assert fim["estado"] == "encerrada"
    assert fora_do_treino(caminho) == antes
    depois = store.get_character(user.id, cid)
    assert (depois.sheet, depois.satchel, depois.attributes) == (ficha.sheet, ficha.satchel, ficha.attributes)
    assert "Poção de Cura" in depois.satchel["inventario"]


def test_abandono_no_meio_nao_muda_nada_fora_do_treino(store, servico, relogio, caminho):
    user, cid = heroi(store, "eli")
    antes = fora_do_treino(caminho)
    s = servico.abrir(user, cid)
    for _ in range(3):
        relogio.t += 5
        s = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
    assert s["estado"] == "ativa"
    s = servico.sair(user, s["id"])
    assert s["estado"] == "encerrada" and s["resultado"] == "abandono"
    assert fora_do_treino(caminho) == antes
    assert [linha["resultado"] for linha in servico.caderno(user)] == ["abandono"]
    assert servico.atual(user) is None


def test_tecnica_gasta_pe_so_na_copia(store, servico, relogio, caminho):
    user, cid = heroi(store, "fia", classe="grimorista", attrs=MAGO)
    antes = fora_do_treino(caminho)
    s = servico.abrir(user, cid)
    if not s["suaVez"]:
        s = servico.vez_do_adversario(user, s["id"])
    eu = s["lutadores"][0]
    tecnica = next(t for t in eu["tecnicas"] if t["contraAlvo"] and 0 < t["custoPe"] <= eu["pe"])
    pe_antes = eu["pe"]
    s = servico.jogar(user, s["id"], "tecnica", tecnica["id"])
    assert s["lutadores"][0]["pe"] < pe_antes
    assert tecnica["nome"] in s["mensagens"][-2]["texto"]
    servico.sair(user, s["id"])
    assert fora_do_treino(caminho) == antes


# ------------------------------------------------------------------ 3. pausa, reinício, saída
def test_pausar_trava_os_lances_e_continuar_destrava(store, servico, relogio, caminho):
    user, cid = heroi(store, "gil")
    antes = fora_do_treino(caminho)
    s = servico.abrir(user, cid)
    s = servico.pausar(user, s["id"])
    assert s["estado"] == "pausada" and s["pausado"] and not s["suaVez"] and not s["vezDoAdversario"]
    with pytest.raises(TreinoErro) as erro:
        servico.jogar(user, s["id"], "atacar")
    assert erro.value.code == "pausado"
    # A vez do instrutor também não anda com o treino pausado.
    assert servico.vez_do_adversario(user, s["id"])["mensagens"] == s["mensagens"]
    assert servico.pausar(user, s["id"])["estado"] == "pausada"  # pausar de novo não quebra
    s = servico.continuar(user, s["id"])
    assert s["estado"] == "ativa" and (s["suaVez"] or s["vezDoAdversario"])
    assert fora_do_treino(caminho) == antes


def test_reiniciar_volta_a_luta_do_zero_na_mesma_sessao(store, servico, relogio, caminho):
    user, cid = heroi(store, "hugo")
    antes = fora_do_treino(caminho)
    s = servico.abrir(user, cid)
    for _ in range(4):
        relogio.t += 5
        s = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
    assert len(s["mensagens"]) > 1
    s = servico.pausar(user, s["id"])
    r = servico.reiniciar(user, s["id"])
    assert r["id"] == s["id"] and r["estado"] == "ativa" and r["rodada"] == 1 and r["reinicios"] == 1
    assert [m["papel"] for m in r["mensagens"]] == ["sistema"]
    assert all(f["vida"] == f["vidaMax"] and f["pe"] == f["peMax"] for f in r["lutadores"])
    assert fora_do_treino(caminho) == antes
    assert servico.caderno(user) == []  # reiniciar não é fim de sessão


def test_abrir_com_outro_heroi_pede_para_sair_antes(store, servico):
    user, cid = heroi(store, "ivo")
    store.set_plan(user.id, "paid")  # duas vagas de herói
    outro = store.create_character(user.id, "Outro", "Porto", "Errante", "", dict(FORTE), NOW,
                                   blank_sheet("espadachim", FORTE, level=5))
    s = servico.abrir(user, cid)
    assert servico.abrir(user, cid)["id"] == s["id"]  # o mesmo herói retoma
    with pytest.raises(TreinoErro) as erro:
        servico.abrir(user, outro.id)
    assert erro.value.status == 409 and erro.value.code == "treino_aberto"
    servico.sair(user, s["id"])
    assert servico.abrir(user, outro.id)["id"] != s["id"]


# ------------------------------------------------------------------ 4. retomada
def test_sessao_interrompida_volta_no_mesmo_estado(store, servico, relogio, caminho):
    user, cid = heroi(store, "jo")
    s = servico.abrir(user, cid)
    for _ in range(3):
        relogio.t += 5
        s = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
    assert s["estado"] == "ativa"
    # O jogador fecha o navegador; o servidor reinicia (outro Store no mesmo banco).
    relogio.t += 3600
    with closing(Store(str(caminho))) as outro_store:
        retomado = TreinoService(outro_store, relogio).atual(user)
    assert retomado is not None
    for chave in ("id", "estado", "rodada", "suaVez", "vezDoAdversario", "mensagens", "lutadores", "ultimaRolagem"):
        assert retomado[chave] == s[chave], chave
    # E continua de onde parou.
    seguinte = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
    assert len(seguinte["mensagens"]) > len(s["mensagens"])
    servico.sair(user, s["id"])


def test_sessao_expira_depois_de_24_horas_sem_lance(store, servico, relogio):
    user, cid = heroi(store, "kel")
    s = servico.abrir(user, cid)
    relogio.t += RETOMADA_SEGUNDOS - 1
    assert servico.atual(user)["id"] == s["id"]
    relogio.t += 1
    assert servico.atual(user) is None
    assert servico.ver(user, s["id"])["resultado"] == "expirada"
    assert [linha["resultado"] for linha in servico.caderno(user)] == ["expirada"]


def test_dado_do_treino_e_o_do_motor_sem_ajuste(store, servico, monkeypatch):
    """A semente é da sessão e a intenção é a do atalho do duelo: nenhum bônus nem vantagem escondidos."""
    vistos = []
    original = treino_patio.jogada_da_carta

    def espiar(*args):
        texto, intent = original(*args)
        vistos.append(intent)
        return texto, intent

    monkeypatch.setattr(treino_patio, "jogada_da_carta", espiar)
    user, cid = heroi(store, "lu")
    s = servico.abrir(user, cid)
    s = servico.jogar(user, s["id"], "atacar") if s["suaVez"] else servico.vez_do_adversario(user, s["id"])
    assert vistos and all(i["vantagem"] == "nenhuma" and i["tipo"] == "ataque" for i in vistos)
    servico.sair(user, s["id"])


# ------------------------------------------------------------------ 5. pelas rotas: sem IA, sem cota, sem prêmio
@pytest.fixture
def app_http(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off",
                        trial_turns_per_day=2, free_turns_per_day=1)
    application = create_app(settings)
    yield application
    application.state.store.close()


@pytest.mark.asyncio
async def test_rotas_do_treino_sem_ia_sem_cota_e_sem_premio(app_http, tmp_path, monkeypatch):
    store = app_http.state.store

    def proibido(*_a, **_k):
        raise AssertionError("o treino não pode chamar a IA nem gastar turno do dia")

    monkeypatch.setattr(store, "consume_turn", proibido)
    monkeypatch.setattr(app_http.state.narrator, "_gather", proibido)
    transport = httpx.ASGITransport(app=app_http)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        token = (await http.post("/api/cadastro", json={"usuario": "pati", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        ficha = {"nome": "Pati", "origem": "Porto", "arquetipo": "Errante", "conceito": "treina no pátio",
                 "atributos": {k: 6 for k in FORTE}}
        cid = (await http.post("/api/personagens", headers=headers, json=ficha)).json()["id"]
        # A 1ª leitura do Store completa a ficha nova (semente do Chamado) para qualquer leitor: antes da foto.
        user_id = store._db.execute("SELECT id FROM users WHERE username = 'pati'").fetchone()["id"]
        store.get_character(user_id, cid)
        eu_antes = (await http.get("/api/eu", headers=headers)).json()
        personagem_antes = (await http.get(f"/api/personagens/{cid}", headers=headers)).json()
        antes = fora_do_treino(tmp_path / "rpg.sqlite")

        vazio = (await http.get("/api/treino", headers=headers)).json()
        assert vazio == {"atual": None, "caderno": []}
        s = (await http.post("/api/treino", headers=headers, json={"personagemId": cid})).json()
        assert s["estado"] == "ativa" and len(s["mensagens"]) == 1
        assert (await http.get("/api/treino", headers=headers)).json()["atual"]["id"] == s["id"]
        for rota in ("pausar", "continuar"):
            assert (await http.post(f"/api/treino/{s['id']}/{rota}", headers=headers)).status_code == 200
        for _ in range(200):
            if s["estado"] != "ativa":
                break
            if s["suaVez"]:
                r = await http.post(f"/api/treino/{s['id']}/jogar", headers=headers, json={"carta": "atacar"})
            else:
                r = await http.post(f"/api/treino/{s['id']}/adversario", headers=headers)
            assert r.status_code == 200, r.text
            s = r.json()
        assert s["resultado"] in {"vitoria", "derrota"}
        reiniciar = await http.post(f"/api/treino/{s['id']}/reiniciar", headers=headers)
        assert reiniciar.status_code == 409  # encerrado não reinicia: abre outro
        caderno = (await http.get("/api/treino/caderno", headers=headers)).json()["caderno"]
        assert [c["resultado"] for c in caderno] == [s["resultado"]]

        assert fora_do_treino(tmp_path / "rpg.sqlite") == antes
        eu_depois = (await http.get("/api/eu", headers=headers)).json()
        assert eu_depois == eu_antes
        assert (await http.get(f"/api/personagens/{cid}", headers=headers)).json() == personagem_antes
        alheio = await http.get(f"/api/treino/{uuid.uuid4()}", headers=headers)
        assert alheio.status_code == 404


def test_instrutor_ataca_uma_vez_mesmo_quando_erra_com_inspiracao(store, servico, monkeypatch):
    from app.engine import acao_comum

    user, cid = heroi(store, "lira")
    sessao = servico.abrir(user, cid)
    row = servico._aberta_do(user, sessao["id"])
    estado = json.loads(row["state_json"])
    estado["instrutor"]["sheet"]["inspiracao"] = True
    servico._gravar(row, estado, vez=1)
    monkeypatch.setattr(acao_comum, "roll_d20", lambda *args: ([2], 2, "normal"))

    depois = servico.vez_do_adversario(user, sessao["id"])
    novas = depois["mensagens"][len(sessao["mensagens"]):]
    acoes = [m["texto"] for m in novas if m["assento"] == 1 and m["papel"] == "jogador"]
    assert sum(texto.startswith("Ataco ") for texto in acoes) == 1
    assert acoes[-1] == "Uso minha inspiração."
    assert depois["suaVez"]
    final = json.loads(servico._aberta_do(user, sessao["id"])["state_json"])
    assert not final["instrutor"]["sheet"]["inspiracao"]
    assert not final["mundos"]["1"].get("ofertaInspiracao")
