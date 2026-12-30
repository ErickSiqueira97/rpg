"""Cartão 345 (Quati, 30/12, caça solo A–S, Longa Geada): o narrador "perdeu o fio" de novo depois do #746.

Caso exato: na Orla do bosque, com a matilha por romper, a frase livre "ataco golpe direto" virou o atalho para o chefe
com o nome dele na tela; a matilha sumiu; Gerlo some e reaparece; o objetivo seguiu "em falta" depois do golpe que
acertou. Uma raiz só: o motor resolvia a ação livre contra listas globais (todos os inimigos, ``locais`` fixos) e
não lia o crédito ``teste_do_motor`` do molde. Fase: docs/fases/fase-cartao345-narrador-fio.md.

Sem rede e sem IA: o ponta a ponta pela API com o narrador roteirizado da Longa Geada (tests/test_geada_conclusao.py).
Na main e3406a2e, os testes da API, da conversão e da baixa reprovam; os guardas passam nos dois lados."""

from __future__ import annotations

import httpx
import pytest
import yaml

from app.config import Settings
from app.engine import acao_vida, npcs, objetos
from app.engine.passo_da_cena import chefe_longe, credita_passo, golpe_no_passo
from app.factory import create_app
from app.mapas import pontos_da_missao
from app.missions import CATALOG
from app.story import initial_world
from tests.test_geada_conclusao import MISSAO, PASSOS, SPOILERS, NarradorRoteirizado, _heroi, _p, d20_em_15  # noqa: F401

FRASE = "ataco golpe direto"
GOLPE = {"tipo": "ataque", "atributo": "forca", "pericia": "", "dificuldade": "medio"}
GERLO_EM_CENA = "Gerlo Cardo, o lenhador-guia (em cena)"


def _passos(alvo: str = ""):
    """O árbitro do caso: ataque de Força, com o alvo que a IA quiser preencher. O narrador NÃO manda marcos."""
    teste = {**GOLPE, **({"alvo": alvo} if alvo else {})}
    sem_marcos = [(chave, t, {k: v for k, v in e.items() if k != "marcos"} if chave == "ponte de gelo com" else e, c)
                  for chave, t, e, c in PASSOS]
    return [("golpe direto", teste, {}, "Você avança com um golpe direto contra os lobos."), *sem_marcos]


async def _na_orla(client, app, usuario):
    token = (await client.post("/api/cadastro", json={"usuario": usuario, "senha": "segredo1"})).json()["token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    ficha = {"nome": "Quati", "origem": "Porto", "arquetipo": "Errante", "conceito": "caçador da serra",
             "atributos": {n: 6 for n in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    pid = (await client.post("/api/personagens", headers=h, json=ficha)).json()["id"]
    saga = (await client.post("/api/sagas", headers=h, json={"personagemId": pid, "roteiroId": MISSAO})).json()
    url = f"/api/sagas/{saga['id']}/turnos"
    prompts: list[str] = []

    async def agir(corpo):
        r = await client.post(url, headers=h, json=corpo if isinstance(corpo, dict) else {"texto": corpo})
        assert r.status_code == 200, r.text
        _rota, mensagens = app.state.gateway.calls[-1]
        prompts.append("\n".join(str(m.get("content") or "") for m in mensagens))
        return r.json()

    def seguir(mundo):
        return next(n["acao"]["texto"] for n in mundo["mapa"]["nos"] if (n.get("acao") or {}).get("tipo") == "seguir")

    j = await agir({"abertura": True})
    j = await agir(seguir(j["mundo"]))
    assert j["mundo"]["local"] == "Orla do bosque na bruma"
    return agir, seguir, prompts, j["mundo"]


def _app(tmp_path, alvo=""):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    app.state.narrator.gateway = app.state.gateway = NarradorRoteirizado(_passos(alvo))
    return app


def _chefe(mundo):
    return next(e for e in mundo["inimigos"] if e.get("final"))


def _sem_spoiler(texto, onde):
    baixo = str(texto or "").lower()
    for termo in SPOILERS:
        assert termo not in baixo, f"spoiler {termo!r} em {onde}: {texto!r}"


# --------------------------------------------------------------- o caso exato, pela API


@pytest.mark.asyncio
@pytest.mark.parametrize("alvo", ["", "lobos da matilha", "Rimo-Pardo"])
async def test_golpe_livre_na_orla_e_o_teste_da_matilha_sem_atalho_nem_spoiler(tmp_path, d20_em_15, alvo):
    app = _app(tmp_path, alvo)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        agir, _seguir, _prompts, _mundo = await _na_orla(client, app, "quati_345")
        j = await agir(FRASE)
        mundo = j["mundo"]
        _sem_spoiler(j["narrativa"], "a tela do golpe")  # antes: "🧭 Atalho direto a Rimo-Pardo…"
        assert "🎲 Atletismo" in j["narrativa"] and not mundo.get("atalhoChefeAvisado")
        chefe = _chefe(mundo)
        assert chefe["vida"] == chefe["vidaMax"] and not chefe.get("ativo"), chefe
        assert not any((n.get("nome") or "") == chefe["nome"] for n in mundo.get("npcs") or [])
        # A baixa, no mesmo turno, sem o narrador mandar o marco.
        assert mundo["progressoConclusao"]["matilhaRepelida"] is True
        assert (mundo.get("dicaPendente") or {}).get("marco") != "matilhaRepelida"
        # O segundo golpe, com a matilha já rompida: nada a atacar ali, e o chefe segue longe e sem nome.
        j = await agir(FRASE)
        _sem_spoiler(j["narrativa"], "o golpe sem alvo")
        assert "Não há inimigo ao seu alcance aqui" in j["narrativa"]
        assert not _chefe(j["mundo"]).get("ativo") and j["mundo"]["vida"] == j["mundo"]["vidaMax"]
    app.state.store.close()


@pytest.mark.asyncio
async def test_quem_nomeia_o_chefe_segue_no_atalho(tmp_path, d20_em_15):
    """Guarda: o atalho declarado (o jogador escreve o nome do chefe) continua com aviso e custo (Fase 2, item 16)."""
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        agir, _seguir, _prompts, _mundo = await _na_orla(client, app, "quati_345b")
        j = await agir("Ataco Rimo-Pardo com um golpe direto.")
        assert j["mundo"].get("atalhoChefeAvisado") is True
        assert j["mundo"]["progressoConclusao"]["matilhaRepelida"] is False
    app.state.store.close()


@pytest.mark.asyncio
async def test_o_guia_acompanha_da_abertura_ao_altar_e_a_missao_conclui(tmp_path, d20_em_15):
    """A sessão inteira do caso: o golpe na matilha, a ponte sem o narrador marcar, Gerlo presente em toda cena e a
    missão concluída com o chefe derrubado no lugar dele."""
    app = _app(tmp_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        agir, seguir, prompts, mundo = await _na_orla(client, app, "quati_345c")
        assert all(GERLO_EM_CENA in p for p in prompts), "o guia sumiu na abertura ou na orla"
        mundo = (await agir(FRASE))["mundo"]
        assert mundo["progressoConclusao"]["matilhaRepelida"] is True
        mundo = (await agir(seguir(mundo)))["mundo"]
        mundo = (await agir("Cruzo o lago gelado pelo meio, testando o gelo."))["mundo"]
        mundo = (await agir(seguir(mundo)))["mundo"]
        assert mundo["local"] == "Ponte de gelo da Garganta Branca"
        mundo = (await agir("Atravesso a ponte de gelo com cuidado, segurando as cordas."))["mundo"]
        assert mundo["progressoConclusao"]["gargantaVencida"] is True  # o narrador não mandou o marco
        mundo = (await agir("Observo as botas de Gerlo."))["mundo"]
        mundo = (await agir("Examino as pegadas na neve depois da garganta."))["mundo"]
        assert mundo["progressoConclusao"]["marcasNoChao"] is True
        mundo = (await agir(seguir(mundo)))["mundo"]
        assert mundo["local"] == "Clareira do Altar de Gelo"
        for _ in range(6):
            if mundo["progressoConclusao"]["cervoSuperado"]:
                break
            mundo = (await agir("Ataco Rimo-Pardo com a espada."))["mundo"]
        assert mundo["progressoConclusao"]["cervoSuperado"] is True
        assert "dicaPendente" not in mundo and (mundo.get("decisaoFinal") or {}).get("ativa") is True
        assert all(GERLO_EM_CENA in p for p in prompts), "o guia sumiu em alguma cena"
    app.state.store.close()


# --------------------------------------------------------------- motor puro: outras cenas e outras missões


def _no_passo(missao: str, marco: str) -> dict:
    world = initial_world(_heroi(), CATALOG[missao])
    world["local"] = next(p["nome"] for p in pontos_da_missao(missao) if p["id"] == f"obj-{marco}")
    return world


@pytest.mark.parametrize("missao,marco", [
    (MISSAO, "gargantaVencida"),
    ("minas-do-rei-sem-sombra", "tuneisVivos"),
    ("caverna-dos-cogumelos-cantores", "esporosDaEntrada"),
])
def test_golpe_no_passo_de_obstaculo_e_o_teste_do_passo(missao, marco):
    world = _no_passo(missao, marco)
    world["progressoConclusao"].update({k: True for k in _antes_de(world, marco)})
    intent = golpe_no_passo(world, FRASE, dict(GOLPE))
    assert intent["tipo"] == "pericia" and intent["marcoTentado"] == marco, intent


def _antes_de(world: dict, marco: str) -> list[str]:
    """Os marcos anteriores (a escolha da Geada trava a garganta até a travessia)."""
    from app.desfecho import _marcos

    ids = [m["id"] for m in _marcos(world)]
    return ids[:ids.index(marco)]


@pytest.mark.parametrize("missao,marco", [("minas-do-rei-sem-sombra", "mineirosSemSombra"),
                                          ("caverna-dos-cogumelos-cantores", "aldeoesEncantados")])
def test_golpe_no_passo_social_nao_vira_teste_nem_puxa_o_chefe(missao, marco):
    world = _no_passo(missao, marco)
    world["progressoConclusao"].update({k: True for k in _antes_de(world, marco)})
    assert golpe_no_passo(world, FRASE, dict(GOLPE)) == GOLPE
    alvo, linhas = acao_vida._combat_target(world, dict(GOLPE), npcs._fold(FRASE))
    assert alvo is None and linhas == ["Não há inimigo ao seu alcance aqui. Nada foi rolado."]


def test_no_lugar_do_chefe_o_golpe_comeca_a_luta():
    """Guarda: na Clareira, o cervo está ao alcance e "ataco golpe direto" é o golpe nele, como antes."""
    world = _no_passo(MISSAO, "cervoSuperado")
    chefe = next(e for e in world["inimigos"] if e.get("final"))
    assert not chefe_longe(world, chefe, npcs._fold(FRASE))
    world["progressoConclusao"].update({k: True for k in _antes_de(world, "cervoSuperado")})
    assert golpe_no_passo(world, FRASE, dict(GOLPE)) == GOLPE


def test_golpe_em_npc_presente_nao_vira_teste_do_passo():
    """Atacar o guia não é romper a matilha: fica com a confirmação de ataque a NPC (app/engine/intencao.py)."""
    world = _no_passo(MISSAO, "matilhaRepelida")
    assert golpe_no_passo(world, "ataco Gerlo com um golpe direto", dict(GOLPE))["tipo"] == "ataque"


def test_a_baixa_do_teste_do_motor_e_so_do_passo_e_so_com_sucesso():
    world = _no_passo(MISSAO, "matilhaRepelida")
    vencido = {"tipo": "teste", "resultado": "sucesso", "pericia": "atletismo", "marcoTentado": "matilhaRepelida"}
    aceito: dict = {}
    credita_passo(world, FRASE, aceito, {"testes": []}, False)  # sem teste vencido (falha): nada
    assert aceito == {}
    credita_passo(world, FRASE, aceito, {"testes": [vencido]}, True)  # a abertura não cumpre passo
    assert aceito == {}
    credita_passo(world, FRASE, aceito, {"testes": [vencido]}, False)
    assert aceito == {"matilhaRepelida": True}
    # O marco das marcas credita por pista_identificada (cartão 321): o teste do motor não o fecha.
    world["progressoConclusao"].update({k: True for k in _antes_de(world, "marcasNoChao")})
    aceito = {}
    credita_passo(world, "Leio as marcas no chão", aceito,
                  {"testes": [{**vencido, "pericia": "sobrevivencia", "marcoTentado": "marcasNoChao"}]}, False)
    assert aceito == {}


def test_o_guia_esta_em_cena_em_todo_lugar_e_sai_so_pela_fuga():
    world = initial_world(_heroi(), CATALOG[MISSAO])
    gerlo = npcs.atores(world)[0]
    for lugar in ("Casa das candeias", "Orla do bosque na bruma", "Campo de neve funda", "Clareira do Altar de Gelo"):
        world["local"] = lugar
        assert npcs.em_cena(gerlo, world) and "Gerlo Cardo, o lenhador-guia" in objetos.npcs_presentes(world), lugar
    gerlo["fugiu"] = True
    assert not npcs.acompanha(gerlo) and "Gerlo Cardo, o lenhador-guia" not in objetos.npcs_presentes(world)


# --------------------------------------------------------------- o importador: a mesma contradição não volta


def test_importador_recusa_npc_na_abertura_fora_dos_locais():
    from scripts.gerador import entrada

    with open(f"scripts/gerador/entradas/{MISSAO}.yaml", encoding="utf-8") as f:
        e = yaml.safe_load(f)
    gerlo = e["npcs"][0]
    erros: list[str] = []
    entrada._ator_na_abertura(e, gerlo, 0, erros)
    assert erros == []
    sem = {k: v for k, v in gerlo.items() if k != "acompanha"}
    entrada._ator_na_abertura(e, sem, 0, erros)
    assert erros and "a abertura põe Gerlo em cena" in erros[0]
    erros = []
    entrada._ator_na_abertura(e, {**sem, "locais": [*sem["locais"], "casa das candeias"]}, 0, erros)
    assert erros == []
    erros = []
    entrada._ator({**gerlo, "acompanha": "sim"}, 0, set(), erros)
    assert any("acompanha é true ou false" in x for x in erros)


def test_chefe_longe_chamado_pelo_nome_real_vem_ao_atalho():
    """Guarda (jornada da Guilda, Recado do Cinzário): "Ataco Arquivista Chamuscado" no Balcão chama o Vulto de luvas
    queimadas, que fica na Tocaia. Quem escreve um nome do chefe vai até ele; o golpe sem nome, não."""
    from app.rotina import ROTINAS

    world = initial_world(_heroi(), ROTINAS["rotina-recado-cinzario-d"])
    chefe = next(e for e in world["inimigos"] if e.get("final"))
    assert not chefe_longe(world, chefe, npcs._fold("Ataco Arquivista Chamuscado com a espada."))
    assert not chefe_longe(world, chefe, npcs._fold("Ataco o vulto de luvas queimadas."))
    assert chefe_longe(world, chefe, npcs._fold(FRASE))
