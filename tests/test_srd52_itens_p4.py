"""SRD 5.2.1, Etapa 1, Parte 4: itens lendários, os acréscimos L1 e L2 e o lendário no achado (semente fixa)."""

import json

from app import achado_epico, srd
from app.engine import condicoes as cond
from app.engine import effects, itens_golpe, itens_uso, reacoes
from app.engine.acao_inimigos import _react_halve
from app.engine.equipment import EQUIPMENT
from app.engine.itens_srd_lendarios import montar
from app.items import ITEMS, validar_catalogo
from app.poderes_mundo import recompensa_publica
from app.shop import COMERCIANTES
from app.termos import termos_proibidos

PARTE_4 = set(montar(EQUIPMENT))


def _guarda(**extra) -> dict:
    return {"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 5, "ativo": True, "zona": "corpo",
            "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20, **extra}


def _mundo(*equipados: str, **extra) -> dict:
    base = {"vida": 30, "vidaMax": 30, "pe": 4, "peMax": 14, "energia": 4, "zona": "corpo", "inventario": [],
            "equipados": {EQUIPMENT[i]["slot"]: {"id": i, "nome": EQUIPMENT[i]["nome"]} for i in equipados},
            "inimigos": [_guarda()]}
    base.update(extra)
    return base


def _maximo(lados: int) -> int:
    return lados


def test_parte_4_cobre_os_lendarios_do_filtro():
    filtro = json.loads((srd.PASTA / "filtro.json").read_text(encoding="utf-8"))["tipos"]["magic-items"]
    lendarios = {r["index"] for r in filtro if r["status"] != "fora" and r.get("raridade") == "Lendário"}
    assert len(lendarios) == 23
    origens = {str(item.get("origem_srd") or "").split(":", 1)[-1] for item in ITEMS.values()}
    assert lendarios <= origens, sorted(lendarios - origens)
    assert len(PARTE_4) == 32


def test_lendarios_validos_fora_da_loja_com_gravura_e_nomes_do_jogo():
    assert validar_catalogo() == []
    ofertas = {o.get("itemId") for loja in COMERCIANTES.values() for o in loja["ofertas"]}
    assert not PARTE_4 & ofertas
    assert set(achado_epico.lendarios()) == PARTE_4
    for chave in PARTE_4:
        assert ITEMS[chave]["raridade"] == "lendario", chave
        assert ITEMS[chave].get("arte"), chave
        assert termos_proibidos(ITEMS[chave]["nome"] + " " + ITEMS[chave]["descricao"]) == [], chave


def test_tetos_nao_sobem():
    assert effects.bonus_ca(_mundo("cota_malha_tempera_tripla"))[0] == 2
    assert effects.atributos_com_itens({"forca": 10}, _mundo("cinturao_forca_tempestade"))["forca"] == 19
    assert itens_golpe.no_acerto(_mundo("espada_fio_sem_fim"), _guarda(), True, _maximo, "cortante")[0] == 16


def test_pecas_lendarias_no_motor():
    assert effects.resistencias(_mundo("placas_inquebravel")) >= {"cortante", "perfurante", "contundente"}
    assert itens_golpe.no_acerto(_mundo("lamina_promessa"), _guarda(tipoCriatura="morto_vivo"), False, _maximo, "cortante")[0] == 16
    assert itens_golpe.no_acerto(_mundo("anel_mando_fogo"), _guarda(tipoCriatura="elemental"), False, _maximo, "cortante")[0] == 8
    mundo = _mundo("manto_sem_vulto")
    itens_uso.usar_citado(mundo, {}, "uso o manto sem vulto", "m")
    assert cond.tem(mundo, "invisivel")
    assert effects.tem_efeito(_mundo("escaravelho_guardiao"), "sem_critico")


def test_lamina_do_bom_agouro_da_inspiracao():
    ficha: dict = {}
    linhas = itens_uso.usar_citado(_mundo("lamina_bom_agouro"), ficha, "uso a lamina do bom agouro", "s")
    assert ficha["inspiracao"] is True and "Inspiração" in " ".join(linhas)


def test_encanto_devolvido_so_contra_quem_usa_tecnicas():
    mundo = _mundo("anel_encanto_devolvido")
    assert _react_halve(mundo, {}, 10, _guarda())[0] == 10
    dano, linhas = _react_halve(mundo, {}, 10, _guarda(usaTecnicas=True))
    assert dano == 5 and linhas
    assert reacoes.disponivel(_mundo("pedra_orbita_absorcao"), {}, "ao_ser_atingido", tipo="metade_dano",
                              atacante=_guarda(usaTecnicas=True))


def test_achado_de_rank_a_e_s_pode_ser_lendario():
    """Fase 1e: lendário só no fim de saga ou campanha de rank A (1 em 10) ou no rank S (1 em 6). O achado comum
    de rank A vira épico."""
    garantia = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA}}
    vistos = {"A": set(), "A-fim": set(), "S": set(), "B": set(), "B-fim": set()}
    for chave in vistos:
        rank, fim = chave.split("-")[0], chave.endswith("-fim")
        for i in range(120):
            _f, achado = achado_epico.sortear(garantia, f"r{i}", 2.0, rank=rank, ultimo=fim)
            vistos[chave].add(ITEMS[achado["id"]]["raridade"])
    assert vistos["B"] == {"epico"} and vistos["B-fim"] == {"epico"}
    assert vistos["A"] == {"epico"}
    assert vistos["A-fim"] == {"epico", "lendario"} and vistos["S"] == {"epico", "lendario"}
    _f, achado = next((achado_epico.sortear(garantia, f"r{i}", 2.0, rank="S") for i in range(60)
                       if ITEMS[achado_epico.sortear(garantia, f"r{i}", 2.0, rank="S")[1]["id"]]["raridade"] == "lendario"))
    assert achado["linha"].startswith("Achado lendário")
    # Sem lendário a dar, fica o épico.
    tem_todos = {achado_epico.CAMPO: {"semAchar": achado_epico.GARANTIA, "achados": sorted(PARTE_4)}}
    for i in range(20):
        _f, achado = achado_epico.sortear(tem_todos, f"t{i}", 2.0, rank="S")
        assert ITEMS[achado["id"]]["raridade"] == "epico"


def test_cartao_avisa_do_lendario_no_rank_alto():
    assert recompensa_publica("x", "S")["epicoTexto"] == "chance de achado épico 1,5% (1 em 6 vira lendário)"
    assert recompensa_publica("x", "A")["epicoTexto"] == "chance de achado épico 1,5%"  # rank A comum: só épico
    assert recompensa_publica("x", "B")["epicoTexto"] == "chance de achado épico 1%"
