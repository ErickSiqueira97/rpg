"""Cartão 421 (QA): ataque do inimigo rotulado "Erro" e reação cobrando PE sem o jogador ver por quê.

Quando o golpe passa da defesa e a reação do herói o desfaz (o Escudo de Tinta, -2 PE), a mesa de dados mostrava
"15 contra a defesa 12 · Erro" e o PE caía sem nada na mesa dizer qual reação disparou. Agora a conta do ataque
leva o resultado "evitado", a reação e o PE que ela custou. O disparo automático da reação não muda (DECISOES.md,
Fase 1: "a reação continua automática")."""
import json

from app.engine.acao_inimigos import _nota_do_ataque, _react_on_hit
from app.engine.resolve import resolve_action
from app.story import Character
from conftest import em_combate  # noqa: E402
from test_nota91_deck_e_escudo import ATTRS, _grimorista


def test_reacao_que_evita_o_golpe_vai_para_o_registro():
    world = {"pe": 10, "peMax": 10, "energia": 10, "zona": "corpo"}
    registro: dict = {}
    _linhas, ainda_acerta = _react_on_hit(world, _grimorista(), 15, 12, registro)
    assert not ainda_acerta
    assert registro == {"nome": "Escudo de Tinta", "efeito": "+5 de defesa", "pe": 2}


def test_reacao_que_nao_dispara_deixa_o_registro_vazio():
    registro: dict = {}
    _linhas, ainda_acerta = _react_on_hit({"pe": 10, "peMax": 10, "energia": 10, "zona": "corpo"}, _grimorista(),
                                          17, 12, registro)
    assert ainda_acerta and registro == {}


def test_nota_do_ataque_evitado_nao_diz_erro():
    evitou = {"nome": "Escudo de Tinta", "efeito": "+5 de defesa", "pe": 2}
    nota = _nota_do_ataque(13, 2, 15, 12, False, False, evitou)
    assert nota == {"usado": 13, "mod": 2, "total": 15, "ca": 12, "resultado": "evitado", "reacao": evitou}
    # Erro de verdade (abaixo da defesa, sem reação) continua "erro"; acerto e crítico como antes.
    assert _nota_do_ataque(5, 2, 7, 12, False, False, {})["resultado"] == "erro"
    assert _nota_do_ataque(13, 2, 15, 12, False, True, {})["resultado"] == "acerto"
    assert _nota_do_ataque(20, 2, 22, 12, True, True, {})["resultado"] == "critico"


def test_mesa_recebe_o_ataque_evitado_com_a_reacao_e_o_pe():
    heroi = Character("c", "u", "Lia", "Porto", "Grimorista", "", dict(ATTRS), _grimorista())
    world = em_combate({"vida": 30, "vidaMax": 30, "pe": 10, "peMax": 10, "energia": 10, "zona": "corpo",
                        "condicoes": [], "inventario": [],
                        "inimigos": [{"id": "lobo", "nome": "Lobo", "vida": 80, "vidaMax": 80, "ca": 12, "ataque": 8,
                                      "dado": 6, "danoMod": 2, "zona": "corpo", "ativo": True, "salvaguarda": -20}]})
    for n in range(300):
        res = resolve_action(character=heroi, world=json.loads(json.dumps(world)), action="Observo o lobo",
                             intent={"tipo": "nenhum", "intencao": "nenhum"}, seed=f"n91-escudo-{n}", mode="missao",
                             profile="normal", abertura=False, now=1000)
        if "Escudo de Tinta" not in "\n".join(res["linhas"]):
            continue
        ataques = [g["ataque"] for g in (res.get("mesa") or {}).get("grupos", []) if g.get("ataque")]
        evitados = [a for a in ataques if a["resultado"] == "evitado"]
        assert len(evitados) == 1, ataques
        a = evitados[0]
        assert a["total"] >= a["ca"]  # o golpe passava da defesa: por isso não é "erro"
        assert a["reacao"] == {"nome": "Escudo de Tinta", "efeito": "+5 de defesa", "pe": 2}
        return
    raise AssertionError("o Escudo de Tinta nunca disparou")
