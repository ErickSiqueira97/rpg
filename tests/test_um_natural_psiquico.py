"""1 natural com 1d6 psíquico: a fraqueza da Via Rancor (decisão da Sasa, opção A).

Regra: "1 natural numa técnica de Rancor: 1d6 psíquico em si". Vale em toda técnica de Rancor
(ataque, utilidade, vigor, cura), na missão e na saga, no mesmo turno, somando a qualquer outro
dano. Não vale em teste de perícia, salvaguarda, ataque com arma nem em técnica de outra Via
(1 natural só decide jogada de ataque: docs/decisoes.md). Duelo e treino não têm técnicas.

O d20 é forçado pela origem do gerador ("|tecnica", "|teste", "|ataque"), sem depender da ordem
em que o motor rola os outros dados.
"""

import random

import pytest

import app.engine.resolve as R
import app.engine.rng as rng_mod
from app.engine.resolve import resolve_action
from app.story import Character
from conftest import em_combate, no_motor  # noqa: E402

ATTRS = {"forca": 14, "agilidade": 14, "vigor": 12, "percepcao": 14, "intelecto": 16, "essencia": 14}
TECNICA = {"tipo": "tecnica", "intencao": "tecnica", "circulo": 1}


def forcar_d20(monkeypatch, valor=1, origens=("tecnica",)):
    original = rng_mod.roll_d20

    def falso(rng, vantagem, desvantagem):
        origem = str(getattr(rng, "origem", ""))
        if any(origem.endswith("|" + o) for o in origens):
            # Consome o dado (a sequência do resto não muda) e anota o valor forçado para a mesa.
            random.Random.randint(rng, 1, 20)
            registro = rng_mod._REGISTRO.get()
            if registro is not None:
                registro.append({"origem": origem, "lados": 20, "valor": valor})
            return [valor], valor, "normal"
        return original(rng, vantagem, desvantagem)

    no_motor(monkeypatch, "roll_d20", falso)


def ficha(via="rancor", deck=(), **extra):
    base = {"classeId": "exorcista", "nivel": 3, "reserva": "plena", "viaId": via, "peMax": 14,
            "salvaguardas": ["percepcao", "essencia"], "pericias": [], "tecnicasConcedidas": list(deck), "deck": list(deck)}
    base.update(extra)
    return base


def mundo(vida=20, inimigos=True, **extra):
    base = {"vida": vida, "vidaMax": 20, "pe": 14, "peMax": 14, "energia": 14, "zona": "corpo", "inimigos": []}
    if inimigos:
        base["inimigos"] = [{"id": "guarda", "nome": "Guarda", "vida": 60, "vidaMax": 60, "ca": 12, "ativo": True,
                             "zona": "corpo", "ataque": 4, "dado": 6, "danoMod": 2, "salvaguarda": -20}]
    base.update(extra)
    return base


def turno(acao, sheet, world, *, intent=TECNICA, seed="s", mode="missao", profile="normal"):
    heroi = Character("c", "u", "Lia", "Porto", "Exorcista", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world), action=acao, intent=intent, seed=seed,
                          mode=mode, profile=profile, abertura=False, now=0)


def recuo(res) -> int:
    linha = next((l for l in res["linhas"] if "de dano psíquico" in l), "")
    if not linha:
        return 0
    return int(linha.split("1 natural! -")[1].split()[0])


def sem_recuo(monkeypatch):
    no_motor(monkeypatch, "_recuo_rancor", lambda *a, **k: [])


CASOS_RANCOR = [
    ("ataque", "uso Toque do Rancor no guarda", ["rancor_toque"], True),
    ("vigor", "uso Casca de Ressentimento", ["rancor_casca"], True),
    ("utilidade em combate", "uso Voz de Bronze no guarda", ["magia_ordem_mental"], True),
    ("utilidade da Via *", "uso Folhear o Amanhã", ["magia_adivinhacao"], True),
    ("cura sem deck", "uso uma técnica de cura em mim", [], True),
]


# ------------------------------------------------------------------ item 1: a regra em toda técnica de Rancor


@pytest.mark.parametrize("mode", ["missao", "saga"])
@pytest.mark.parametrize("nome,acao,deck,combate", CASOS_RANCOR, ids=[c[0] for c in CASOS_RANCOR])
def test_1_natural_em_tecnica_de_rancor_aplica_1d6_psiquico(monkeypatch, mode, nome, acao, deck, combate):
    forcar_d20(monkeypatch)
    intent = {**TECNICA, "cura": True} if "cura" in nome else TECNICA
    res = turno(acao, ficha(deck=deck), mundo(vida=20, inimigos=combate), intent=intent, mode=mode)
    valor = recuo(res)
    assert 1 <= valor <= 6, res["linhas"]
    assert res["rolagem"]["usado"] == 1


@pytest.mark.parametrize("nome,acao,deck,combate", CASOS_RANCOR, ids=[c[0] for c in CASOS_RANCOR])
def test_psiquico_soma_ao_resto_do_turno_e_nao_substitui(monkeypatch, nome, acao, deck, combate):
    """Mesmo turno, mesma semente: a única diferença na vida é o d6 do recuo."""
    forcar_d20(monkeypatch)
    intent = {**TECNICA, "cura": True} if "cura" in nome else TECNICA
    vida = 12 if "cura" in nome else 20  # a cura precisa de espaço para não esconder o recuo no teto
    com = turno(acao, ficha(deck=deck), mundo(vida=vida, inimigos=combate), intent=intent)
    sem_recuo(monkeypatch)
    sem = turno(acao, ficha(deck=deck), mundo(vida=vida, inimigos=combate), intent=intent)
    valor = recuo(com)
    pv = lambda r: int(r["mundo"]["vida"]) + int(r["mundo"].get("vidaTemp") or 0)  # noqa: E731
    assert valor and pv(sem) - pv(com) == valor, (com["linhas"], sem["linhas"])


def test_recuo_cai_no_mesmo_turno_do_ataque_com_golpe_inimigo_somado(monkeypatch):
    forcar_d20(monkeypatch)
    res = turno("uso Toque do Rancor no guarda", ficha(deck=["rancor_toque"]), mundo(vida=20))
    linhas = res["linhas"]
    i_tec = next(i for i, l in enumerate(linhas) if "Toque do Rancor" in l)
    i_rec = next(i for i, l in enumerate(linhas) if "de dano psíquico" in l)
    assert i_tec < i_rec  # o recuo vem logo depois do resultado da técnica
    golpe = sum(int(l.split("·")[1].split()[0]) for l in linhas if l.startswith("🛡️ Guarda ataca") and "acerto" in l)
    assert res["mundo"]["vida"] == 20 - recuo(res) - golpe


def test_valores_do_recuo_ficam_entre_1_e_6_e_cobrem_o_dado(monkeypatch):
    forcar_d20(monkeypatch)
    vistos = set()
    for n in range(80):
        res = turno("uso Voz de Bronze no vigia", ficha(deck=["magia_ordem_mental"]), mundo(inimigos=False), seed=f"s{n}")
        valor = recuo(res)
        assert 1 <= valor <= 6
        vistos.add(valor)
    assert vistos == {1, 2, 3, 4, 5, 6}


@pytest.mark.parametrize("valor", [2, 10, 20])
def test_sem_1_natural_nao_ha_recuo(monkeypatch, valor):
    forcar_d20(monkeypatch, valor)
    res = turno("uso Toque do Rancor no guarda", ficha(deck=["rancor_toque"]), mundo())
    assert recuo(res) == 0


def test_tecnica_de_outra_via_com_1_natural_nao_causa_psiquico(monkeypatch):
    forcar_d20(monkeypatch)
    res = turno("lanço Raio de Gelo no guarda", ficha(via="grimorio", deck=["grimorio_raio_gelo"]), mundo())
    assert recuo(res) == 0 and res["rolagem"]["usado"] == 1
    # Heroi de Rancor usando técnica de outra Via (Grimório): a fraqueza é da técnica de Rancor.
    res = turno("uso Grilhão de Geada no guarda", ficha(deck=["magia_prender"]), mundo())
    assert recuo(res) == 0


def test_teste_de_pericia_com_1_natural_e_queda_so_tem_o_dano_da_queda(monkeypatch):
    """O caso da escada: falha com dano de queda. 1 natural não decide teste (decisões), sem psíquico."""
    forcar_d20(monkeypatch, origens=("teste",))
    intent = {"tipo": "pericia", "pericia": "atletismo", "intencao": "agir", "dificuldade": "media", "vantagem": "nenhuma",
              "falha": "dano_medio", "condicao": "", "alvo": "escada"}
    res = turno("desço a escada podre correndo", ficha(), mundo(inimigos=False), intent=intent)
    assert res["rolagem"]["usado"] == 1 and res["rolagem"]["resultado"] == "falha"
    assert recuo(res) == 0 and not any("psíquico" in l for l in res["linhas"])
    assert any(l.startswith("Dano ") for l in res["linhas"])


def test_salvaguarda_e_ataque_com_arma_com_1_natural_nao_causam_psiquico(monkeypatch):
    forcar_d20(monkeypatch, origens=("teste", "ataque"))
    salva = {"tipo": "salvaguarda", "atributo": "agilidade", "intencao": "agir", "dificuldade": "media",
             "vantagem": "nenhuma", "falha": "dano_leve", "condicao": "", "alvo": "armadilha"}
    res = turno("salto da armadilha", ficha(), mundo(inimigos=False), intent=salva)
    assert res["rolagem"]["usado"] == 1 and recuo(res) == 0
    ataque = {"tipo": "ataque", "intencao": "atacar", "alvo": "guarda", "vantagem": "nenhuma"}
    res = turno("ataco o guarda com a adaga", ficha(), mundo(), intent=ataque)
    assert res["rolagem"]["usado"] == 1 and recuo(res) == 0


def test_duelo_e_treino_nao_tem_tecnicas_nem_psiquico():
    from app.engine.duel import fight, make_profile

    a = make_profile("exorcista", ATTRS, 3, nome="A")
    b = make_profile("espadachim", ATTRS, 3, nome="B")
    for n in range(30):
        assert not any("psíquico" in l for l in fight(dict(a), dict(b), f"d{n}")["linhas"])


# ------------------------------------------------------------------ item 2: o jogador vê o psíquico


@pytest.mark.parametrize("nome,acao,deck,combate", CASOS_RANCOR, ids=[c[0] for c in CASOS_RANCOR])
def test_log_resumo_e_mesa_mostram_o_recuo(monkeypatch, nome, acao, deck, combate):
    forcar_d20(monkeypatch)
    intent = {**TECNICA, "cura": True} if "cura" in nome else TECNICA
    res = turno(acao, ficha(deck=deck), mundo(vida=20, inimigos=combate), intent=intent)
    valor = recuo(res)
    linha = next(l for l in res["linhas"] if "de dano psíquico" in l)
    # Mensagem curta, o número do d6 e a vida logo depois do recuo.
    assert linha.startswith(f"💥 1 natural! -{valor} de dano psíquico") and f"d6 = {valor}" in linha and "Vida " in linha
    assert res["rolagem"]["psiquico"] == valor
    assert res["mundo"]["ultimaRolagem"]["psiquico"] == valor and "_recuoRancor" not in res["mundo"]
    mesa = res["mesa"]
    assert mesa["resumo"]["psiquico"] == valor
    grupo = next(g for g in mesa["grupos"] if g["rotulo"] == "Recuo de Rancor")
    assert grupo["dados"] == [{"tipo": "d6", "valor": valor}] and grupo["quem"] == "jogador"
    assert grupo["danoConta"]["final"] == valor and grupo["danoConta"]["tipo"] == "psíquico"
    assert grupo["pv"]["antes"] - grupo["pv"]["depois"] <= valor
    # O 1 que causou o recuo aparece na mesa, também em cura e vigor (onde o d20 normalmente some).
    # (Na utilidade, o d20 de resistência do alvo sai do mesmo gerador e entra no mesmo cartão.)
    assert any(g["dados"][0] == {"tipo": "d20", "valor": 1} for g in mesa["grupos"])


def test_sem_recuo_o_resumo_nao_ganha_campo_psiquico(monkeypatch):
    forcar_d20(monkeypatch, 15)
    res = turno("uso Toque do Rancor no guarda", ficha(deck=["rancor_toque"]), mundo())
    assert "psiquico" not in res["rolagem"] and "psiquico" not in res["mesa"]["resumo"]
    assert not any(g["rotulo"] == "Recuo de Rancor" for g in res["mesa"]["grupos"])


def test_cliente_mostra_o_psiquico_e_a_versao_do_modulo_mudou():
    from pathlib import Path

    raiz = Path(__file__).resolve().parent.parent / "static"
    js = (raiz / "mesa" / "mesa-jogo.js").read_text(encoding="utf-8")
    assert "1 natural! -${r.psiquico} de dano psíquico" in js
    assert js.count("placar.psiquico") >= 2  # cartão e destaque por cima da mesa
    for nome in ("app.js", "grupo.js", "duelo-tela.js"):
        assert "mesa-jogo.js?v=22" in (raiz / nome).read_text(encoding="utf-8")


# ------------------------------------------------------------------ item 3: proteções de vida


def forcar_d6_do_recuo(monkeypatch, valor):
    original = rng_mod.roll_die

    def falso(rng, lados):
        if str(getattr(rng, "origem", "")).endswith("|recuo"):
            random.Random.randint(rng, 1, lados)
            registro = rng_mod._REGISTRO.get()
            if registro is not None:
                registro.append({"origem": rng.origem, "lados": lados, "valor": valor})
            return valor
        return original(rng, lados)

    no_motor(monkeypatch, "roll_die", falso)


def test_fora_de_combate_o_recuo_nunca_baixa_de_1_pv(monkeypatch):
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 6)
    res = turno("uso Voz de Bronze no vigia", ficha(deck=["magia_ordem_mental"]), mundo(vida=3, inimigos=False))
    assert res["mundo"]["vida"] == 1 and not res["mundo"].get("caiuA0")
    assert recuo(res) == 2  # 6 no dado, 2 aplicados: fica com 1 PV
    assert any("fica com 1 PV" in l for l in res["linhas"])
    assert res["rolagem"]["psiquico"] == 2 and res["rolagem"]["psiquicoD6"] == 6 and res["rolagem"]["psiquicoPoupado"]
    assert res["mesa"]["resumo"]["psiquicoPoupado"] is True
    grupo = next(g for g in res["mesa"]["grupos"] if g["rotulo"] == "Recuo de Rancor")
    assert grupo["dados"] == [{"tipo": "d6", "valor": 6}] and grupo["pv"] == {"antes": 3, "depois": 1}


def test_fora_de_combate_com_1_pv_o_recuo_nao_tira_nada(monkeypatch):
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 4)
    res = turno("uso Folhear o Amanhã", ficha(deck=["magia_adivinhacao"]), mundo(vida=1, inimigos=False))
    assert res["mundo"]["vida"] == 1
    linha = next(l for l in res["linhas"] if "Recuo de Rancor" in l)
    assert "d6 = 4" in linha and "sem dano" in linha
    assert res["rolagem"]["psiquico"] == 0 and res["rolagem"]["psiquicoD6"] == 4


def test_tecnica_que_derruba_o_ultimo_inimigo_nao_deixa_o_heroi_preso_em_0_pv(monkeypatch):
    """Sem inimigo de pé depois da técnica, não há luta para resolver o caído: o recuo para em 1 PV."""
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 6)
    world = mundo(vida=2)
    world["inimigos"][0]["vida"] = 10
    res = turno("uso Lacre do Avesso no guarda", ficha(deck=["magia_selamento"]), world)
    assert res["mundo"]["inimigos"][0].get("selado") and res["mundo"]["vida"] == 1
    assert not res["mundo"].get("caiuA0") and "inconsciente" not in (res["mundo"].get("condicoes") or [])


def test_em_combate_o_recuo_pode_derrubar_e_valem_os_testes_contra_a_morte(monkeypatch):
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 6)
    res = turno("uso Toque do Rancor no guarda", ficha(deck=["rancor_toque"]), mundo(vida=3))
    m = res["mundo"]
    assert m["vida"] == 0 and m.get("caiuA0") and not m.get("morto")
    assert any("0 PV" in l and "contra a morte" in l for l in res["linhas"])
    assert m["morte"]["falhas"] <= 2  # o recuo em si não conta falha; golpes no caído seguem a regra
    from app.engine.resolve import aviso_caido

    assert aviso_caido(m) or m.get("derrota")
    if not m.get("derrota") and not (m.get("morte") or {}).get("estavel"):
        proximo = turno("ataco o guarda", ficha(deck=["rancor_toque"]), m, intent={"tipo": "ataque", "intencao": "atacar"}, seed="s2")
        assert any("Contra a morte" in l for l in proximo["linhas"])  # a próxima ação é o teste contra a morte


def test_recuo_nao_e_dano_massivo_na_saga_brutal(monkeypatch):
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 6)
    world = mundo(vida=1, vidaMax=4)
    res = turno("uso Toque do Rancor no guarda", ficha(deck=["rancor_toque"]), world, mode="saga", profile="brutal")
    assert res["mundo"]["vida"] == 0 and not res["mundo"].get("morto")
    assert res["mundo"].get("causaMorte") != "dano_massivo"


def test_pv_temporario_absorve_o_recuo_primeiro(monkeypatch):
    forcar_d20(monkeypatch)
    forcar_d6_do_recuo(monkeypatch, 5)
    sem_golpe = mundo(vida=10, vidaTemp=8)
    sem_golpe["inimigos"][0]["ataque"] = -50  # o guarda erra: só o recuo conta
    res = turno("uso Toque do Rancor no guarda", ficha(deck=["rancor_toque"]), sem_golpe)
    assert res["mundo"]["vida"] == 10 and res["mundo"]["vidaTemp"] == 3
