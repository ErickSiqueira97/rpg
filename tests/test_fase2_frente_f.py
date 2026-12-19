"""Fase 2, Frente F (sensorial mínimo): itens 28 e 29."""

from pathlib import Path

from app.desfecho import CONTORNADO
from app.mapas import mapa_da_missao
from app.missions import STARTER
from app.story import Character, initial_world

STATIC = Path("static")
ATTRS = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}


def _mundo():
    heroi = Character("c1", "u1", "Rizzo", "Véspera", "Errante", "", dict(ATTRS),
                      {"classeId": "espadachim", "nivel": 1, "vidaMax": 12}, {"inventario": [], "equipados": {}})
    return initial_world(heroi, STARTER)


# ---------------------------------------------------------------- item 28: sons curtos, silenciáveis, sem bloquear
def test_item28_tons_curtos_gerados_no_aparelho_com_silenciar_e_volume_baixo():
    som = (STATIC / "mesa" / "som.js").read_text(encoding="utf-8")
    for tom in ("acerto", "critico", "recompensa", "nivel"):
        assert f"{tom}:" in som
    assert "estado.mudo" in som and "createOscillator" in som  # Web Audio, sem arquivo de som
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'window.rpgTom("acerto")' in app  # golpe que acertou
    assert 'id="som-alternar"' in (STATIC / "index.html").read_text(encoding="utf-8")


def test_item28_cada_tom_dura_menos_de_um_segundo():
    import re

    som = (STATIC / "mesa" / "som.js").read_text(encoding="utf-8")
    bloco = som[som.index("TONS"):som.index("export function tocarTom")]
    for nome, notas in re.findall(r"(\w+): \[(.*?)\]\s*,?\n", bloco):
        duracoes = [float(d) for d in re.findall(r"\[\s*[\d.]+\s*,\s*([\d.]+)", notas)]
        assert sum(duracoes) < 1.0, nome


# ---------------------------------------------------------------- item 29: o mapa reage ao motor
def test_item29_mapa_marca_o_marco_cumprido_e_o_pulado_pelo_estado_do_motor():
    world = _mundo()
    antes = {n["id"]: n["estado"] for n in mapa_da_missao(STARTER.id, world)["nos"]}
    world["progressoConclusao"]["causaDescoberta"] = True
    depois = {n["id"]: n for n in mapa_da_missao(STARTER.id, world)["nos"]}
    assert antes["obj-causaDescoberta"] != "concluido" and depois["obj-causaDescoberta"]["estado"] == "concluido"
    world["progressoConclusao"]["causaDescoberta"] = CONTORNADO
    pulado = {n["id"]: n for n in mapa_da_missao(STARTER.id, world)["nos"]}["obj-causaDescoberta"]
    assert pulado["estado"] == "pulado" and pulado["rotuloEstado"] == "Pulado"


def test_item29_mapa_anima_so_o_que_mudou_desde_o_ultimo_desenho_do_motor():
    js = (STATIC / "mapa.js").read_text(encoding="utf-8")
    assert "inst.estadosAntes = inst.dados ? estados(inst.dados) : null;" in js
    assert '"data-recem": recem' in js
    css = (STATIC / "mapa.css").read_text(encoding="utf-8")
    assert '[data-recem="concluido"]' in css and "prefers-reduced-motion" in css
