"""Proficiências na ficha e requisito marcado no item (dúvida de jogador: "como vejo se tenho
proficiência com armas marciais?")."""

from app.catalog import ensure_level_one_marks
from app.engine.equipment import EQUIPMENT, PROFICIENCIAS, descrever_proficiencias, requisito_atendido
from app.engine.sheet import blank_sheet
from app.inventory import agrupar, painel
from app.items import detalhar, marcar_requisitos
from app.shop import vitrine

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 10, "percepcao": 15, "intelecto": 13, "essencia": 8}


def _valores(class_id):
    return {p["id"]: p["valor"] for p in descrever_proficiencias(class_id)}


def test_ficha_diz_que_o_invocador_nao_usa_marciais():
    assert _valores("invocador") == {"armas": "Simples (marciais não)", "armaduras": "Leve e média", "escudo": "Sim"}


def test_ficha_das_classes_marciais_parciais_e_excecao():
    assert _valores("espadachim") == {"armas": "Simples e marciais", "armaduras": "Leve, média e pesada", "escudo": "Sim"}
    assert _valores("sombra")["armas"] == "Simples e só as marciais com Acuidade ou Leve"
    assert _valores("punho_de_aura") == {"armas": "Simples e só as marciais com Leve", "armaduras": "Nenhuma", "escudo": "Não"}
    assert _valores("artifice")["armas"] == "Simples (marciais não); exceção: uma besta pesada"


def test_toda_classe_tem_as_tres_linhas_e_classe_desconhecida_nenhuma():
    for class_id in PROFICIENCIAS:
        assert [p["id"] for p in descrever_proficiencias(class_id)] == ["armas", "armaduras", "escudo"]
    assert descrever_proficiencias("nao_existe") == []


def test_requisito_atendido_por_chave():
    espada = EQUIPMENT["espada_longa"]
    assert requisito_atendido(espada, "arma", "invocador", ATTRS) is False
    assert requisito_atendido(espada, "arma", "espadachim", ATTRS) is True
    assert requisito_atendido(EQUIPMENT["rapieira"], "arma", "sombra", ATTRS) is True  # marcial com Acuidade
    placas = EQUIPMENT["placas"]
    assert requisito_atendido(placas, "armadura", "invocador", ATTRS) is False
    assert requisito_atendido(placas, "armadura", "sentinela", ATTRS) is True
    assert requisito_atendido(placas, "forca", "sentinela", {"forca": 10}) is False
    assert requisito_atendido(placas, "forca", "sentinela", {"forca": 15}) is True
    assert requisito_atendido(EQUIPMENT["besta_pesada"], "arma", "artifice", ATTRS) is True  # exceção do kit
    assert requisito_atendido(espada, "arma", "", ATTRS) is None  # sem classe, sem suposição
    assert requisito_atendido(espada, "ensina", "invocador", ATTRS) is None


def test_marcar_requisitos_mantem_o_texto_do_detalhe():
    marcados = marcar_requisitos("uma espada longa", "invocador", ATTRS)
    assert marcados == [{"texto": "Proficiência em armas marciais (você não tem)", "ok": False}]
    assert detalhar("uma espada longa")["requisitos"] == ["Proficiência em armas marciais"]
    assert marcar_requisitos("uma adaga", "invocador", ATTRS) == [{"texto": "Proficiência em armas simples (você tem)", "ok": True}]
    placas = marcar_requisitos("uma armadura de placas", "sentinela", {"forca": 10})
    assert [m["ok"] for m in placas] == [True, False]
    assert marcar_requisitos("uma espada longa") == [{"texto": "Proficiência em armas marciais", "ok": None}]
    assert marcar_requisitos("uma poção de cura", "invocador", ATTRS) == []


def test_mochila_marca_os_requisitos_pela_classe():
    linhas = agrupar(["uma espada longa", "uma adaga"], None, ("invocador", ATTRS))
    por_id = {linha["id"]: linha["requisitosMarcados"] for linha in linhas}
    assert por_id["espada_longa"][0]["ok"] is False and por_id["adaga"][0]["ok"] is True
    sem_classe = agrupar(["uma espada longa"])
    assert sem_classe[0]["requisitosMarcados"][0]["ok"] is None
    tela = painel({"inventario": ["uma espada longa"], "equipados": {}}, {}, ("invocador", ATTRS))
    assert tela["mochila"][0]["requisitosMarcados"][0]["ok"] is False


def test_loja_marca_os_requisitos_so_com_personagem():
    mundo = {"inventario": [], "equipados": {}}
    v = vitrine(personagem={"mundo": mundo, "classe": "invocador", "atributos": ATTRS, "sheet": {"classeId": "invocador", "nivel": 1}})
    por_id = {o["id"]: o for s in v["secoes"] for o in s["ofertas"]}
    assert por_id["placas"]["ficha"]["requisitosMarcados"][0] == {"texto": "Proficiência em armadura pesada (você não tem)", "ok": False}
    sem = {o["id"]: o for s in vitrine()["secoes"] for o in s["ofertas"]}
    assert "requisitosMarcados" not in sem["placas"]["ficha"]


def test_detalhe_da_ficha_traz_proficiencias_e_mochila_marcada():
    from app.factory import _character_detail

    sheet = ensure_level_one_marks(blank_sheet("invocador", ATTRS))
    mundo = {"inventario": ["uma espada longa"], "equipados": {}}
    detalhe = _character_detail(ATTRS, sheet, "invocador", name="Jin", world=mundo)
    assert detalhe["proficiencias"] == descrever_proficiencias("invocador")
    assert detalhe["inventario"]["mochila"][0]["requisitosMarcados"][0]["ok"] is False


def test_ficha_e_revisao_da_criacao_listam_as_proficiencias_junto_das_pericias():
    from pathlib import Path

    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/app.js").read_text(encoding="utf-8")
    assert html.count("Perícias e proficiências") == 2  # ficha da aventura e "Ver contas" da criação
    assert "detalhamento.proficiencias" in js
