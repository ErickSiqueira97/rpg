"""Cartão 166 (auditoria 141, A6): o combate fecha a conta.

- O golpe vai no inimigo que o jogador nomeou, e a linha diz o PV dele antes e depois.
- A linha do ataque diz de onde vem o bônus (atributo, arma, proficiência e o resto).
"""

import re

from app.catalog import ensure_level_one_marks
from app.engine.dados import resumo_mecanico
from app.engine.resolve import resolve_action
from app.engine.sheet import blank_sheet
from app.story import Character
from conftest import em_combate  # noqa: E402

FORTE = {"forca": 14, "agilidade": 12, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 12}
AGIL = {"forca": 10, "agilidade": 16, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 12}


def _heroi(classe="espadachim", attrs=FORTE):
    return Character("c", "u", "Rin", "Porto", classe, "", attrs, ensure_level_one_marks(blank_sheet(classe, attrs)))


def _livro_caixa(**extra):
    """A luta do Livro-caixa: o Contrabandista ferido (7 PV) e o Comparsa que ele chamou (4 PV)."""
    world = {
        "vida": 40, "vidaMax": 40, "zona": "corpo", "condicoes": [], "inventario": [], "objetivoStatus": "ativa",
        "inimigos": [
            {"id": "suspeito_sal", "nome": "Contrabandista de Sal", "vida": 7, "vidaMax": 11, "ca": 5, "ataque": 3,
             "dado": 6, "zona": "corpo", "ativo": True, "final": True},
            {"id": "comparsa_sal", "nome": "Comparsa do armazém", "vida": 4, "vidaMax": 7, "ca": 5, "ataque": 3,
             "dado": 6, "zona": "corpo", "ativo": True},
        ],
    }
    world.update(extra)
    return em_combate(world)


def _atacar(world, acao, alvo="", heroi=None, seed="s"):
    intent = {"tipo": "ataque", "intencao": "atacar", "alvo": alvo}
    return resolve_action(character=heroi or _heroi(), world=world, action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=1000)


def _vida(world, chave):
    return next(int(e["vida"]) for e in world["inimigos"] if e["id"] == chave)


def _linha_do_ataque(res):
    return next(linha for linha in res["linhas"] if linha.startswith("⚔️ Ataque:"))


def _acerto(world, acao, alvo=""):
    for i in range(30):
        res = _atacar(dict(world, inimigos=[dict(e) for e in world["inimigos"]]), acao, alvo, seed=f"a{i}")
        if res["rolagem"] and res["rolagem"]["resultado"] == "sucesso":
            return res
    raise AssertionError("nenhum acerto em 30 sementes")


# ------------------------------------------------------------------ (b) o dano fecha o PV do alvo nomeado


def test_ataque_no_comparsa_acerta_o_comparsa_e_nao_o_contrabandista():
    res = _acerto(_livro_caixa(), "Ataco o comparsa do armazém", "Comparsa do armazém")
    dano = res["rolagem"]["dano"]
    assert dano > 0
    assert _vida(res["mundo"], "comparsa_sal") == max(0, 4 - dano)
    assert _vida(res["mundo"], "suspeito_sal") == 7


def test_alvo_nomeado_so_no_texto_tambem_vale():
    res = _acerto(_livro_caixa(), "Ataco o comparsa", "")
    assert _vida(res["mundo"], "comparsa_sal") < 4
    assert _vida(res["mundo"], "suspeito_sal") == 7


def test_sem_alvo_nomeado_segue_no_primeiro_da_luta():
    res = _acerto(_livro_caixa(), "Ataco", "")
    assert _vida(res["mundo"], "suspeito_sal") < 7
    assert _vida(res["mundo"], "comparsa_sal") == 4


def test_linha_do_ataque_mostra_pv_antes_e_depois_do_alvo():
    res = _acerto(_livro_caixa(), "Ataco o comparsa do armazém", "Comparsa do armazém")
    depois = _vida(res["mundo"], "comparsa_sal")
    assert f"Comparsa do armazém: 4 → {depois} PV" in _linha_do_ataque(res)
    assert depois == max(0, 4 - res["rolagem"]["dano"])


def test_alvo_do_golpe_vai_para_a_frente_e_o_cabecalho_mostra_ele():
    """O cabeçalho da cena (static/app.js, contextoDaCena) mostra o primeiro inimigo vivo da lista."""
    res = _acerto(_livro_caixa(), "Ataco o comparsa do armazém", "Comparsa do armazém")
    vivos = [e for e in res["mundo"]["inimigos"] if int(e["vida"]) > 0]
    if _vida(res["mundo"], "comparsa_sal") > 0:
        assert vivos[0]["id"] == "comparsa_sal"
    assert res["rolagem"]["alvoChave"] == "comparsa_sal"


def test_golpe_que_zera_o_alvo_mostra_zero():
    world = _livro_caixa()
    world["inimigos"][1]["vida"] = 1
    res = _acerto(world, "Ataco o comparsa do armazém", "Comparsa do armazém")
    assert _vida(res["mundo"], "comparsa_sal") == 0
    assert "Comparsa do armazém: 1 → 0 PV" in _linha_do_ataque(res)


# ------------------------------------------------------------------ (a) o bônus diz de onde vem


def _arqueiro(zona):
    return em_combate({
        "vida": 40, "vidaMax": 40, "zona": zona, "condicoes": [], "inventario": [], "objetivoStatus": "ativa",
        "equipados": {"arma": {"id": "maca"}, "distancia": {"id": "arco_curto"}},
        "inimigos": [{"id": "suspeito_sal", "nome": "Contrabandista de Sal", "vida": 40, "vidaMax": 40, "ca": 12,
                      "ataque": 3, "dado": 6, "zona": "corpo", "ativo": True, "final": True}],
    })


def _bonus_da_linha(linha):
    achou = re.match(r"⚔️ Ataque: (\d+) \+ (\d+) = (\d+)", linha)
    return int(achou[2]) if achou else None


def test_bonus_que_muda_com_a_distancia_diz_a_arma_e_o_atributo():
    heroi = _heroi("cacador", AGIL)
    longe = _linha_do_ataque(_atacar(_arqueiro("longe"), "Atiro no contrabandista", "Contrabandista de Sal", heroi))
    perto = _linha_do_ataque(_atacar(_arqueiro("corpo"), "Ataco o contrabandista", "Contrabandista de Sal", heroi,
                                     seed="t"))
    assert "bônus +5: Agilidade +3 (Arco curto), proficiência +2" in longe
    assert "bônus +2: Força +0 (Maça), proficiência +2" in perto


def test_bonus_somado_bate_com_as_origens_nomeadas():
    world = _livro_caixa(bencao={"fonte": "Bênção do Lume", "dado": 4, "rodadas": 10})
    res = _atacar(world, "Ataco o contrabandista", "Contrabandista de Sal")
    linha = _linha_do_ataque(res)
    achou = re.search(r"bônus ([+−-]\d+): (.+?)(?: · |$)", linha)
    assert achou, linha
    partes = re.findall(r"([+−-])(\d+)", achou[2])
    soma = sum(int(v) * (1 if s == "+" else -1) for s, v in partes)
    assert soma == res["rolagem"]["mod"] == int(achou[1].replace("−", "-"))
    assert "bênção +" in achou[2]
    # A mesa de dados também nomeia a bênção (antes caía em "Outros bônus").
    assert any(str(n).startswith("bênção +") for n in res["rolagem"]["notas"])


# ------------------------------------------------------------------ bônus que varia no meio da luta (Bambu, Escolta 29/12)
def test_forjado_na_luta_que_sobe_e_zera_e_nomeado_com_o_porque():
    """Errar sobe o bônus +1 (Forjado na Luta) e acertar zera: +5, +6, +7, +5. Cada número diz de onde veio."""
    heroi = _heroi("espadachim", AGIL)
    heroi.sheet["traco"] = "forjado_na_luta"
    world = _livro_caixa()
    vistos = []
    for i in range(12):
        alvo_ca = 1 if int(world.get("forjadoAcumulo") or 0) >= 2 else 40
        for e in world["inimigos"]:
            e.update(ca=alvo_ca, vida=99)
        res = _atacar(world, "ataco o contrabandista", "Contrabandista de Sal", heroi=heroi, seed=f"f{i}")
        world = res["mundo"]
        linha = _linha_do_ataque(res)
        bonus = int(re.search(r"bônus ([+-]\d+):", linha)[1])
        vistos.append(bonus)
        forjado = re.search(r"Forjado na Luta \(\+1 por erro seguido, até \+3; zera no acerto\) \+(\d)", linha)
        assert bonus == 5 + (int(forjado[1]) if forjado else 0), linha
        # O cartão da mesa (o que o jogador vê ao vivo; a linha do ataque só volta no histórico) diz o mesmo.
        mods = {m["rotulo"]: m["valor"] for m in resumo_mecanico(res["rolagem"])["modificadores"]}
        assert sum(mods.values()) == bonus, mods
        assert mods.get("Forjado na Luta (+1 por erro seguido, até +3; zera no acerto)", 0) == (int(forjado[1]) if forjado else 0)
    assert {5, 6, 7} <= set(vistos), vistos


def test_corrente_de_golpes_nomeada_com_o_porque():
    heroi = _heroi("espadachim", AGIL)
    heroi.sheet.setdefault("habilidades", []).append("combo")
    world = _livro_caixa(corrente=2)
    res = _atacar(world, "ataco o contrabandista", "Contrabandista de Sal", heroi=heroi)
    assert "Corrente de Golpes (+1 por acerto seguido, até +3; zera no erro) +2" in _linha_do_ataque(res)
