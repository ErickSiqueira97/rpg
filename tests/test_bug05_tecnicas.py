"""Bugs 2, 5, 6 e 20 do playtest de 15/12 (noite): a técnica nomeada é a técnica resolvida, em toda tela."""
import json

from app.engine.dados import resumo_mecanico
from app.engine.resolve import resolve_action
from app.story import Character
from app.techniques import estado_tecnicas

ATTRS = {"forca": 12, "agilidade": 14, "vigor": 12, "percepcao": 12, "intelecto": 16, "essencia": 14}
DECK = ["magia_adivinhacao", "aura_impacto", "aura_pele_ferro", "aura_punho", "magia_gravidade"]


def _kong():
    sheet = {"classeId": "punho_de_aura", "nivel": 2, "reserva": "plena", "viaId": "aura", "peMax": 6,
             "tecnicasConcedidas": list(DECK), "deck": list(DECK)}
    return Character("c", "u", "Kong", "Porto", "Lutador", "", dict(ATTRS), sheet)


def _mundo(**extra):
    w = {"vida": 19, "vidaMax": 19, "pe": 6, "peMax": 6, "energia": 6, "zona": "corpo", "condicoes": [], "inventario": [],
         "inimigos": [], "npcs": [{"nome": "Severina", "papel": "guardiã", "presente": True}], "lugar": "Arquivo"}
    w.update(extra)
    return w


def _turno(texto, intent, mundo=None):
    return resolve_action(character=_kong(), world=json.loads(json.dumps(mundo or _mundo())), action=texto, intent=intent,
                          seed="s", mode="missao", profile="normal", abertura=False, now=0)


def test_bug05_tecnica_que_nao_fere_citando_npc_conjura_em_vez_de_perguntar_se_e_ataque():
    res = _turno("Uso a técnica Folhear o Amanhã para ver o que a Severina esconde",
                 {"tipo": "ataque", "intencao": "atacar", "alvo": "Severina"})
    texto = "\n".join(res["linhas"])
    assert "Isso é um ataque" not in texto and "Folhear o Amanhã" in texto
    assert res["mundo"]["pe"] == 6 - estado_custo("magia_adivinhacao")


def estado_custo(tid):
    return next(t["custoPe"] for t in estado_tecnicas(_kong().sheet, ATTRS)["tecnicas"] if t["id"] == tid)


def test_bug05_mantenho_a_tecnica_ativa_nao_conjura_nem_cobra():
    res = _turno("Mantenho Pele de Ferro ativa e observo a sala", {"tipo": "tecnica", "intencao": "tecnica"})
    assert res["mundo"]["pe"] == 6 and not any("Pele de Ferro" in linha for linha in res["linhas"])


def test_bug05_conjurar_nao_e_viajar():
    from app.mapas import mover_por_texto  # noqa: F401  (o motor de viagem existe; a técnica não passa por ele)

    res = _turno("Uso Folhear o Amanhã e volto à Sede", {"tipo": "tecnica", "intencao": "tecnica"},
                 _mundo(roteiroId="farol-de-vespera"))
    assert not any(linha.startswith("🧭") for linha in res["linhas"])


def test_bug20_tecnica_ofensiva_nomeada_com_alvo_e_a_resolvida():
    lobo = {"id": "lobo", "nome": "Kong", "vida": 30, "vidaMax": 30, "ca": 12, "ataque": 4, "dado": 6, "danoMod": 2,
            "zona": "corpo", "ativo": True, "salvaguarda": -20}
    res = _turno("Peso do Poço contra Kong", {"tipo": "tecnica", "intencao": "tecnica", "alvo": "Kong"}, _mundo(inimigos=[lobo]))
    texto = "\n".join(res["linhas"])
    assert "Peso do Poço" in texto and "Pele de Ferro" not in texto
    assert int(res["mundo"].get("vidaTemp") or 0) == 0


def test_bug06_rotulo_da_especializacao_no_teste():
    rolagem = {"tipo": "teste", "rotulo": "Intuição", "dados": [10], "usado": 10, "mod": 5, "total": 15, "cd": 12,
               "resultado": "sucesso", "atributo": "percepcao", "modAtributo": 1, "prof": 2, "especializacao": 2}
    partes = {p["rotulo"]: p["valor"] for p in resumo_mecanico(rolagem)["modificadores"]}
    assert partes == {"Percepção": 1, "Proficiência": 2, "Especialização": 2}


def test_bug06_ficha_mostra_o_total_da_pericia():
    from app.rotas_comum import _total_da_pericia

    sheet = {"nivel": 2, "especializacao": []}
    assert _total_da_pericia("intuicao", sheet, {"percepcao": 12}) == {"total": 3, "origem": "Percepção +1 · proficiência +2"}
