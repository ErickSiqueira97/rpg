"""Fim de missão sem palavra mágica (feedback do Gustavo #3, app/desfecho.py).

Sem rede e sem chamada de IA: o narrador da API é o falso (Settings(fake=True)) e o resto é motor puro."""

import json

import httpx
import pytest

from conftest import farol_sem_atores  # noqa: E402
from app import desfecho
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.missions import SAL
from app.story import Character, format_world, initial_world, validate_narrator_patch

ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
SEM_PROGRESSO = {"testes": [], "inimigoCaiu": False}

# Causa 1 do prompt: frases ditas com os outros marcos do Sal cumpridos.
FRASES_QUE_DEVEM_DECIDIR = [
    "Devolvo o livro à guilda",
    "Queimo o livro-caixa",
    "Entrego tudo à guarda",
    "Levo o caderno de volta para Odete",
    "Dou por encerrada a investigação",
]
# Antes: só as duas primeiras fechavam (verbo + palavra do rótulo).
FECHAVAM_ANTES = {"Devolvo o livro à guilda", "Queimo o livro-caixa"}


def _hero():
    return Character("c", "u", "Rizzo", "Porto", "cacador", "", ATTRS, ensure_level_one_marks(blank_sheet("cacador", ATTRS)))


def _sal(desfecho_ligado=True):
    world = initial_world(_hero(), SAL)
    world["progressoConclusao"]["ladraoIdentificado"] = True
    if desfecho_ligado:
        world["progressoConclusao"]["suspeitoVencido"] = True
    return world


def _decide(world, texto):
    patch, updates = validate_narrator_patch(world, {}, texto, progresso=SEM_PROGRESSO)
    return patch.get("objetivoStatus") == "concluida" and bool((updates.get("marcos") or {}).get("destinoDoLivro"))


# --------------------------------------------------------------- (1) as 5 frases, antes e depois


@pytest.mark.parametrize("frase", FRASES_QUE_DEVEM_DECIDIR)
def test_no_desfecho_qualquer_verbo_de_decisao_fecha_a_missao(frase):
    assert _decide(_sal(), frase)


@pytest.mark.parametrize("frase", FRASES_QUE_DEVEM_DECIDIR)
def test_antes_so_fechava_com_a_palavra_do_rotulo(frase, monkeypatch):
    # A regra antiga (verbo + palavra do rótulo) continua lá embaixo; sem o reconhecimento do desfecho,
    # as 3 frases do Gustavo não fecham. É a reprodução do bug.
    monkeypatch.setattr(desfecho, "decisao_no_desfecho", lambda world, texto: False)
    assert _decide(_sal(), frase) is (frase in FECHAVAM_ANTES)


@pytest.mark.parametrize("frase", ["devo entregar o livro?", "Devolvo o livro à guilda?", "Ataco o comparsa e termino com isso"])
def test_pergunta_e_ataque_nao_decidem(frase):
    assert not _decide(_sal(), frase)


def test_fora_do_desfecho_a_regra_antiga_continua():
    # Com o contrabandista de pé, nem a frase certa fecha; e a genérica não vira decisão em lugar nenhum.
    world = _sal(desfecho_ligado=False)
    assert not desfecho.em_desfecho(world)
    assert not _decide(world, "Entrego tudo à guarda")
    assert not _decide(world, "Devolvo o livro à guilda")


def test_chips_do_desfecho_decidem_em_todos_os_roteiros():
    # Cada saída mostrada na tela fecha a missão quando tocada, em qualquer roteiro com marco final.
    import app.missions as M
    from app.rotina import ROTINAS
    from app.sagas import ATOS

    roteiros = [s for s in {**M.CATALOG, **ROTINAS, **ATOS}.values() if any(m[2] == "final" for m in s.markers)]
    assert len(roteiros) > 100
    for roteiro in roteiros:
        world = initial_world(_hero(), roteiro)
        for chave, _rotulo, tipo in roteiro.markers:
            if tipo != "final":
                world["progressoConclusao"][chave] = True
        assert desfecho.em_desfecho(world), roteiro.id
        chips = desfecho.publico(world)["opcoes"]
        assert 3 <= len(chips) <= 4, roteiro.id
        for chip in chips:
            patch, _ = validate_narrator_patch(world, {}, chip["texto"], progresso=SEM_PROGRESSO)
            assert patch.get("objetivoStatus") == "concluida", (roteiro.id, chip)


def test_opcoes_declaradas_no_roteiro_do_sal():
    rotulos = [o["rotulo"] for o in desfecho.publico(_sal())["opcoes"]]
    assert rotulos == ["Devolver o livro à Guilda do Sal", "Entregar o livro à guarda", "Queimar o livro-caixa",
                       "Usar os segredos do livro"]


def test_opcoes_derivadas_do_rotulo():
    assert desfecho._objeto_do_rotulo("Destino do livro de contas decidido") == "o livro de contas"
    assert desfecho._objeto_do_rotulo("Destino de Ilka decidido") == "Ilka"
    world = {"roteiroId": "x", "marcosConclusao": [{"id": "f", "rotulo": "Destino de Ilka decidido", "tipo": "final"}]}
    assert desfecho.opcoes(world)[1] == "Deixar Ilka partir"
    world["marcosConclusao"][0]["rotulo"] = "Destino do pêndulo mestre decidido"
    assert desfecho.opcoes(world) == ["Entregar o pêndulo mestre a quem me contratou", "Guardar o pêndulo mestre comigo",
                                      "Destruir o pêndulo mestre"]


# --------------------------------------------------------------- (2) a fase de desfecho liga e desliga


def test_fase_de_desfecho_liga_conta_e_desliga():
    antes = _sal(desfecho_ligado=False)
    depois = json.loads(json.dumps(antes))
    desfecho.atualizar(depois, antes)
    assert "fase" not in depois and "turnosDesfecho" not in depois

    depois["progressoConclusao"]["suspeitoVencido"] = True  # o turno superou o contrabandista
    desfecho.atualizar(depois, antes)
    assert depois["fase"] == "desfecho" and depois["turnosDesfecho"] == 0

    for esperado in (1, 2, 3):  # turnos no desfecho sem decidir
        anterior = json.loads(json.dumps(depois))
        desfecho.atualizar(depois, anterior)
        assert depois["turnosDesfecho"] == esperado

    anterior = json.loads(json.dumps(depois))
    depois["progressoConclusao"]["destinoDoLivro"] = "devolvido"
    depois["objetivoStatus"] = "concluida"
    desfecho.atualizar(depois, anterior)
    assert "fase" not in depois and "turnosDesfecho" not in depois


def test_narrador_recebe_o_desfecho_e_depois_a_ordem_de_perguntar():
    world = _sal()
    world["turnosDesfecho"] = 0
    texto = format_world(world)
    assert "DESFECHO: falta só a decisão final «Destino do livro decidido»" in texto
    assert "Entregar o livro à guarda" in texto and "DESFECHO PARADO" not in texto
    world["turnosDesfecho"] = desfecho.TURNOS_PERGUNTA_DIRETA
    assert "DESFECHO PARADO" in format_world(world)
    assert "DESFECHO" not in format_world(_sal(desfecho_ligado=False))


def test_prompt_tem_a_excecao_do_desfecho():
    from app.story import SYSTEM_PROMPT

    assert "no DESFECHO, apresente a decisão final" in SYSTEM_PROMPT
    assert "Não ofereça listas numeradas" in SYSTEM_PROMPT


def test_tela_recebe_decisao_final_sem_campos_internos():
    from app.engine.npcs import mundo_publico

    world = _sal()
    world.update(fase="desfecho", turnosDesfecho=1)
    publico = mundo_publico(world)
    assert publico["decisaoFinal"]["ativa"] is True and publico["decisaoFinal"]["podeEncerrar"] is False
    assert "fase" not in publico and "turnosDesfecho" not in publico
    marco = next(m for m in publico["marcosConclusao"] if m["id"] == "destinoDoLivro")
    assert marco["como"] == "diga o que o protagonista faz com o livro-caixa"
    assert "decisaoFinal" not in mundo_publico(_sal(desfecho_ligado=False))


# --------------------------------------------------------------- (4) rede de segurança


def test_botao_encerrar_so_com_marcos_narrativo_e_inimigo_cumpridos():
    world = _sal()
    world["turnosDesfecho"] = desfecho.TURNOS_BOTAO_ENCERRAR - 1
    assert not desfecho.pode_encerrar_agora(world)
    world["turnosDesfecho"] = desfecho.TURNOS_BOTAO_ENCERRAR
    assert desfecho.pode_encerrar_agora(world)
    pulando_luta = _sal(desfecho_ligado=False)
    pulando_luta["turnosDesfecho"] = 9
    assert not desfecho.pode_encerrar_agora(pulando_luta)


async def _saga_do_sal(client):
    token = (await client.post("/api/cadastro", json={"usuario": "gustavo", "senha": "segredo"})).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    ficha = {"nome": "Gustavo", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
             "atributos": {nome: 6 for nome in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")}}
    personagem = (await client.post("/api/personagens", headers=headers, json=ficha)).json()
    saga = (await client.post("/api/sagas", headers=headers, json={"personagemId": personagem["id"], "roteiroId": "livro-do-sal"})).json()
    abertura = await client.post(f"/api/sagas/{saga['id']}/turnos", headers=headers, json={"abertura": True})
    assert abertura.status_code == 200
    return token, headers, saga["id"]


def _eventos(resposta) -> dict:
    eventos = {}
    for bloco in resposta.text.split("\n\n"):
        tipo = next((l[7:] for l in bloco.splitlines() if l.startswith("event: ")), "")
        dados = next((l[6:] for l in bloco.splitlines() if l.startswith("data: ")), "")
        if tipo and dados:
            eventos[tipo] = json.loads(dados)
    return eventos


@pytest.mark.asyncio
async def test_encerrar_agora_pela_api_fecha_sem_ia_e_com_o_xp_normal(tmp_path):
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    store = app.state.store
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token, headers, saga_id = await _saga_do_sal(client)
        user = store.user_by_token(token)
        usados_antes = (await client.get("/api/eu", headers=headers)).json()["turnosUsados"]
        url = f"/api/sagas/{saga_id}/turnos"
        json_headers = {**headers, "Accept": "application/json"}
        corpo = {"texto": desfecho.TEXTO_ENCERRAR, "encerrar": True}

        # Sem os marcos (pular a luta): recusado.
        mundo = store.saga_memory(user.id, saga_id)["mundo"]
        mundo["progressoConclusao"]["ladraoIdentificado"] = True
        mundo["turnosDesfecho"] = 9
        store.save_world(user.id, saga_id, mundo)
        assert (await client.post(url, headers=json_headers, json=corpo)).status_code == 409

        # No desfecho, mas só 2 turnos sem decidir: ainda não.
        mundo["progressoConclusao"]["suspeitoVencido"] = True
        mundo["fase"], mundo["turnosDesfecho"] = "desfecho", 2
        store.save_world(user.id, saga_id, mundo)
        assert (await client.post(url, headers=json_headers, json=corpo)).status_code == 409

        # 3º turno: o botão vale. Fecha como concluída, sem gastar turno do dia, com o XP de sempre.
        mundo["turnosDesfecho"] = 3
        store.save_world(user.id, saga_id, mundo)
        resposta = await client.post(url, headers={**headers, "Accept": "text/event-stream"}, json=corpo)
        assert resposta.status_code == 200
        feito = _eventos(resposta)["done"]
        assert feito["objetivoStatus"] == "concluida"
        assert "a história deste contrato termina aqui" in feito["narrativa"]
        assert feito["cota"]["usados"] == usados_antes  # não gastou turno do dia
        final = store.saga_memory(user.id, saga_id)["mundo"]
        assert final["progressoConclusao"]["destinoDoLivro"]
        assert final.get("xpPago") is True and final.get("xpGanho", 0) > 0
        assert "fase" not in final and "turnosDesfecho" not in final

        # Missão encerrada: o botão não fecha de novo (nem paga outra vez).
        assert (await client.post(url, headers=json_headers, json=corpo)).status_code == 409
    store.close()


# --------------------------------------------------------------- (5) encerramento recusado vira contexto


def test_encerramento_recusado_vira_recado_para_o_narrador():
    antes = _sal(desfecho_ligado=False)
    patch, updates = validate_narrator_patch(antes, {"objetivoStatus": "concluida"}, "olho em volta", progresso=SEM_PROGRESSO)
    assert updates.get("encerramentoRecusado")
    depois = json.loads(json.dumps(antes))
    desfecho.atualizar(depois, antes, updates)
    assert depois["faltaParaEncerrar"] == ["Suspeito superado", "Destino do livro decidido"]
    texto = format_world(depois)
    assert "ENCERRAMENTO RECUSADO no turno anterior" in texto and "Suspeito superado" in texto
    # Painel: o marco pendente diz "Falta".
    from app.engine.npcs import mundo_publico

    assert mundo_publico(depois)["decisaoFinal"]["falta"] == ["Suspeito superado", "Destino do livro decidido"]
    # No turno seguinte, sem nova recusa, o recado sai.
    seguinte = json.loads(json.dumps(depois))
    desfecho.atualizar(seguinte, depois, {})
    assert "faltaParaEncerrar" not in seguinte


# --------------------------------------------------------------- marco narrativo sem beco (item D)


def _resolver(world, acao):
    return resolve_action(character=_hero(), world=world, action=acao, intent={"tipo": "nenhum", "intencao": "nenhum"},
                          seed="d", mode="missao", profile="normal", abertura=False, now=0)


def test_marco_narrativo_citado_sem_teste_ganha_o_teste_da_pericia():
    world = initial_world(_hero(), farol_sem_atores())
    res = _resolver(world, "Examino o mecanismo do farol procurando a causa")
    rolagem = res["rolagem"] or {}
    assert rolagem.get("tipo") == "teste" and rolagem.get("pericia") == "investigacao"


@pytest.mark.parametrize("acao", ["subo a escada do farol", "o que causa a luz do farol?", "olho em volta"])
def test_acao_que_so_cita_o_objeto_ou_pergunta_nao_vira_teste(acao):
    world = initial_world(_hero(), farol_sem_atores())
    assert _resolver(world, acao)["rolagem"] is None


def test_marco_cumprido_ou_em_combate_nao_forca_teste():
    world = initial_world(_hero(), farol_sem_atores())
    world["progressoConclusao"]["causaDescoberta"] = True
    assert _resolver(world, "Examino o mecanismo do farol procurando a causa")["rolagem"] is None
