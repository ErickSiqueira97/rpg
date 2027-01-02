"""Cartão 299: os andares 1 a 3 da Torre são mini-missões com mecânica própria (``app/torre_provas.py``).

Prova pelo motor (``torre_motor``), com as sementes fixas e o resultado dos testes forçado onde a mecânica depende
dele (``_rolagem_fixa``: fixa o d20 dos testes do motor compartilhado, não a regra da prova):

- 1º andar, furtividade: o mundo abre sem o guardião; chegar escondido o traz DESPREVENIDO; duas falhas o trazem
  desperto; atacar antes da hora tira o herói da sombra.
- 2º andar, rastro/porta: a perícia sai da abordagem escrita; a pista falsa custa 2 PV (nunca derruba); achar a
  porta traz o guardião.
- 3º andar, selo: o guardião luta com +4 de Defesa até o teste do selo dar certo.
- Recompensa por andar vencido (QA Bambu 01/01): a vitória paga as Runas do andar na hora, uma vez por temporada e
  herói; o recuo (e o marco) seguem pagando como antes, sem pagar o andar de novo.
- Subida sem provas (o caminho antigo, motor direto) segue igual: guardião no mundo desde o início, sem prêmio.
"""

import uuid
from contextlib import closing

import pytest

from app import torre_motor, torre_provas, torre_saida
from app.db import Store
from app.engine.sheet import blank_sheet
from app.torre_catalogo import PILOTO_1
from app.torre_motor import abrir_andar, agir

NOW = 1_800_000_000
T1 = "torre-temporada-299"
FORTE = {"forca": 18, "agilidade": 14, "vigor": 16, "percepcao": 12, "intelecto": 14, "essencia": 10}
ATAQUE = "ataco o guardião com a espada"


@pytest.fixture(autouse=True)
def sementes_fixas(monkeypatch):
    monkeypatch.setattr(torre_motor, "_semente", lambda _subida, andar, turno: f"teste299|{andar}|{turno}")


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    with closing(Store(str(tmp_path_factory.mktemp("torre_provas") / "rpg.sqlite"))) as s:
        yield s


def heroi(store, nome):
    user, _ = store.create_user(f"{nome}-{uuid.uuid4().hex[:8]}", "segredo", NOW, 7)
    sheet = blank_sheet("espadachim", FORTE, level=8)
    ch = store.create_character(user.id, nome.title(), "Porto", "Errante", "", dict(FORTE), NOW, sheet)
    return {"personagem_id": ch.id, "user_id": user.id, "pv": int(sheet["vidaMax"]), "pv_max": int(sheet["vidaMax"]),
            "pe": int(sheet["peMax"]), "pe_max": int(sheet["peMax"]), "consumiveis": []}


def subida(store, h, *, andar=1, provas=True):
    s = store.torre_abrir_subida(modalidade="solo", anfitriao_user_id=h["user_id"], catalogo_versao="piloto-1",
                                 catalogo_impressao=PILOTO_1.impressao(), temporada=T1, participantes=[h], now=NOW)
    if andar != 1:
        s = store.torre_atualizar_subida(s["id"], revisao=s["revisao"], now=NOW, andar_atual=andar)
    return abrir_andar(store, s["id"], now=NOW, provas=provas)


def _agir(store, s, h, texto, i=1):
    return agir(store, s["id"], h["personagem_id"], texto, now=NOW + i)


def _rolagem_fixa(monkeypatch, resultado: str):
    """Fixa o d20 dos TESTES de perícia do motor compartilhado (19 = sucesso, 2 = falha, CD média): o desafio
    gravado no mundo e o resultado que a prova lê saem do mesmo dado. Os ataques seguem com a semente."""
    from app.engine import acao_testes

    d20 = 19 if resultado == "sucesso" else 2
    monkeypatch.setattr(acao_testes, "_roll_d20_for", lambda sheet, rng, a, b: ([d20], d20, "normal"))


def _rerrolagem_fixa(monkeypatch, d20: int):
    """Fixa o d20 novo da Inspiração Heroica nos testes de perícia (``acao_testes``)."""
    from app.engine import acao_testes

    monkeypatch.setattr(acao_testes, "rerrolar_d20", lambda rng, dados, antes, modo: ([d20], d20, d20))


def _vencer(store, s, h, limite=60):
    for i in range(limite):
        r = _agir(store, s, h, ATAQUE, 100 + i)
        if r["estado"] != "em_curso":
            return r
    raise AssertionError("a luta não acabou")


def test_dados_do_piloto_tem_as_tres_mecanicas():
    assert [torre_provas.do_andar(n)["mecanica"] for n in (1, 2, 3)] == ["furtividade", "rastro", "selo"]
    assert torre_provas.do_andar(4) is None  # andares 4+ são a frente seguinte
    for n in (1, 2, 3):
        p = torre_provas.do_andar(n)
        assert p["textos"]["chegada"] and p["objetivo"] and p["premio"]["runas"] > 0


def test_andar_1_abre_sem_guardiao_e_a_furtividade_o_traz_desprevenido(store, monkeypatch):
    h = heroi(store, "sombra")
    s = subida(store, h)
    c = s["combate"]
    assert c["prova"]["mecanica"] == "furtividade" and c["mundo"]["inimigos"] == []
    assert c["mundo"]["objetivo"] == torre_provas.do_andar(1)["objetivo"]
    _rolagem_fixa(monkeypatch, "sucesso")
    r = _agir(store, s, h, "Me esgueiro pelas sombras atrás das colunas")
    assert r["estado"] == "em_curso" and r["subida"]["combate"]["prova"]["feitos"] == ["ronda"]
    assert r["subida"]["combate"]["mundo"]["inimigos"] == []
    r = _agir(store, r["subida"], h, "Passo rente à parede, longe das tochas", 2)
    c = r["subida"]["combate"]
    assert c["prova"]["estado"] == "feita" and c["prova"]["feitos"] == ["ronda", "galeria"]
    (g,) = c["mundo"]["inimigos"]
    assert g["torre"] and g["ativo"] is False and g["desprevenido"]
    assert torre_provas.do_andar(1)["textos"]["passagem"] in r["linhas"]


def test_andar_1_duas_falhas_o_heroi_e_visto(store, monkeypatch):
    h = heroi(store, "ruido")
    s = subida(store, h)
    _rolagem_fixa(monkeypatch, "falha")
    r = _agir(store, s, h, "Me esgueiro pelas sombras")
    assert r["subida"]["combate"]["prova"]["falhas"] == 1 and r["subida"]["combate"]["mundo"]["inimigos"] == []
    r = _agir(store, r["subida"], h, "Tento passar agachado por trás da armadura", 2)
    c = r["subida"]["combate"]
    assert c["prova"]["estado"] == "visto"
    (g,) = c["mundo"]["inimigos"]
    assert g.get("ativo") is True and not g.get("desprevenido")


def test_andar_1_atacar_antes_da_hora_tira_da_sombra(store):
    h = heroi(store, "afoito")
    s = subida(store, h)
    r = _agir(store, s, h, ATAQUE)
    # O golpe abre a luta e cai no guardião que despertou (o do 1º andar pode cair no mesmo golpe).
    assert r["subida"]["combate"]["prova"]["estado"] == "visto"
    assert any(e.get("torre") for e in r["resolvido"]["mundo"]["inimigos"])
    assert torre_provas.do_andar(1)["textos"]["visto"] in r["linhas"]


def test_andar_2_a_abordagem_escolhe_a_pericia_e_a_pista_falsa_custa_pv(store, monkeypatch):
    prova = {"andar": 2, "mecanica": "rastro", "estado": "em_curso", "feitos": [], "falhas": 0}
    intent, tipo = torre_provas.intencao(prova, "Examino a parede atrás de uma fresta")
    assert (tipo, intent["pericia"]) == ("obstaculo", "investigacao")
    intent, _ = torre_provas.intencao(prova, "Sigo as pegadas no pó")
    assert intent["pericia"] == "sobrevivencia"
    h = heroi(store, "rastreia")
    s = subida(store, h, andar=2)
    pv = s["combate"]["mundo"]["vida"]
    _rolagem_fixa(monkeypatch, "falha")
    r = _agir(store, s, h, "Sigo as pegadas no pó")
    assert r["subida"]["combate"]["mundo"]["vida"] == pv - 2
    assert any("−2 PV" in linha for linha in r["linhas"])
    _rolagem_fixa(monkeypatch, "sucesso")  # embrulha o anterior: o de fora manda
    r = _agir(store, r["subida"], h, "Olho com cuidado o chão à procura de outra pista", 2)
    r = _agir(store, r["subida"], h, "Tateio a parede oca atrás da porta", 3)
    c = r["subida"]["combate"]
    assert c["prova"]["estado"] == "feita" and c["mundo"]["inimigos"][0]["torre"]


def test_inspiracao_troca_a_falha_sem_pular_passo(store, monkeypatch):
    """A rerrolagem da Inspiração substitui o teste que falhou: na furtividade não atravessa o passo seguinte e a
    falha sai da conta; no rastro a pista fica achada e a pista falsa não cobra de novo."""
    h = heroi(store, "inspirado")
    s = subida(store, h)
    _rolagem_fixa(monkeypatch, "falha")
    r = _agir(store, s, h, "Me esgueiro pelas sombras")
    _rerrolagem_fixa(monkeypatch, 19)
    r = _agir(store, r["subida"], h, "uso minha inspiração", 2)
    p = r["subida"]["combate"]["prova"]
    assert (p["estado"], p["feitos"], p["falhas"]) == ("em_curso", ["ronda"], 0)
    h = heroi(store, "inspirada")
    s = subida(store, h, andar=2)
    _rolagem_fixa(monkeypatch, "falha")
    r = _agir(store, s, h, "Procuro rastros no pó")
    pv = r["subida"]["combate"]["mundo"]["vida"]
    r = _agir(store, r["subida"], h, "uso minha inspiração", 2)
    c = r["subida"]["combate"]
    assert (c["prova"]["feitos"], c["prova"]["falhas"], c["mundo"]["vida"]) == (["rastro"], 0, pv)


def test_andar_2_nao_trava_a_terceira_abordagem_passa_com_custo(store, monkeypatch):
    """A perícia que falhou fica presa pela repetição do motor; o andar não trava porque o desafio do motor passa com
    custo na 3ª abordagem diferente depois de 2 falhas (testes.FALHAS_PARA_PASSAR). "Procuro rastros" é
    Sobrevivência (o "procuro" sozinho não escolhe a perícia): as três abordagens do andar são alcançáveis."""
    h = heroi(store, "perdida")
    s = subida(store, h, andar=2)
    pv = s["combate"]["mundo"]["vida"]
    _rolagem_fixa(monkeypatch, "falha")
    frases = ["Procuro rastros no pó", "Olho com cuidado as marcas no chão", "Examino a parede oca atrás de uma fresta"]
    r = None
    for i, frase in enumerate(frases, 1):
        r = _agir(store, r["subida"] if r else s, h, frase, i)
    c = r["subida"]["combate"]
    assert (c["prova"]["feitos"], c["prova"]["falhas"]) == (["rastro"], 2)
    assert c["mundo"]["vida"] == pv - 4  # as duas pistas falsas; a passagem com custo é a do motor


def test_pista_falsa_nunca_derruba():
    prova = {"andar": 2, "mecanica": "rastro", "estado": "em_curso", "feitos": [], "falhas": 0}
    mundo = {"vida": 1, "inimigos": []}
    torre_provas.aplicar(prova, "obstaculo", {"rolagem": {"tipo": "teste", "resultado": "falha"}}, mundo, {"torre": True})
    assert mundo["vida"] == 1


def test_andar_3_o_selo_protege_ate_o_teste_dar_certo(store, monkeypatch):
    h = heroi(store, "runico")
    s = subida(store, h, andar=3)
    c = s["combate"]
    (g,) = c["mundo"]["inimigos"]
    assert g["ca"] == c["guardiao"]["ca"] + 4 and g["selo"] == 4
    _rolagem_fixa(monkeypatch, "sucesso")
    r = _agir(store, s, h, "Tento dissipar as runas do selo")
    c = r["subida"]["combate"]
    (g,) = [e for e in c["mundo"]["inimigos"] if e.get("torre")]
    assert g["ca"] == c["guardiao"]["ca"] and "selo" not in g and c["prova"]["estado"] == "feita"


def test_vitoria_paga_o_andar_uma_vez_por_temporada(store):
    h = heroi(store, "premiado")
    s = subida(store, h)
    r = _vencer(store, s, h)  # o 1º golpe tira o herói da sombra e abre a luta
    assert r["estado"] == "vitoria"
    assert r["premio"] == {"andar": 1, "runas": 3, "aplicada": True}
    assert store.wallet_balance("personagem", h["personagem_id"], "runas", NOW) == 3
    # Outra subida na mesma temporada: o 1º andar não paga de novo.
    torre_saida.recuar(store, s["id"], h["personagem_id"], now=NOW + 500)
    assert store.wallet_balance("personagem", h["personagem_id"], "runas", NOW) == 3  # recuo: só os marcos (nenhum)
    s2 = subida(store, h)
    r2 = _vencer(store, s2, h)
    assert r2["premio"]["aplicada"] is False
    assert store.wallet_balance("personagem", h["personagem_id"], "runas", NOW) == 3
    assert [p["pago"] for p in torre_provas.premios_da_temporada(store, s2, h["personagem_id"])] == [True, False, False]


def test_subida_sem_provas_segue_o_caminho_antigo(store):
    h = heroi(store, "classico")
    s = subida(store, h, provas=False)
    assert "prova" not in s["combate"] and s["combate"]["mundo"]["inimigos"][0]["torre"]
    r = _vencer(store, s, h)
    assert r["estado"] == "vitoria" and r["premio"] is None
    assert store.wallet_balance("personagem", h["personagem_id"], "runas", NOW) == 0
    # O andar seguinte herda (sem provas).
    s = abrir_andar(store, s["id"], now=NOW + 900)
    assert "prova" not in s["combate"]


def test_o_andar_seguinte_herda_as_provas(store):
    h = heroi(store, "herdeiro")
    s = subida(store, h)
    r = _vencer(store, s, h)
    assert r["estado"] == "vitoria"
    s = abrir_andar(store, s["id"], now=NOW + 900)
    assert s["combate"]["prova"]["mecanica"] == "rastro" and s["combate"]["mundo"]["inimigos"] == []
