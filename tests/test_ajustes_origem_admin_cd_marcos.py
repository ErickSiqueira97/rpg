"""Ajustes de dez/2026: /admin/, CD pelo rótulo, marcos só com progresso real, inimigo final sem
dano 0, ferimento só com PV perdido e três ajustes de tela. A troca de origem tem teste em
tests/js/criacao-origem.test.mjs e o aviso que não cobre o "Usar" em tests/js/aviso-nao-cobre-usar.test.mjs."""

import json
from pathlib import Path

import httpx
import pytest

from conftest import farol_sem_atores  # noqa: E402
from app.catalog import ensure_level_one_marks
from app.config import Settings
from app.engine.resolve import aviso_caido, parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.factory import create_app
from app.memory import narra_ferimento, validar
from app.missions import SAL, STARTER, format_script
from app.narrator import ARBITER_PROMPT
from app.story import (
    Character,
    apply_engine_updates,
    apply_patch,
    initial_world,
    progresso_do_turno,
    validate_narrator_patch,
)

RAIZ = Path(__file__).resolve().parent.parent
ATTRS = {"forca": 14, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _hero(classe="cacador", attrs=None):
    attrs = attrs or ATTRS
    return Character("c", "u", "Rizzo", "Porto", classe, "", attrs, ensure_level_one_marks(blank_sheet(classe, attrs)))


def _agir(world, action, intent, seed="s", hero=None):
    return resolve_action(character=hero or _hero(), world=json.loads(json.dumps(world)), action=action, intent=intent,
                          seed=seed, mode="missao", profile="normal", abertura=False, now=0)


def _intent(tipo="pericia", pericia="atletismo", dificuldade="medio", alvo="muro"):
    return parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": tipo, "pericia": pericia,
                                                                  "dificuldade": dificuldade, "alvo": alvo}}))


def _turno(world, action, intent, patch, seed="s", hero=None):
    """Um turno inteiro como no narrador: motor resolve, narrador manda o <estado>, motor valida."""
    res = _agir(world, action, intent, seed=seed, hero=hero)
    progresso = progresso_do_turno(res, world)
    locked = res["mundo"]
    clean, updates = validate_narrator_patch(locked, patch, action, progresso=progresso)
    novo = apply_patch(locked, clean)
    for chave in ("progressoConclusao", "inimigos", "recompensaElegivel", "marcosConclusao", "roteiroId"):
        if chave in locked:
            novo[chave] = locked[chave]
    apply_engine_updates(novo, updates)
    return novo, res


# ---------------------------------------------------------------- 2: /admin/ com barra no fim


@pytest.mark.asyncio
async def test_admin_com_barra_abre_o_mesmo_painel_sem_redirect(tmp_path):
    settings = Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, admin_usuarios=("erick",))
    app = create_app(settings)
    # http:// de propósito: como o uvicorn vê o pedido atrás do proxy com TLS.
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://jogo") as client:
        sem_barra = await client.get("/admin")
        com_barra = await client.get("/admin/")
        assert com_barra.status_code == 200, com_barra.headers.get("location")
        assert "location" not in com_barra.headers
        assert com_barra.text == sem_barra.text
        assert com_barra.headers["cache-control"] == "no-store"
        # O painel continua restrito: conta comum leva 403 nos dados, com ou sem barra na página.
        token = (await client.post("/api/cadastro", json={"usuario": "lia", "senha": "segredo"})).json()["token"]
        comum = await client.get("/api/admin/contas", headers={"Authorization": f"Bearer {token}"})
        assert comum.status_code == 403
    app.state.store.close()


# ---------------------------------------------------------------- 3: CD segue o rótulo e varia


DEZ_ACOES = [
    # (ação, perícia, rótulo que o árbitro escolheu, CD esperada)
    ("pulo a poça no beco", "acrobacia", "muito_facil", 5),
    ("subo no caixote para ver o cais", "atletismo", "facil", 10),
    ("procuro pegadas no chão de terra", "sobrevivencia", "facil", 10),
    ("convenço o guarda atento a me deixar passar", "persuasao", "medio", 13),
    ("examino a fechadura boa do baú", "investigacao", "medio", 13),
    ("me escondo do vigia atrás dos sacos", "furtividade", "medio", 13),
    ("escalo o muro molhado sem corda", "atletismo", "dificil", 15),
    ("atravesso a correnteza segurando a caixa", "atletismo", "dificil", 15),
    ("salto entre os telhados em chamas", "acrobacia", "muito_dificil", 20),
    ("desarmo a armadilha armada no escuro", "prestidigitacao", "muito_dificil", 20),
]


def test_cd_de_dez_acoes_segue_o_rotulo_e_varia():
    fraco = _hero(attrs={"forca": 10, "agilidade": 10, "vigor": 10, "percepcao": 10, "intelecto": 10, "essencia": 10})
    vistas = []
    for n, (acao, pericia, rotulo, esperada) in enumerate(DEZ_ACOES):
        res = _agir({"vida": 12, "vidaMax": 12, "condicoes": []}, acao, _intent(pericia=pericia, dificuldade=rotulo),
                    seed=f"cd{n}", hero=fraco)
        assert res["rolagem"] is not None, acao
        vistas.append(res["rolagem"]["cd"])
        assert res["rolagem"]["cd"] == esperada, (acao, rotulo, res["rolagem"]["cd"])
    assert len(set(vistas)) >= 4
    assert vistas.count(10) <= 2  # antes, facil e medio viravam 10 para quem tem bônus +1 ou menos


def test_medio_e_13_mesmo_com_bonus_zero():
    fraco = _hero(attrs={"forca": 10, "agilidade": 10, "vigor": 10, "percepcao": 10, "intelecto": 10, "essencia": 10})
    res = _agir({"vida": 12, "vidaMax": 12, "condicoes": []}, "examino as marcas no muro",
                _intent(pericia="investigacao"), hero=fraco)
    assert res["rolagem"]["mod"] <= 1 and res["rolagem"]["cd"] == 13


def test_prompt_do_arbitro_gradua_o_risco():
    assert "Ação comum com pequeno risco usa facil" in ARBITER_PROMPT
    assert "Perigo claro" in ARBITER_PROMPT and "dificil ou acima" in ARBITER_PROMPT
    assert "não escolha acima de medio" not in ARBITER_PROMPT
    assert "não baixe o rótulo porque ele é fraco" in ARBITER_PROMPT


# ---------------------------------------------------------------- 4: marcos só com progresso real


def test_acoes_triviais_nao_completam_marco_nem_encerram_a_missao():
    world = initial_world(_hero(), farol_sem_atores())
    nenhum = {"tipo": "nenhum", "intencao": "nenhum"}
    triviais = ["vou até o cais", "converso com Maíra", "olho o símbolo da caixa", "subo a escada do farol",
                "pergunto sobre o farol", "abro a porta da torre", "ando até a luz azul", "pego a lanterna"]
    for n, acao in enumerate(triviais):
        world, res = _turno(world, acao, nenhum,
                            {"marcos": {"causaDescoberta": True, "escolhaFinal": "entregou a caixa"},
                             "objetivoStatus": "concluida"}, seed=f"t{n}")
        assert res["rolagem"] is None, acao
    assert world["progressoConclusao"]["causaDescoberta"] is False
    assert world["progressoConclusao"]["escolhaFinal"] == ""
    assert world.get("objetivoStatus") != "concluida"


def test_teste_vencido_completa_o_marco_narrativo():
    world = initial_world(_hero(), farol_sem_atores())
    for n in range(40):
        novo, res = _turno(world, "investigo os registros do faroleiro", _intent(pericia="investigacao", dificuldade="facil"),
                           {"marcos": {"causaDescoberta": True}}, seed=f"inv{n}")
        if res["rolagem"]["resultado"] == "sucesso":
            assert novo["progressoConclusao"]["causaDescoberta"] is True
            return
        assert novo["progressoConclusao"]["causaDescoberta"] is False  # falha não completa
    pytest.fail("nenhum sucesso em 40 rolagens")


def test_progresso_do_turno_conta_combate_vencido():
    antes = {"inimigos": [{"id": "g", "vida": 3}]}
    depois = {"rolagem": {"tipo": "ataque", "resultado": "sucesso"}, "mundo": {"inimigos": [{"id": "g", "vida": 0}]}}
    assert progresso_do_turno(depois, antes)["inimigoCaiu"] is True
    assert progresso_do_turno({"rolagem": None, "mundo": antes}, antes) == {"testes": [], "inimigoCaiu": False}


def test_roteiro_pede_12_a_15_turnos_e_explica_o_progresso_real():
    for missao in (STARTER, SAL):
        assert missao.span == "cerca de 12 a 15 turnos"
        assert "progresso real" in format_script(missao)


# ---------------------------------------------------------------- 5: inimigo final e dano 0


def _guardiao_em_luta():
    world = initial_world(_hero(), STARTER)
    world["inimigos"][0].update({"ativo": True, "zona": "corpo"})
    return world


def test_ataque_que_erra_nao_supera_o_guardiao():
    ataque = parse_intent('{"intencao":"atacar","teste":{"tipo":"ataque","atributo":"forca","alvo":"guardião"}}')
    erros = 0
    for n in range(30):
        world = _guardiao_em_luta()
        world["inimigos"][0]["ca"] = 22
        novo, res = _turno(world, "ataco o guardião", ataque, {"marcos": {"guardiaoDerrotado": True}}, seed=f"a{n}")
        guardiao = novo["inimigos"][0]
        if res["mundo"]["inimigos"][0]["vida"] < guardiao["vidaMax"]:
            continue  # acertou: dano real, o motor decide
        erros += 1
        # Dano 0 + narrador dizendo que o Guardião caiu: nada muda.
        assert guardiao["vida"] == guardiao["vidaMax"]
        assert novo["progressoConclusao"]["guardiaoDerrotado"] is False
        assert not guardiao.get("rendido") and not guardiao.get("superado")
    assert erros >= 5


def test_palavra_pacifica_sem_teste_nao_supera_o_guardiao():
    world = initial_world(_hero(), STARTER)
    world, res = _turno(world, "mostro a caixa ao guardião e peço passagem", {"tipo": "nenhum", "intencao": "nenhum"},
                        {"marcos": {"guardiaoDerrotado": True}})
    assert res["rolagem"] is None
    assert world["progressoConclusao"]["guardiaoDerrotado"] is False


def test_teste_social_vencido_supera_o_guardiao_sem_luta():
    world = initial_world(_hero(), STARTER)
    persuadir = parse_intent('{"intencao":"influenciar","teste":{"tipo":"pericia","pericia":"persuasao",'
                             '"dificuldade":"muito_facil","alvo":"guardião"}}')
    for n in range(40):
        novo, res = _turno(world, "mostro o símbolo da caixa ao guardião e peço passagem", persuadir,
                           {"marcos": {"guardiaoDerrotado": True}}, seed=f"p{n}")
        if res["rolagem"] and res["rolagem"]["resultado"] == "sucesso":
            assert novo["progressoConclusao"]["guardiaoDerrotado"] is True
            assert novo["inimigos"][0]["superado"] is True
            return
    pytest.fail("nenhum sucesso em 40 rolagens")


# ---------------------------------------------------------------- 6: ferimento só com PV perdido


def test_repetir_o_texto_depois_da_falha_nao_repete_o_dano():
    # Fora de combate (bugs v97, item 1: em combate a ação repetida rola de novo e o inimigo age).
    world = initial_world(_hero(), STARTER)
    antigas = ["🎲 Atletismo: 4 + 2 = 6 vs CD 13 — falha", "⚔️ Guardião do Farol te acerta: 5 de dano (perfurante)"]
    world.update({
        "vida": 7, "ultimaAcao": "escalo o muro", "ultimaRolagem": {"resultado": "falha", "tipo": "teste"},
        "ultimaLinhas": antigas,
        "ultimaResolucao": {"linhas": antigas, "rolagem": {"tipo": "teste", "resultado": "falha", "cd": 13},
                            "mesa": {"resumo": {"tipo": "teste"}}},
    })
    res = _agir(world, "escalo o muro", _intent())
    assert res["mundo"]["vida"] == 7
    assert not any("dano" in linha and "sem dano" not in linha for linha in res["linhas"]), res["linhas"]
    assert any("sem dano e sem mudança de PV" in linha for linha in res["linhas"])
    assert res.get("mesa") is None  # nenhum dado rolado de novo
    assert res["rolagem"]["repetida"] is True


@pytest.mark.parametrize("texto", [
    "A lâmina do Guardião te acerta no ombro.",
    "Você é ferido pelo golpe e recua.",
    "Seu braço sangra depois do corte.",
    "Um corte fundo no seu flanco arde.",
])
def test_narracao_de_ferimento_sem_pv_perdido_e_contradicao(texto):
    assert narra_ferimento(texto)
    world = {"vida": 10, "vidaMax": 12}
    problemas = validar(texto, world=world, resolved={"rolagem": None, "linhas": []}, vida_antes=10)
    assert any(p.startswith("VIDA:") for p in problemas)
    # Com PV perdido de verdade, a mesma frase vale.
    assert not any(p.startswith("VIDA:") for p in validar(texto, world={"vida": 6, "vidaMax": 12},
                                                         resolved={"rolagem": None, "linhas": []}, vida_antes=10))


def test_golpe_evitado_nao_conta_como_ferimento():
    assert not narra_ferimento("A lâmina passa de raspão pela sua capa; você recua a tempo.")
    assert not narra_ferimento("Você fere o Guardião no braço.")


# ---------------------------------------------------------------- ajustes de tela


def test_tela_de_derrota_mostra_a_vida_de_saida_e_nao_o_ultimo_golpe():
    js = (RAIZ / "static" / "missao-tela.js").read_text(encoding="utf-8")  # cartão 375: os vitais da Cena, solo e mesa
    assert "const vida = encerrada ? vidaMax : Number(mundo.vida || 0);" in js
    assert "critico: !encerrada && vida <= Math.ceil(vidaMax / 4)," in js


def test_caido_fora_de_combate_nao_fala_em_fim_da_luta():
    for antiga in ({}, {"dificuldade": "normal"}, {"dificuldade": "implacavel"}):  # mundos novos e antigos
        world = {"vida": 0, "vidaMax": 12, "morte": {"sucessos": 0, "falhas": 1, "estavel": False},
                 "inimigos": [], "objetivoStatus": "ativa", **antiga}
        texto = aviso_caido(world)
        assert texto and "luta" not in texto and "recuam" not in texto, texto
    # Com inimigo de pé, o texto da luta continua.
    world = {"vida": 0, "vidaMax": 12, "morte": {"sucessos": 0, "falhas": 1, "estavel": False}, "objetivoStatus": "ativa",
             "inimigos": [{"nome": "G", "vida": 5, "vidaMax": 8, "ativo": True}]}
    assert "quando a luta acabar" in aviso_caido(world)


def test_aviso_rapido_tem_lado_oposto_no_css_e_versoes_novas():
    css = (RAIZ / "static" / "gravura.css").read_text(encoding="utf-8")
    assert '.aviso-rapido[data-lado="oposto"]' in css
    html = (RAIZ / "static" / "index.html").read_text(encoding="utf-8")
    import re

    versao = lambda arquivo: int(re.search(re.escape(arquivo) + r"\?v=(\d+)", html).group(1))  # noqa: E731
    # Versões novas ou mais novas (outra branch por cima pode subir de novo).
    assert versao("/static/aviso.js") >= 3 and versao("/static/app.js") >= 95 and versao("gravura.css") >= 100
