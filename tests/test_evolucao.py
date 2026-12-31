"""Cartão 122 — Sistema de Evolução (Missão 34, Astra; D-34.01–08 fechadas pelo Erick em 23/12/2026).

Travam os critérios CA-34: graus e travas (nível + rank), custos (23.000 Runas + 20 pedras), peça única irreversível,
teto +9/+3 fora do teto de itens, encaixes sem repetir elemento, drops e teto diário, pedra da conta, maestrias e
respec com reembolso de 100%, zero Diamante e o herói sem evolução igual ao de hoje."""

import json

import httpx
import pytest

from app import evolucao
from app.config import Settings
from app.db import Store
from app.engine.equipment import EQUIPMENT
from app.factory import create_app

ATTRS = {"forca": 14, "agilidade": 12, "vigor": 12, "percepcao": 10, "intelecto": 10, "essencia": 10}
COMPRA_27 = {"forca": 15, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 10, "essencia": 8}
ESPADA = EQUIPMENT["espada_longa"]


def heroi(nivel=1, rank=None, **extra):
    sheet = {"classeId": "espadachim", "nivel": nivel, **extra}
    if rank:
        sheet["guilda"] = {"rank": rank}
    return sheet


def todos_os_passos():
    passo, saida = (1, 1), []
    while (passo := evolucao.proximo_passo(*passo)) is not None:
        saida.append(passo)
    return saida


# ------------------------------------------------------------------ tabelas (CA-34: tiers, custos, teto)


def test_cinco_graus_quatro_niveis_dezenove_passos():
    passos = todos_os_passos()
    assert len(passos) == 19 and passos[0] == (1, 2) and passos[-1] == (5, 4)


def test_custo_total_da_jornada_23000_runas_e_20_pedras():
    custos = [evolucao.custo_do_passo(*p) for p in todos_os_passos()]
    assert sum(c["runas"] for c in custos) == 23000
    assert sum(c["pedras"] for c in custos) == 20
    por_grau = {g: sum(evolucao.custo_do_passo(*p)["runas"] for p in todos_os_passos() if p[0] == g) for g in range(1, 6)}
    assert por_grau == {1: 3000, 2: 3800, 3: 4600, 4: 5400, 5: 6200}


def test_bonus_cresce_sem_voltar_e_para_no_teto_9_de_dano_e_3_de_ataque():
    assert evolucao.bonus_da_evolucao(1, 1) == (0, 0)  # estado zero = o jogo de hoje
    anterior = (0, 0)
    for passo in todos_os_passos():
        atual = evolucao.bonus_da_evolucao(*passo)
        assert atual[0] >= anterior[0] and atual[1] >= anterior[1]
        anterior = atual
    assert evolucao.bonus_da_evolucao(5, 4) == (3, 9)
    assert evolucao.bonus_da_evolucao(1, 2) == (1, 0) and evolucao.bonus_da_evolucao(1, 4) == (1, 1)
    assert evolucao.bonus_da_evolucao(2, 1) == (2, 2)  # troca de grau: +1 ataque e +1 dano


@pytest.mark.parametrize("grau,nivel,rank", [(2, 5, "D"), (3, 9, "C"), (4, 13, "B"), (5, 17, "A")])
def test_trava_de_nivel_e_rank_por_grau(grau, nivel, rank):
    no_limite = heroi(nivel=nivel, rank=rank, evolucaoArmas={"espada_longa": {"grau": grau - 1, "nivel": 4}})
    previa = evolucao.previa(no_limite, ESPADA, 10**6, 99)
    assert previa["podeEvoluir"] and previa["depois"]["grau"] == grau
    baixo = {**no_limite, "nivel": nivel - 1}
    assert f"nível {nivel}" in evolucao.previa(baixo, ESPADA, 10**6, 99)["motivo"]
    abaixo = evolucao.RANKS[evolucao.RANKS.index(rank) - 1]
    sem_rank = heroi(nivel=nivel, rank=abaixo, evolucaoArmas=no_limite["evolucaoArmas"])
    motivo = evolucao.previa(sem_rank, ESPADA, 10**6, 99)["motivo"]
    assert f"rank {rank} na Guilda" in motivo and not evolucao.previa(sem_rank, ESPADA, 10**6, 99)["podeEvoluir"]


def test_heroi_sem_rank_evolui_so_dentro_do_grau_i():
    sheet = heroi(nivel=20, evolucaoArmas={"espada_longa": {"grau": 1, "nivel": 3}})
    assert evolucao.previa(sheet, ESPADA, 10**6, 99)["podeEvoluir"]
    sheet["evolucaoArmas"]["espada_longa"]["nivel"] = 4
    assert "ainda não tem rank" in evolucao.previa(sheet, ESPADA, 10**6, 99)["motivo"]


def test_sem_pedra_e_sem_runas_o_motivo_explica_o_que_falta_sem_diamante():
    previa = evolucao.previa(heroi(), ESPADA, 10, 0)
    assert not previa["podeEvoluir"]
    assert "Pedra de Evolução" in previa["motivo"] and "faltam 990 Runas" in previa["motivo"]
    assert "iamante" not in json.dumps(previa, ensure_ascii=False)


def test_evoluir_muda_so_o_passo_e_guarda_a_mesma_peca():
    sheet = heroi()
    r = evolucao.evoluir(sheet, ESPADA, 1000, 1, agora=5)
    assert r["ok"] and r["runasCobradas"] == 1000 and r["pedrasCobradas"] == 1
    assert evolucao.estado_da_arma(sheet, "espada_longa")["nivel"] == 2
    assert evolucao.resumo_da_arma(sheet, ESPADA)["id"] == "espada_longa"  # mesma peça
    # Não existe caminho de volta: a única mudança possível é para a frente.
    assert not hasattr(evolucao, "reverter") and not hasattr(evolucao, "desfazer")


def test_nome_novo_na_troca_de_grau_e_epiteto_no_nivel_3():
    assert evolucao.nome_evoluido("uma espada longa", 1, 1) == "Espada longa"
    assert evolucao.nome_evoluido("uma espada longa", 2, 1) == "Espada longa de Têmpera"
    assert evolucao.nome_evoluido("uma espada longa", 2, 3) == "Espada longa de Têmpera, do Fio Firme"


# ------------------------------------------------------------------ combate (teto à parte, estado zero)


def _ataque_com(sheet, seed="evo"):
    from app.engine.resolve import resolve_action
    from app.story import Character
    from tests.conftest import em_combate

    character = Character("c", "u", "Lia", "Porto", "espadachim", "", dict(ATTRS), {**sheet, "salvaguardas": ["forca"]})
    world = {"zona": "corpo", "vida": 20, "vidaMax": 20,
             "equipados": {"arma": {"id": "espada_longa", "nome": "uma espada longa"}},
             "inimigos": [{"id": "lobo", "nome": "Lobo", "vida": 300, "vidaMax": 300, "ca": 1, "ativo": True,
                           "zona": "corpo", "ataque": 0, "dado": 4, "danoMod": 0}]}
    intent = {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio", "vantagem": "nenhuma"}
    return resolve_action(character=character, world=em_combate(world), action="ataco o lobo", intent=intent,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def test_heroi_sem_evolucao_ataca_igual_ao_de_hoje():
    base = _ataque_com(heroi(nivel=3))
    zerado = _ataque_com(heroi(nivel=3, evolucaoArmas={"espada_longa": {"grau": 1, "nivel": 1}}))
    assert base["linhas"] == zerado["linhas"] and "evolução" not in " ".join(base["linhas"])


def test_evolucao_no_teto_soma_9_de_dano_e_3_de_ataque_a_parte():
    # Nível 1: um golpe só por ação (o nível alto tem ataques extras e somaria +9 em cada um).
    base = _ataque_com(heroi(nivel=1))
    teto = _ataque_com(heroi(nivel=1, evolucaoArmas={"espada_longa": {"grau": 5, "nivel": 4}}))
    assert teto["rolagem"]["mod"] == base["rolagem"]["mod"] + 3
    linha = " ".join(teto["linhas"])
    assert "evolução +3" in linha and "evolução +9" in linha
    if base["rolagem"]["resultado"] == teto["rolagem"]["resultado"] == "sucesso":
        assert teto["rolagem"]["dano"] == base["rolagem"]["dano"] + 9


# ------------------------------------------------------------------ encaixes elementais


def test_encaixe_abre_no_grau_ii_e_o_segundo_no_grau_iv():
    sheet = heroi()
    assert "Grau II" in evolucao.encaixar(sheet, ESPADA, "fogo", 0, 999, 1, 1)["linhas"][0]
    sheet["evolucaoArmas"] = {"espada_longa": {"grau": 2, "nivel": 1}}
    assert evolucao.encaixar(sheet, ESPADA, "fogo", 0, 999, 1, 1)["ok"]
    assert "Grau IV" in evolucao.encaixar(sheet, ESPADA, "gelo", 1, 999, 1, 1)["linhas"][0]
    sheet["evolucaoArmas"]["espada_longa"]["grau"] = 4
    assert "duas iguais" in evolucao.encaixar(sheet, ESPADA, "fogo", 1, 999, 1, 1)["linhas"][0]
    r = evolucao.encaixar(sheet, ESPADA, "gelo", 1, 999, 1, 1)
    assert r["ok"] and r["runasCobradas"] == 500
    assert evolucao.estado_da_arma(sheet, "espada_longa")["encaixes"] == ["fogo", "gelo"]


def test_trocar_a_pedra_destroi_a_anterior():
    sheet = heroi(evolucaoArmas={"espada_longa": {"grau": 2, "nivel": 1, "encaixes": ["fogo"]}})
    r = evolucao.encaixar(sheet, ESPADA, "luz", 0, 500, 1, 1)
    assert r["ok"] and r["destruida"] == "fogo" and "se desfez" in r["linhas"][0]
    assert evolucao.estado_da_arma(sheet, "espada_longa")["encaixes"] == ["luz"]


def test_encaixe_sem_pedra_ou_runas_explica():
    sheet = heroi(evolucaoArmas={"espada_longa": {"grau": 2, "nivel": 1}})
    linha = evolucao.encaixar(sheet, ESPADA, "raio", 0, 100, 0, 1)["linhas"][0]
    assert "falta a pedra de Raio" in linha and "faltam 400 Runas" in linha


def test_pedra_elemental_respeita_imunidade_e_conta_no_limite_de_duas_fontes():
    from app.engine.acao_ataque import _dano_das_pedras, _extra_damage
    from app.engine.rng import roller

    imune = {"imunidades": ["fogo"]}
    rotulos: list = []
    assert _dano_das_pedras([(3, "fogo", "pedra de fogo 1d4")], imune, rotulos) == 0
    assert "imune a fogo" in rotulos[0]
    # Duas fontes já no turno (elixir + presa marcada): a pedra fica de fora.
    mundo = {"elixir": "furia", "presaMarcada": "lobo"}
    alvo = {"id": "lobo", "nome": "Lobo"}
    escolhidas: list = []
    _extra_damage(None, mundo, heroi(), roller("x"), advantage=False, hit_index=0, target=alvo,
                  elementos=[("fogo", "pedra de fogo 1d4")], elementais=escolhidas)
    assert escolhidas == []
    _extra_damage(None, {}, heroi(), roller("x"), advantage=False, hit_index=0, target=alvo,
                  elementos=[("fogo", "pedra de fogo 1d4")], elementais=escolhidas)
    assert len(escolhidas) == 1 and 1 <= escolhidas[0][0] <= 4


# ------------------------------------------------------------------ drops


@pytest.mark.parametrize("duracao,comprimento", [
    ("cerca de 8 a 10 turnos", "curta"), ("cerca de 12 a 14 turnos", "media"), ("cerca de 14 a 18 turnos", "longa"),
    ("2 noites (uma sessão cada)", "longa"), ("", "media")])
def test_comprimento_pela_duracao(duracao, comprimento):
    assert evolucao.comprimento_da_missao(duracao) == comprimento


def test_chances_do_desenho():
    assert evolucao.chance_da_pedra("curta", False, "E") == 5
    assert evolucao.chance_da_pedra("media", False, "C") == 10
    assert evolucao.chance_da_pedra("longa", True, "S") == 25
    assert evolucao.chance_elemental("curta", False) == 0
    assert evolucao.chance_elemental("longa", False) == 10 and evolucao.chance_elemental("curta", True) == 15


def test_sorteio_bate_com_as_chances_em_muitas_missoes():
    caidas = sum(evolucao.sortear_drops(f"m{i}", "u", "longa", False, "E")["evolucao"] for i in range(4000))
    assert 0.12 < caidas / 4000 < 0.18


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "rpg.sqlite"))
    yield s
    s.close()


def _sempre_cai(monkeypatch, elemento=""):
    monkeypatch.setattr(evolucao, "sortear_drops", lambda *a, **k: {
        "evolucao": True, "elemento": elemento, "chances": {"evolucao": 100, "elemental": 100}})


CONTEXTO = {"comprimento": "longa", "chefe": True, "rank": "C"}
DIA = 1_767_000_000  # meio-dia de um dia qualquer no fuso do jogo


def test_teto_de_uma_pedra_por_dia_por_conta(store, monkeypatch):
    _sempre_cai(monkeypatch)
    primeira = store.pedras_da_missao("u1", "m1", CONTEXTO, DIA)
    segunda = store.pedras_da_missao("u1", "m2", CONTEXTO, DIA + 60)
    assert primeira["evolucao"] and not segunda["evolucao"] and segunda["teto"]
    assert store.pedras_saldos("u1")["evolucao"] == 1
    assert store.pedra_do_dia("u1", DIA + 120)
    # Outra conta tem o seu próprio dia; no dia seguinte a conta volta a ganhar.
    assert store.pedras_da_missao("u2", "m3", CONTEXTO, DIA)["evolucao"]
    assert store.pedras_da_missao("u1", "m4", CONTEXTO, DIA + 86400)["evolucao"]
    assert store.pedras_saldos("u1")["evolucao"] == 2


def test_repetir_a_conclusao_nao_sorteia_de_novo(store, monkeypatch):
    _sempre_cai(monkeypatch, "gelo")
    store.pedras_da_missao("u1", "m1", CONTEXTO, DIA)
    store.pedras_da_missao("u1", "m1", CONTEXTO, DIA + 86400 * 3)
    assert store.pedras_saldos("u1") == {**{p: 0 for p in evolucao.PEDRAS}, "evolucao": 1, "gelo": 1}


def test_pedra_e_da_conta_qualquer_heroi_usa(store, monkeypatch):
    _sempre_cai(monkeypatch)
    user, _token = store.create_user("lia", "segredo", 1, 7)
    a = store.create_character(user.id, "A", "Porto", "Errante", "", dict(ATTRS), 1, {"classeId": "espadachim", "escala": "5e"},
                               satchel={"inventario": ["uma espada longa"]})
    b = store.create_character(user.id, "B", "Porto", "Errante", "", dict(ATTRS), 1, {"classeId": "espadachim", "escala": "5e"},
                               satchel={"inventario": ["uma espada longa"]})
    store.pedras_da_missao(user.id, "m1", CONTEXTO, DIA)
    store.wallet_apply("personagem", b.id, "runas", 1000, reason="t", source_type="t", key="t1", now=1)
    r = store.evoluir_arma(user.id, b.id, "espada_longa", "k1", DIA + 5)
    assert r["ok"] and store.pedras_saldos(user.id)["evolucao"] == 0
    assert store.wallet_balance("personagem", b.id, "runas") == 0
    assert evolucao.estado_da_arma(store.get_character(user.id, b.id).sheet, "espada_longa")["nivel"] == 2
    assert evolucao.estado_da_arma(store.get_character(user.id, a.id).sheet, "espada_longa")["nivel"] == 1


def test_evoluir_e_tudo_ou_nada_e_a_chave_nao_cobra_duas_vezes(store, monkeypatch):
    _sempre_cai(monkeypatch)
    user, _token = store.create_user("lia", "segredo", 1, 7)
    heroi_ = store.create_character(user.id, "A", "Porto", "Errante", "", dict(ATTRS), 1, {"classeId": "espadachim", "escala": "5e"},
                                    satchel={"equipados": {"arma": {"id": "espada_longa", "nome": "uma espada longa"}}})
    store.pedras_da_missao(user.id, "m1", CONTEXTO, DIA)
    store.wallet_apply("personagem", heroi_.id, "runas", 999, reason="t", source_type="t", key="t1", now=1)
    recusa = store.evoluir_arma(user.id, heroi_.id, "espada_longa", "k1", DIA + 5)
    assert not recusa["ok"] and store.pedras_saldos(user.id)["evolucao"] == 1  # faltou 1 Runa: nada muda
    store.wallet_apply("personagem", heroi_.id, "runas", 1, reason="t", source_type="t", key="t2", now=2)
    assert store.evoluir_arma(user.id, heroi_.id, "espada_longa", "k2", DIA + 6)["ok"]
    assert store.evoluir_arma(user.id, heroi_.id, "espada_longa", "k2", DIA + 7).get("repetida")
    assert evolucao.estado_da_arma(store.get_character(user.id, heroi_.id).sheet, "espada_longa")["nivel"] == 2


def test_arma_que_o_heroi_nao_tem_nao_evolui(store):
    from app.evolucao_store import EvolucaoErro

    user, _token = store.create_user("lia", "segredo", 1, 7)
    heroi_ = store.create_character(user.id, "A", "Porto", "Errante", "", dict(ATTRS), 1, {"classeId": "espadachim", "escala": "5e"},
                                    satchel={"inventario": []})
    with pytest.raises(EvolucaoErro):
        store.evoluir_arma(user.id, heroi_.id, "espada_longa", "k1", DIA)


# ------------------------------------------------------------------ maestrias e respec


def test_maestria_custa_500_1500_3000_e_soma_5000():
    assert evolucao.MAESTRIA_CUSTOS == {1: 500, 2: 1500, 3: 3000} and evolucao.MAESTRIA_TOTAL == 5000


def test_aprimorar_pede_tecnica_acesa_e_runas():
    sheet, mochila = heroi(), {"runas": 499}
    assert "acesa" in evolucao.aprimorar_tecnica(sheet, mochila, "grimorio_centelha", 1, set())["linhas"][0]
    r = evolucao.aprimorar_tecnica(sheet, mochila, "grimorio_centelha", 1, {"grimorio_centelha"})
    assert not r["ok"] and "faltam 1 Runa" in r["linhas"][0]
    mochila["runas"] = 5000
    for nivel in (1, 2, 3):
        assert evolucao.aprimorar_tecnica(sheet, mochila, "grimorio_centelha", 1, {"grimorio_centelha"})["maestria"] == nivel
    assert mochila["runas"] == 0
    assert "Maestria III" in evolucao.aprimorar_tecnica(sheet, mochila, "grimorio_centelha", 1, {"grimorio_centelha"})["linhas"][0]


def test_maestria_iii_de_circulo_5_pede_o_mestre_final():
    from app.techniques import TECNICAS

    tid = next(t for t, d in TECNICAS.items() if int(d["circulo"]) == 5 and d["modo"] == "ataque")
    sheet = heroi(maestriasTecnica={tid: 2})
    linha = evolucao.aprimorar_tecnica(sheet, {"runas": 9999}, tid, 1, {tid})["linhas"][0]
    assert "Mestre final" in linha


def test_maestria_iii_tira_um_pe_com_minimo_de_1():
    from app.techniques import TECNICAS, custo_da_tecnica

    tecnica = next(d for d in TECNICAS.values() if int(d["circulo"]) == 1)
    sheet = {"reserva": "plena", "nivel": 5, "viaId": tecnica.get("via") or "grimorio"}
    base = custo_da_tecnica(tecnica, sheet)
    assert custo_da_tecnica(tecnica, {**sheet, "maestriasTecnica": {tecnica["id"]: 2}}) == base
    assert custo_da_tecnica(tecnica, {**sheet, "maestriasTecnica": {tecnica["id"]: 3}}) == max(1, base - 1) if base > 1 else base
    assert evolucao.custo_pe_com_maestria(1, {"maestriasTecnica": {"x": 3}}, "x") == 1
    assert evolucao.custo_pe_com_maestria(0, {"maestriasTecnica": {"x": 3}}, "x") == 0


def test_respec_devolve_100_por_cento_das_maestrias_apagadas_e_conserva_as_mantidas(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    from app.arvore import arvore_nova, previa_respec, respec

    arv = arvore_nova()
    arv["nos"] = {"grimorio_centelha": {"origem": "ponto"}, "grimorio_sopro_geada": {"origem": "heranca"}}
    arv["gastos"] = 1
    sheet = {"classeId": "grimorista", "nivel": 5, "reserva": "plena", "viaId": "grimorio", "arvore": arv,
             "maestriasTecnica": {"grimorio_centelha": 3, "grimorio_sopro_geada": 1}}
    previa = previa_respec(sheet, {"runas": 0})
    assert previa["runasDasMaestrias"] == 5000
    mochila = {"runas": 0}
    r = respec(sheet, mochila, agora=9)
    assert r["ok"] and r["runasDevolvidas"] == 5000 and mochila["runas"] == 5000
    assert sheet["maestriasTecnica"] == {"grimorio_sopro_geada": 1}  # a herança ficou e conserva a maestria


# ------------------------------------------------------------------ bestas e chefes


@pytest.mark.parametrize("heroi_rank,besta,pode", [
    ("C", "C", True), ("C", "B", False), ("S", "S", True), (None, "E", True), (None, "D", False), ("A", "x", False)])
def test_trava_de_rank_das_bestas(heroi_rank, besta, pode):
    assert evolucao.pode_adestrar(heroi_rank, besta) is pode


def test_chefes_declaram_a_faixa_esperada_por_rank():
    assert set(evolucao.FAIXA_ESPERADA_POR_RANK) == set(evolucao.RANKS)
    assert evolucao.FAIXA_ESPERADA_POR_RANK["A"] == "T4–T5" and evolucao.FAIXA_ESPERADA_POR_RANK["S"] == "T5"


# ------------------------------------------------------------------ rotas e zero Diamante


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


async def _entrar(client):
    token = (await client.post("/api/cadastro", json={"usuario": "forja", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Espadachim",
            "classe": "espadachim", "raca": "humano", "atributos": dict(COMPRA_27), "bonusOrigem": {"agilidade": 2, "vigor": 1}}
    character = (await client.post("/api/personagens", headers=headers, json=body)).json()
    return headers, character["id"]


@pytest.mark.asyncio
async def test_rota_mostra_as_pedras_e_a_arma_e_evolui_pelo_servidor(app, monkeypatch):
    _sempre_cai(monkeypatch, "fogo")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        headers, pid = await _entrar(client)
        store = app.state.store
        user = store.user_by_token(headers["Authorization"].split(" ", 1)[1])
        estado = (await client.get(f"/api/personagens/{pid}/evolucao", headers=headers)).json()
        assert estado["pedras"]["evolucao"] == 0 and not estado["pedras"]["doDia"]
        arma = estado["armas"][0]
        assert arma["equipada"] and arma["antes"]["rotulo"] == "Grau I · 1/4" and not arma["podeEvoluir"]
        assert "iamante" not in json.dumps(estado, ensure_ascii=False)
        # O cliente não manda preço nem saldo: sem pedra, o servidor recusa mesmo com Runas.
        store.wallet_apply("personagem", pid, "runas", 5000, reason="t", source_type="t", key="t1", now=1)
        r = await client.post(f"/api/personagens/{pid}/evolucao/arma", headers=headers,
                              json={"arma": arma["id"], "runas": 0, "custo": 0})
        assert r.status_code == 400 and "Pedra de Evolução" in r.json()["mensagem"]
        store.pedras_da_missao(user.id, "m1", CONTEXTO, app.state.store and DIA)
        r = await client.post(f"/api/personagens/{pid}/evolucao/arma", headers=headers, json={"arma": arma["id"]})
        assert r.status_code == 200, r.text
        depois = r.json()["evolucao"]
        assert depois["armas"][0]["antes"]["rotulo"] == "Grau I · 2/4" and depois["runas"] == 4000
        assert depois["pedras"]["evolucao"] == 0
        assert next(p for p in depois["pedras"]["elementais"] if p["id"] == "fogo")["quantidade"] == 1
        # Encaixe só no Grau II: recusa com motivo, e a pedra de fogo fica.
        r = await client.post(f"/api/personagens/{pid}/evolucao/encaixe", headers=headers,
                              json={"arma": arma["id"], "elemento": "fogo", "vaga": 0})
        assert r.status_code == 400 and "Grau II" in r.json()["mensagem"]


@pytest.mark.asyncio
async def test_forja_fica_fechada_durante_a_missao(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        headers, pid = await _entrar(client)
        saga = await client.post("/api/sagas", headers=headers, json={"personagemId": pid})
        assert saga.status_code == 200, saga.text
        abertura = await client.post(f"/api/sagas/{saga.json()['id']}/turnos", headers=headers, json={"abertura": True})
        assert abertura.status_code == 200, abertura.text
        r = await client.post(f"/api/personagens/{pid}/evolucao/arma", headers=headers, json={"arma": "espada_longa"})
        assert r.status_code == 409 and r.json()["codigo"] == "em_missao"
        assert (await client.get(f"/api/personagens/{pid}/evolucao", headers=headers)).json()["emMissao"] is True


def test_nenhum_texto_do_sistema_fala_de_diamante():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[1]
    for arquivo in ("app/evolucao.py", "app/evolucao_store.py", "app/rotas_evolucao.py"):
        codigo = (raiz / arquivo).read_text(encoding="utf-8")
        # Só a docstring pode citar a regra ("Nada aqui fala de Diamante"); nenhum código, rota ou texto de tela.
        corpo = codigo.split('"""', 2)[2]
        assert "iamante" not in corpo, arquivo


def test_arvore_mostra_a_maestria_no_no_e_a_tabela_no_cabecalho(monkeypatch):
    monkeypatch.setenv("FEATURE_ARVORE", "1")
    from app.arvore import arvore_nova
    from app.arvore_tela import MAESTRIAS_PUBLICAS, estado_arvore

    assert {int(k): v for k, v in MAESTRIAS_PUBLICAS["custos"].items()} == evolucao.MAESTRIA_CUSTOS
    arv = arvore_nova()
    arv["nos"] = {"grimorio_centelha": {"origem": "ponto"}}
    sheet = {"classeId": "grimorista", "nivel": 5, "reserva": "plena", "viaId": "grimorio", "arvore": arv,
             "maestriasTecnica": {"grimorio_centelha": 2}}
    estado = estado_arvore(sheet, None, 0)
    nos = {n["id"]: n for n in estado["nos"]}
    assert nos["grimorio_centelha"]["maestria"] == 2 and estado["maestrias"]["max"] == 3
    assert all(n["maestria"] == 0 for tid, n in nos.items() if tid != "grimorio_centelha")


def test_tile_da_ficha_so_com_arma_evoluida():
    mundo = {"equipados": {"arma": {"id": "espada_longa", "nome": "uma espada longa"}}}
    assert evolucao.tiles_da_ficha(heroi(), mundo) == []  # estado zero: a ficha de hoje
    assert evolucao.tiles_da_ficha(heroi(evolucaoArmas={"espada_longa": {"grau": 5, "nivel": 4}}), None) == []
    tile = evolucao.tiles_da_ficha(heroi(evolucaoArmas={"espada_longa": {"grau": 5, "nivel": 4, "encaixes": ["luz"]}}), mundo)[0]
    assert tile["nome"] == "Evolução" and tile["valor"] == "+9"
    assert "+9 de dano e +3 de ataque, somados à parte" in tile["formula"] and "Luz" in tile["formula"]


def test_ficha_publica_mostra_a_evolucao_da_arma_da_mochila(store):
    from app.rotas_comum import _public_character

    user, _token = store.create_user("lia", "segredo", 1, 7)
    sheet = {"classeId": "espadachim", "escala": "5e", "evolucaoArmas": {"espada_longa": {"grau": 2, "nivel": 1}}}
    heroi_ = store.create_character(user.id, "A", "Porto", "Errante", "", dict(ATTRS), 1, sheet,
                                    satchel={"equipados": {"arma": {"id": "espada_longa", "nome": "uma espada longa"}}})
    stats = _public_character(store.get_character(user.id, heroi_.id), store)["detalhamento"]["estatisticas"]
    assert [s["valor"] for s in stats if s["nome"] == "Evolução"] == ["+2"]


def test_maestria_so_em_tecnica_que_fere_ou_cura():
    from app.techniques import TECNICAS

    util = next(t for t, d in TECNICAS.items() if d["modo"] == "utilidade")
    mochila = {"runas": 9999}
    r = evolucao.aprimorar_tecnica(heroi(), mochila, util, 1, {util})
    assert not r["ok"] and "fere ou cura" in r["linhas"][0] and mochila["runas"] == 9999
    cura = next(d for d in TECNICAS.values() if d["modo"] == "cura")
    assert evolucao.aceita_maestria(cura) and evolucao.aceita_maestria(TECNICAS["grimorio_centelha"])
    assert sum(evolucao.aceita_maestria(d) for d in TECNICAS.values()) >= 100
