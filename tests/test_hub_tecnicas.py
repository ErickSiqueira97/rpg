"""Hub de Técnicas (docs/ux/hub-tecnicas.md): campos novos de estado_tecnicas, arte e números do motor."""

import json
import re
from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.engine.math import attack_bonus_cap, clamp, modifier
from app.engine.resolve import resolve_action, technique_dc
from app.engine.sheet import proficiency_bonus
from app.factory import create_app
from app.poderes_mundo import INSTRUTORES, instrutores_publicos
from app.story import Character
from app.techniques import (
    MAGIAS, TECNICAS, estado_tecnicas, naipe, nivel_do_circulo, preparar_deck, raridade, regra,
)
from conftest import em_combate  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ATTRS = {"forca": 10, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 8}


def ficha(**extra):
    base = {"classeId": "grimorista", "nivel": 1, "reserva": "plena", "viaId": "grimorio", "peMax": 4}
    base.update(extra)
    return base


def linhas(sheet):
    estado = estado_tecnicas(sheet, ATTRS)
    return {t["id"]: t for t in estado["tecnicas"] + estado["semPergaminho"]}


# ------------------------------------------------------------------ mapeamento da ART-BIBLE
def test_raridade_e_o_peso_da_tecnica():
    assert raridade(TECNICAS["grimorio_centelha"]) == "comum"  # truque
    assert raridade(TECNICAS["grimorio_raio_gelo"]) == "incomum"  # círculo 1 da Via
    assert raridade(TECNICAS["magia_barreira"]) == "raro"  # círculo 1 de pergaminho
    assert raridade(TECNICAS["grimorio_relampago"]) == "epico"  # círculo 2
    assert raridade({"circulo": 3, "fonte": "via"}) == "lendario"
    for t in TECNICAS.values():
        esperado = ("comum" if t["circulo"] == 0 else ("raro" if t["fonte"] == "pergaminho" else "incomum") if t["circulo"] == 1
                    else "epico" if t["circulo"] == 2 else "lendario")
        assert raridade(t) == esperado, t["id"]


def test_naipe_e_o_tipo_e_o_filtro():
    esperado = {"ataque": "espadas", "area": "espadas", "reacao": "paus", "condicao": "ouros", "utilidade": "ouros",
                "cura": "copas", "vigor": "copas"}
    for t in TECNICAS.values():
        assert naipe(t) == esperado[t["modo"]], t["id"]
    cartas = linhas(ficha(nivel=4, tecnicasDescobertas=["magia_barreira"], tecnicasAprendidas=["magia_barreira"]))
    assert cartas["magia_barreira"]["tipo"] == "Defesa" and cartas["magia_barreira"]["tempo"] == "Reação"
    assert cartas["grimorio_vida_falsa"]["tipo"] == "Suporte" and cartas["grimorio_centelha"]["tipo"] == "Ataque"


# ------------------------------------------------------------------ estado calculado
def test_situacao_feito_pronto_bloqueado_e_sem_pergaminho():
    nivel1 = linhas(ficha(tecnicasDescobertas=["grimorio_relampago"], deck=["grimorio_raio_gelo"]))
    assert nivel1["grimorio_raio_gelo"]["situacao"] == "feito" and nivel1["grimorio_raio_gelo"]["estado"] == "preparada"
    assert nivel1["grimorio_centelha"]["situacao"] == "feito"
    bloqueada = nivel1["grimorio_relampago"]
    assert bloqueada["situacao"] == "bloqueado" and bloqueada["nivelLiberado"] == 3  # plena: círculo 2 no nível 3
    assert nivel1["magia_prender"]["situacao"] == "sem_pergaminho" and nivel1["magia_prender"]["estado"] == "sem_pergaminho"
    nivel3 = linhas(ficha(nivel=3, tecnicasDescobertas=["grimorio_relampago"]))
    assert nivel3["grimorio_relampago"]["situacao"] == "pronto"
    assert nivel_do_circulo(ficha(), 2) == 3 and nivel_do_circulo(ficha(reserva="meia"), 2) == 5


def test_api_aditiva_nao_muda_a_lista_antiga():
    estado = estado_tecnicas(ficha(), ATTRS)
    assert "grimorio_relampago" not in {t["id"] for t in estado["tecnicas"]}  # desconhecida segue fora
    assert {t["id"] for t in estado["semPergaminho"]} >= {"grimorio_relampago", "magia_prender", "magia_adivinhacao"}
    assert not {t["id"] for t in estado["semPergaminho"]} & {"rancor_maldicao", "magia_cura_basica"}  # outra Via
    for t in estado["tecnicas"]:
        assert {"id", "nome", "estado", "efeito", "custo", "requisito", "modoNome"} <= set(t)
        assert t["alcance"] is None  # catálogo sem alcance: a tela esconde
    trilha = estado["trilha"]
    assert trilha["via"] == "grimorio" and trilha["arte"] == "/static/img/itens/vias/via-grimorio"
    nomes = [n["nome"] for n in trilha["nos"]]
    # O Lote M1 do SRD 5.2.1 pôs um segundo truque na trilha (Sopro de Geada), no círculo 0, e o Lote M2 os Dardos de
    # Tinta no círculo 1.
    assert nomes[:5] == ["Centelha", "Sopro de Geada", "Dardos de Tinta", "Raio de Gelo", "Vida Falsa"]
    assert "Relâmpago Acorrentado" in nomes
    assert not set(nomes) & {m["nome"] for m in MAGIAS}  # magias gerais ficam na grade, fora da trilha
    # Com os círculos 3 a 5 preenchidos (plano de progressão), a trilha mostra as técnicas, não marcos vazios.
    assert {"Bola de Brasa", "Muralha de Gelo", "Cadeia de Relâmpagos"} <= set(nomes)
    assert [n["nome"] for n in trilha["nos"] if n["fonte"] == "marco"] == []
    assert estado_tecnicas({"classeId": "sentinela", "reserva": "marcial"}, ATTRS)["trilha"] is None  # sem Via


# ------------------------------------------------------------------ regra gerada dos mesmos números do motor
def _turno(sheet, acao):
    hero = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), sheet)
    mundo = {"vida": 6, "vidaMax": 6, "pe": 9, "peMax": 9, "energia": 9, "inimigos": [
        {"id": "alvo", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 5, "ativo": True, "zona": "perto"}]}
    return resolve_action(character=hero, world=em_combate(mundo), action=acao,
                          intent={"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}, seed="s", mode="missao",
                          profile="normal", abertura=False, now=0)


def test_quadro_de_regra_usa_os_numeros_do_motor():
    sheet = ficha(nivel=4, deck=["grimorio_raio_gelo"])
    r = regra(TECNICAS["grimorio_raio_gelo"], sheet, ATTRS)
    mod, prof = modifier(16), proficiency_bonus(sheet)
    assert (r["mod"], r["prof"], r["bonusAtaque"]) == (mod, prof, clamp(mod + prof, attack_bonus_cap(4))[0])
    assert r["dados"] == {"qtd": 3, "lados": 6} and r["media"] == int(3 * 3.5 + mod) and r["dano"] == "frio"
    turno = _turno(sheet, "lanço Raio de Gelo no Guarda")
    assert turno["rolagem"]["mod"] == r["bonusAtaque"]  # o mesmo bônus que o motor rolou
    prender = regra(TECNICAS["magia_prender"], sheet, ATTRS)
    assert prender["rolagem"] == "salvaguarda" and prender["salvar"] == "forca"
    assert prender["cd"] == technique_dc(4, mod, prof)[0]
    sheet_p = ficha(nivel=4, tecnicasDescobertas=["magia_prender"], tecnicasAprendidas=["magia_prender"], deck=["magia_prender"])
    linha = " ".join(_turno(sheet_p, "lanço Grilhão de Geada no Guarda")["linhas"])
    assert f"CD {prender['cd']}" in linha
    vida = regra(TECNICAS["grimorio_vida_falsa"], sheet, ATTRS)
    assert vida["dados"] == {"qtd": 2, "lados": 4} and vida["fixo"] == 4 and vida["media"] == 9
    area = regra(TECNICAS["magia_area_fogo"], sheet, ATTRS)
    assert area["alvos"] == 3 and area["metadeNaSalvaguarda"] and area["dados"]["qtd"] == 5
    assert regra(TECNICAS["grimorio_centelha"], sheet, ATTRS)["custoPe"] == 0


# ------------------------------------------------------------------ arte
def test_manifesto_cobre_todas_as_tecnicas_e_as_imagens_existem_e_sao_leves():
    manifesto = json.loads((RAIZ / "static/img/tecnicas/manifesto.json").read_text(encoding="utf-8"))
    assert set(manifesto["tecnicas"]) == set(TECNICAS)
    for tid, entrada in manifesto["tecnicas"].items():
        if entrada["arte"]:
            for lado in (64, 128, 256):
                arquivo = RAIZ / (entrada["arte"].lstrip("/") + f"-{lado}.webp")
                assert arquivo.is_file(), arquivo
                assert arquivo.stat().st_size <= 100_000, arquivo
        else:
            assert entrada["todo"] is True and entrada["provisorio"] in GLIFOS_JS, tid
    assert manifesto["tecnicas"]["grimorio_centelha"]["arte"] == "/static/img/tecnicas/grimorio-centelha"
    assert manifesto["tecnicas"]["grimorio_relampago"]["arte"].endswith("pergaminho-grimorio-relampago")
    assert all(manifesto["tecnicas"][m["id"]]["arte"] for m in MAGIAS)  # pergaminhos do site
    # O arquivo é o que o gerador produz hoje (ninguém editou à mão).
    import importlib.util

    spec = importlib.util.spec_from_file_location("manifesto_tecnicas", RAIZ / "scripts/arte/manifesto_tecnicas.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    assert modulo.gerar() == manifesto
    todo_md = (RAIZ / "docs/arte/TODO-arte-tecnicas.md").read_text(encoding="utf-8")
    assert modulo.lista_todo(manifesto) == todo_md


# Glifos provisórios desenhados em static/tecnicas.js (GLIFOS).
GLIFOS_JS = set(re.findall(r"^    (\w+): \"M", (RAIZ / "static/tecnicas.js").read_text(encoding="utf-8")
                           .split("const GLIFOS = {")[1].split("};")[0], re.M))


def test_tecnicas_diferentes_nunca_dividem_o_mesmo_icone():
    manifesto = json.loads((RAIZ / "static/img/tecnicas/manifesto.json").read_text(encoding="utf-8"))
    icones = [e["arte"] or "glifo:" + e["provisorio"] for e in manifesto["tecnicas"].values()]
    repetidos = sorted({i for i in icones if icones.count(i) > 1})
    assert not repetidos, repetidos
    todo = [k for k, e in manifesto["tecnicas"].items() if e["todo"]]
    assert len(GLIFOS_JS) >= len(todo)
    # Golpe e Explosão de Energia (mesma Via, mesmo naipe) não parecem iguais.
    assert manifesto["tecnicas"]["energia_golpe"]["provisorio"] != manifesto["tecnicas"]["energia_explosao"]["provisorio"]


def test_instrutores_tem_retrato_que_existe():
    for i in instrutores_publicos({}):
        assert i["retrato"], i["id"]
        assert (RAIZ / f"static/img/retratos/racas/{i['retrato']}-96.webp").is_file()
    assert set(INSTRUTORES) == {i["id"] for i in instrutores_publicos({})}


# ------------------------------------------------------------------ deck pela API (salva sozinho a cada toque)
@pytest.fixture
def app(tmp_path):
    application = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="off"))
    yield application
    application.state.store.close()


@pytest.mark.asyncio
async def test_deck_pela_api_equipa_tira_e_respeita_o_limite(app):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        token = (await client.post("/api/cadastro", json={"usuario": "hub", "senha": "segredo"})).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        body = {"nome": "Lis", "origem": "Órfão de Guerra", "origemId": "orfao_de_guerra", "arquetipo": "Grimorista",
                "classe": "grimorista", "raca": "longevo", "via": "grimorio",
                "atributos": {"forca": 8, "agilidade": 14, "vigor": 13, "percepcao": 12, "intelecto": 15, "essencia": 10},
                "bonusOrigem": {"agilidade": 2, "vigor": 1}}
        cid = (await client.post("/api/personagens", headers=h, json=body)).json()["id"]
        estado = (await client.get(f"/api/personagens/{cid}/tecnicas", headers=h)).json()
        assert {"semPergaminho", "trilha", "nivel", "circuloMax"} <= set(estado)
        limite = estado["limiteDeck"]
        um = await client.post(f"/api/personagens/{cid}/deck", headers=h, json={"tecnicas": ["grimorio_centelha"]})
        assert um.status_code == 200 and um.json()["tecnicas"]["deck"] == ["grimorio_centelha"]
        carta = next(t for t in um.json()["tecnicas"]["tecnicas"] if t["id"] == "grimorio_centelha")
        assert carta["estado"] == "preparada" and carta["situacao"] == "feito"
        tirar = await client.post(f"/api/personagens/{cid}/deck", headers=h, json={"tecnicas": []})
        assert tirar.json()["tecnicas"]["deck"] == []
        aprendidas = [t["id"] for t in estado["tecnicas"] if t["estado"] in {"aprendida", "preparada"}]
        demais = (aprendidas * 3)[: limite + 1]
        if len(set(demais)) > limite:
            assert (await client.post(f"/api/personagens/{cid}/deck", headers=h, json={"tecnicas": demais})).status_code == 400
        # O limite é o mesmo de sempre (limite_deck), conferido na regra pura também.
        sheet = ficha(nivel=1)
        assert preparar_deck(sheet, {"intelecto": 8}, ["grimorio_centelha", "grimorio_raio_gelo", "grimorio_vida_falsa"])["ok"] is False


def test_index_carrega_o_hub_e_o_rodape_tem_ancora():
    html = (RAIZ / "static/index.html").read_text(encoding="utf-8")
    # Plano de 14/12, Fase B: o tecnicas.js saiu da primeira tela; o app.js o baixa junto com os dados do hub,
    # depois do inventario.js (que o hub usa) já estar carregado pelo index.html.
    assert "tecnicas.js" not in html and "inventario.js" in html
    app = (RAIZ / "static/app.js").read_text(encoding="utf-8")
    assert 'script.src = "/static/tecnicas.js?v=' in app
    assert 'Promise.all([api("/api/personagens/" + cidadePersonagemId + "/tecnicas"), carregarTecnicasJs()])' in app
    assert 'id="tecnicas-hub"' in html and 'id="credito-srd"' not in html  # cartão 186: crédito só nos Créditos
