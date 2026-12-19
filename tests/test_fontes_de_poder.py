"""Etapa 1 do plano de poderes: as 12 fontes de poder (app/engine/fontes.py), com semente fixa."""

import pytest

from app import techniques
from app.engine import condicoes as cond
from app.engine import fontes, reacoes, usos
from app.engine.resolve import resolve_action
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 8}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}


def ficha(*fontes_ids, **extra):
    base = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 10,
            "salvaguardas": ["intelecto", "percepcao"], "fontes": list(fontes_ids)}
    base.update(extra)
    return base


def mundo(**extra):
    base = {"vida": 20, "vidaMax": 20, "pe": 10, "peMax": 10, "energia": 10, "zona": "corpo", "runas": 50, "inimigos": [
        {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 12, "ativo": True, "zona": "corpo",
         "ataque": 4, "dado": 6, "danoMod": 2}]}
    base.update(extra)
    return base


def turno(acao, sheet, world=None, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world or mundo()), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def test_registro_tem_as_12_fontes_com_nomes_aprovados():
    nomes = {f["nome"] for f in fontes.FONTES.values()}
    assert len(fontes.FONTES) == 14  # 12 da Etapa 1 + Dom da Forma e Marca de Ambição (Fase C8)
    assert {"Fôlego", "Voto", "Forja do Preço", "Pacto do Avesso", "Despertar", "Marca de Linhagem", "Arma de Nome",
            "Eco Invocado", "Afinidade", "Território", "Chamado do Poço", "Rito do Sino",
            "Dom da Forma", "Marca de Ambição"} == nomes


def test_folego_e_chamado_vem_sozinhos():
    assert fontes.fontes_da_ficha({"reserva": "plena"}) == ["folego", "missoes_diarias"]
    assert fontes.fontes_da_ficha({"reserva": "nenhuma"}) == ["missoes_diarias"]
    sheet = {}
    assert fontes.conceder(sheet, "voto") and not fontes.conceder(sheet, "voto") and not fontes.conceder(sheet, "x")


# ---------------------------------------------------------------- Voto

def test_voto_cumprido_da_bonus_e_quebrado_apaga():
    sheet = ficha("voto", deck=["grimorio_raio_gelo"])
    assert fontes.declarar_voto(sheet, "grimorio_raio_gelo", "sozinho") == ""
    assert fontes.declarar_voto(sheet, "grimorio_centelha", "sozinho")  # não está no deck
    cumprido = turno("lanço Raio de Gelo no guarda", sheet, intent=TECNICA)
    assert any("Voto cumprido" in l for l in cumprido["linhas"])
    world = mundo()
    world["inimigos"].append({"id": "b", "nome": "Bandido", "vida": 10, "vidaMax": 10, "ca": 10, "ativo": True})
    quebrado = turno("lanço Raio de Gelo no guarda", sheet, world=world, intent=TECNICA)
    assert any("Voto quebrado" in l for l in quebrado["linhas"])
    depois = turno("lanço Raio de Gelo no guarda", sheet, world=quebrado["mundo"], intent=TECNICA, seed="s2")
    assert "está apagada" in depois["linhas"][-1]


# ---------------------------------------------------------------- Pacto do Avesso

def test_pacto_sem_pe_com_marca_e_favor_na_terceira():
    sheet = ficha("pacto", deck=["grimorio_raio_gelo"], marcas={"pacto": {"total": 2, "historico": []}})
    res = turno("lanço Raio de Gelo no guarda pelo pacto", sheet, intent=TECNICA)
    assert res["mundo"]["pe"] == 10
    assert usos.marcas(res["sheet"], "pacto") == 3 and res["sheet"]["favorPendente"] is True
    assert any("cobra" in l for l in res["linhas"])


def test_sem_a_fonte_pacto_paga_pe():
    res = turno("lanço Raio de Gelo no guarda pelo pacto", ficha(deck=["grimorio_raio_gelo"]), intent=TECNICA)
    assert res["mundo"]["pe"] == 8


# ---------------------------------------------------------------- Despertar

def test_despertar_so_abaixo_de_25_e_uma_vez():
    sheet = ficha("despertar")
    cedo = turno("desperto", sheet)
    assert "abaixo de 25%" in cedo["linhas"][0]
    res = turno("desperto", sheet, world=mundo(vida=5))
    assert res["mundo"]["despertarRodadas"] == 3
    ataque = turno("ataco o guarda", sheet, world=res["mundo"], intent=ATAQUE, seed="a")
    assert ataque["rolagem"]["modo"] == "vantagem"
    again = turno("desperto", sheet, world=res["mundo"], seed="b")
    assert "já veio" in again["linhas"][-1]


def test_despertar_termina_em_exausto():
    world = mundo(vida=5, despertarRodadas=1)
    res = turno("observo", ficha("despertar"), world=world)
    assert cond.tem(res["mundo"], "exausto")
    assert any("Exausto" in l for l in res["linhas"])


# ---------------------------------------------------------------- Marca de Linhagem

def test_linhagem_preve_um_ataque_por_missao():
    sheet = ficha("linhagem")
    assert reacoes.conhecidas(sheet)[0][0] == "prever_ataque"
    for i in range(200):
        res = turno("ataco o guarda", sheet, intent=ATAQUE, seed=f"l{i}")
        previsto = [l for l in res["linhas"] if "Marca de Linhagem" in l]
        if previsto:
            assert "não entra" in previsto[0]
            assert reacoes.disponivel(res["mundo"] | {"reacaoUsada": False}, sheet, "ao_ser_atingido") is None
            return
    raise AssertionError("nenhum acerto do inimigo nas sementes")


def test_linhagem_ve_ilusao():
    world = mundo(ilusaoAtiva=True, inimigos=[])
    res = turno("procuro a ilusão", ficha("linhagem"), world=world,
                intent={"tipo": "pericia", "intencao": "investigar", "pericia": "percepcao", "atributo": "percepcao"})
    assert res["rolagem"]["modo"] == "vantagem"


# ---------------------------------------------------------------- Arma de Nome

def test_arma_de_nome_libera_uma_vez():
    sheet = ficha("arma_de_nome", classeId="espadachim", armaNome="Ventania")
    res = turno("libero a arma", sheet)
    assert "Ventania" in res["linhas"][0] and res["mundo"]["liberacaoRodadas"] == 3
    assert "já foi usada" in turno("libero a arma", sheet, world=res["mundo"], seed="x")["linhas"][-1]
    assert fontes.dado_liberado(6) == 10 and fontes.dado_liberado(12) == 12


# ---------------------------------------------------------------- Eco Invocado

def test_eco_luta_tres_rodadas():
    sheet = ficha("invocacao")
    res = turno("invoco um eco", sheet)
    assert res["mundo"]["pe"] == 6 and res["mundo"]["aliados"][0]["rodadas"] == 3
    ataque = turno("ataco o guarda", sheet, world=res["mundo"], intent=ATAQUE, seed="e")
    assert any(l.startswith("👻 Eco ataca") for l in ataque["linhas"])
    assert ataque["mundo"]["aliados"][0]["rodadas"] == 2


def test_eco_sem_pe():
    assert "PE insuficiente" in turno("invoco um eco", ficha("invocacao"), world=mundo(pe=2, energia=2))["linhas"][0]


# ---------------------------------------------------------------- Afinidade

def test_afinidade_soma_no_elemento():
    sheet = ficha("afinidade", deck=["grimorio_raio_gelo"], elementoAfinidade="frio")
    for i in range(50):
        res = turno("lanço Raio de Gelo no guarda", sheet, intent=TECNICA, seed=f"f{i}")
        if res["rolagem"]["resultado"] == "sucesso":
            assert "afinidade +2" in " ".join(res["linhas"])
            return
    raise AssertionError


# ---------------------------------------------------------------- Território

def test_territorio_duas_rodadas_e_uma_vez():
    sheet = ficha("territorio")
    assert "Escolha a regra" in turno("meu território", sheet)["linhas"][0]
    res = turno("meu território: luz", sheet)
    assert res["mundo"]["territorioRodadas"] == 2
    ataque = turno("ataco o guarda", sheet, world=res["mundo"], intent=ATAQUE, seed="t")
    assert ataque["rolagem"]["modo"] == "vantagem"
    assert "já foi usado" in turno("meu território: ruído", sheet, world=ataque["mundo"], seed="u")["linhas"][-1]


# ---------------------------------------------------------------- Forja do Preço

def test_forja_com_runas_e_sem_material():
    sheet = ficha("troca_equivalente")
    res = turno("forjo uma alavanca", sheet, world=mundo(inimigos=[]))
    assert res["mundo"]["runas"] == 30 and res["mundo"]["vantagemProximoTeste"] == "uma alavanca"
    teste = turno("forço a porta", sheet, world=res["mundo"],
                  intent={"tipo": "pericia", "intencao": "forcar", "pericia": "atletismo", "atributo": "forca"}, seed="p")
    assert teste["rolagem"]["modo"] == "vantagem" and "vantagemProximoTeste" not in teste["mundo"]
    pobre = turno("transmuto uma corda", sheet, world=mundo(runas=0, inimigos=[]))
    assert pobre["mundo"]["vidaMax"] == 18 and usos.marcas(pobre["sheet"], "forja") == 1


def test_forja_nao_cabe_em_combate():
    assert "no meio do combate" in turno("forjo uma lança", ficha("troca_equivalente"))["linhas"][0]


# ---------------------------------------------------------------- Rito do Sino

def test_rito_do_sino_fora_de_combate():
    sheet = ficha("ritual")
    assert "não cabe" in turno("faço o rito do sino de proteção", sheet)["linhas"][0]
    res = turno("faço o rito do sino de proteção", sheet, world=mundo(inimigos=[]))
    assert res["mundo"]["vidaTemp"] == 5
    assert turno("faço o rito do sino de passagem", sheet, world=mundo(inimigos=[]))["mundo"]["ritoPassagem"] is True
    assert "não conhece" in turno("faço o rito do sino de proteção", ficha(), world=mundo(inimigos=[]))["linhas"][0]


# ---------------------------------------------------------------- Chamado do Poço

def _com_objetivos(sheet, *ids):
    """Ficha com os objetivos de hoje já sorteados (o sorteio tem testes próprios em test_chamado_do_poco.py)."""
    from app.engine import chamado

    sheet["chamadoDia"] = {"dia": chamado.hoje(), "feitos": [], "objetivos": list(ids)}
    return sheet


def test_chamado_do_poco_um_xp_por_objetivo_por_dia():
    from app.engine import chamado

    sheet = _com_objetivos(ficha(deck=["grimorio_raio_gelo"]), "vencer", "tecnica", "pocao")
    res = turno("lanço Raio de Gelo no guarda", sheet, intent=TECNICA)
    assert res["sheet"]["xpChamadoPendente"] == chamado.xp_por_objetivo(sheet) == 18  # nível 1: rank E (Fase 1e)
    de_novo = turno("lanço Raio de Gelo no guarda", res["sheet"], world=res["mundo"], intent=TECNICA, seed="z")
    assert de_novo["sheet"]["xpChamadoPendente"] == 18  # mesmo objetivo, mesmo dia (Fase 1e)
    painel = fontes.chamado_do_dia(de_novo["sheet"])
    assert [o["id"] for o in painel["objetivos"] if o["feito"]] == ["tecnica"]


def test_chamado_conta_inimigo_vencido():
    world = mundo()
    world["inimigos"][0]["vida"] = 1
    for i in range(50):
        res = turno("ataco o guarda", _com_objetivos(ficha(), "vencer", "tecnica", "pocao"), world=world, intent=ATAQUE, seed=f"v{i}")
        if res["mundo"]["inimigos"][0]["vida"] == 0:
            assert any("Vença um inimigo" in l for l in res["linhas"])
            return
    raise AssertionError


def test_nomes_das_fontes_sem_termo_proibido_e_sem_mar():
    from app.termos import termos_proibidos

    mar = {"sal", "maré", "mar", "farol", "convés", "gaivota", "porto", "cais", "onda", "náufrago"}
    for fonte in fontes.FONTES.values():
        assert termos_proibidos(fonte["nome"] + " " + fonte["regra"] + " " + fonte["descricao"]) == []
        assert not set(fonte["nome"].casefold().split()) & mar


# ---------------------------------------------------------------- API da aba Técnicas

import httpx  # noqa: E402

from app.config import Settings  # noqa: E402
from app.factory import create_app  # noqa: E402


@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.mark.asyncio
async def test_aba_tecnicas_mostra_fontes_chamado_e_aceita_voto(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "maga", "senha": "segredo"})).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Lia", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
                "classe": "grimorista", "raca": "humano", "via": "grimorio",
                "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
                "bonusOrigem": {"agilidade": 2, "vigor": 1}}
        cid = (await client.post("/api/personagens", headers=headers, json=body)).json()["id"]
        estado = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=headers)).json()
        ids = [f["id"] for f in estado["fontes"]]
        assert ids[0] == "folego" and ids[-1] == "missoes_diarias"  # no meio, a fonte do kit do arquétipo
        assert len(estado["chamado"]["objetivos"]) == 3 and estado["votos"] is None
        await client.post(f"/api/personagens/{cid}/deck", headers=headers, json={"tecnicas": ["grimorio_raio_gelo"]})
        sem_fonte = await client.post(f"/api/personagens/{cid}/tecnicas/voto", headers=headers,
                                      json={"tecnica": "grimorio_raio_gelo", "restricao": "sozinho"})
        assert sem_fonte.status_code == 400
        store = app.state.store
        user_id = store.user_by_token(token).id
        personagem = store.get_character(user_id, cid)
        personagem.sheet = {**personagem.sheet, "fontes": ["voto"]}
        store.update_character(personagem)
        ok = await client.post(f"/api/personagens/{cid}/tecnicas/voto", headers=headers,
                               json={"tecnica": "grimorio_raio_gelo", "restricao": "sozinho"})
        assert ok.status_code == 200 and ok.json()["tecnicas"]["votos"] == {"grimorio_raio_gelo": "sozinho"}


def test_nome_do_oponente_nao_dispara_o_despertar():
    """Relato da Sasa na ranqueada (13/12): o oponente se chamava "Guerreiro do Despertar" e "ataco o Guerreiro do
    Despertar" virava o Despertar de quem atacava. O nome de quem está na cena não dispara fonte."""
    world = mundo(vida=5)
    world["inimigos"][0]["nome"] = "Guerreiro do Despertar"
    res = turno("ataco o Guerreiro do Despertar", ficha("despertar"), world=world, intent=ATAQUE, seed="g")
    assert not res["mundo"].get("despertarRodadas")
    assert res["rolagem"]["tipo"] == "ataque"
