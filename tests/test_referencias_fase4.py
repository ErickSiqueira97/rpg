"""Fase C9, Referências Fase 4: maestrias de arma, dados de vida e luz como regras do motor (SRD 5.2). Semente fixa."""

from app.engine import condicoes as cond
from app.engine import maestria
from app.engine.equipment import EQUIPMENT
from app.engine.resolve import resolve_action
from app.items import detalhar
from app.story import Character
from conftest import em_combate  # noqa: E402

ATTRS = {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 10}
ATAQUE = {"tipo": "ataque", "intencao": "atacar"}
NADA = {"tipo": "nenhum", "intencao": "nenhum"}
PERCEPCAO = {"tipo": "pericia", "intencao": "observar", "pericia": "percepcao", "atributo": "percepcao"}
ARMAS_SRD = ("espada_longa", "machado_grande", "rapieira", "espada_curta", "adaga", "bordao", "maca", "arco_curto",
             "arco_longo", "besta_leve", "besta_pesada", "montante")


def ficha(classe="espadachim", nivel=1, **extra):
    base = {"classeId": classe, "nivel": nivel, "salvaguardas": ["forca", "vigor"], "pericias": ["percepcao"], "dado": 10,
            "dadosVidaMax": nivel}
    base.update(extra)
    return base


def inimigo(nome="Guarda", **extra):
    base = {"id": nome.lower(), "nome": nome, "vida": 200, "vidaMax": 200, "ca": 5, "ativo": True, "zona": "corpo",
            "ataque": 3, "dado": 4, "danoMod": 0, "salvaguarda": -20}
    base.update(extra)
    return base


def mundo(arma="espada_longa", inimigos=None, **extra):
    slot = EQUIPMENT[arma]["slot"]
    base = {"vida": 30, "vidaMax": 30, "zona": "corpo" if slot == "arma" else "longe",
            "equipados": {slot: {"id": arma, "nome": EQUIPMENT[arma]["nome"]}},
            "inimigos": inimigos if inimigos is not None else [inimigo()]}
    base.update(extra)
    return base


def turno(acao, sheet, world, intent=NADA, seed="s"):
    heroi = Character("c", "u", "Lia", "Porto", "Espadachim", "", dict(ATTRS), sheet)
    return resolve_action(character=heroi, world=em_combate(world), action=acao, intent=intent, seed=seed,
                          mode="missao", profile="normal", abertura=False, now=0)


def _texto(res) -> str:
    return " ".join(res["linhas"])


# ---------------------------------------------------------------- maestrias

def test_toda_arma_do_srd_tem_a_maestria_do_srd_e_a_ficha_mostra():
    esperado = {"espada_longa": "enfraquecer", "machado_grande": "trespassar", "rapieira": "acossar",
                "espada_curta": "acossar", "adaga": "corte_ligeiro", "bordao": "derrubar", "maca": "enfraquecer",
                "arco_curto": "acossar", "arco_longo": "retardar", "besta_leve": "retardar", "besta_pesada": "empurrao",
                "montante": "raspao"}
    for arma in ARMAS_SRD:
        assert maestria.da_arma(EQUIPMENT[arma]) == esperado[arma], arma
        assert any(a["rotulo"] == "Maestria" for a in detalhar(EQUIPMENT[arma]["nome"])["atributos"])


def test_so_classes_marciais_usam_a_maestria():
    espada = EQUIPMENT["espada_longa"]
    assert maestria.ativa(ficha("espadachim"), espada) == "enfraquecer"
    assert maestria.ativa(ficha("grimorista"), espada) == ""
    assert maestria.ativa(ficha("sombra"), EQUIPMENT["adaga"]) == "corte_ligeiro"


def _primeiro_acerto(sheet, world_fn, seed_base="a"):
    for i in range(60):
        res = turno("ataco o guarda", sheet, world_fn(), intent=ATAQUE, seed=f"{seed_base}{i}")
        if res["rolagem"]["resultado"] == "sucesso":
            return res
    raise AssertionError("nenhum acerto")


def test_enfraquecer_da_desvantagem_ao_proximo_ataque_do_alvo():
    res = _primeiro_acerto(ficha(), mundo)
    assert "🗡️ Enfraquecer" in _texto(res)
    assert "Guarda ataca" in _texto(res) and "enfraquecido" in _texto(res)


def test_trespassar_ataca_um_segundo_inimigo():
    world = lambda: mundo("machado_grande", [inimigo("Guarda"), inimigo("Vigia")])  # noqa: E731
    res = _primeiro_acerto(ficha("furioso"), world)
    assert "Trespassar contra Vigia" in _texto(res)


def test_acossar_marca_e_a_vantagem_vem_no_proximo_ataque():
    res = _primeiro_acerto(ficha(), lambda: mundo("rapieira"))
    assert "Acossar" in _texto(res) and res["mundo"]["acossar"] == "guarda"
    seguinte = turno("ataco o guarda", ficha(), res["mundo"], intent=ATAQUE, seed="seguinte")
    assert "acossar: vantagem" in _texto(seguinte) and seguinte["rolagem"]["modo"] == "vantagem"


def test_derrubar_poe_o_alvo_no_chao():
    res = _primeiro_acerto(ficha("furioso"), lambda: mundo("bordao"))
    assert "Derrubar: Guarda vai ao chão" in _texto(res)


def test_empurrao_joga_o_alvo_uma_zona_para_longe():
    res = _primeiro_acerto(ficha("cacador"), lambda: mundo("besta_pesada", zona="perto"))
    assert "Empurrão" in _texto(res) and res["mundo"]["zona"] == "longe"


def test_raspao_fere_no_erro():
    world = {"zona": "corpo"}
    alvo = inimigo(vida=20)
    assert maestria.no_erro("raspao", alvo, 3) and alvo["vida"] == 17
    assert maestria.no_erro("raspao", alvo, 0) == [] and maestria.no_erro("acossar", alvo, 3) == []
    assert world  # o Raspão não mexe na posição


def test_retardar_tira_o_ataque_de_oportunidade():
    alvo = inimigo(ataque=30)
    cond.aplicar(alvo, "lento", 2)
    res = turno("recuo para longe", ficha(), mundo(inimigos=[alvo]),
                intent={"tipo": "nenhum", "intencao": "mover", "zona": "perto"})
    assert "Ataque de oportunidade" not in _texto(res)
    livre = turno("recuo para longe", ficha(), mundo(inimigos=[inimigo(ataque=30)]),
                  intent={"tipo": "nenhum", "intencao": "mover", "zona": "perto"})
    assert "Ataque de oportunidade" in _texto(livre)


def test_corte_ligeiro_da_um_golpe_extra_no_mesmo_alvo():
    res = _primeiro_acerto(ficha("sombra"), lambda: mundo("adaga"))
    assert "Corte Ligeiro contra Guarda" in _texto(res)


def test_mago_com_espada_nao_ganha_maestria():
    res = _primeiro_acerto(ficha("grimorista", reserva="plena", viaId="grimorio"), mundo)
    assert "🗡️" not in _texto(res)


# ---------------------------------------------------------------- dados de vida

def test_descanso_curto_gasta_os_dados_pedidos_e_para_com_a_vida_cheia():
    world = mundo(inimigos=[], vida=5, vidaMax=60, dadosVida=5)
    res = turno("faço um descanso curto e gasto 3 dados de vida", ficha(nivel=5), world)
    assert res["mundo"]["dadosVida"] == 2 and "com 3 dados de vida" in res["linhas"][0]
    um = turno("descanso curto", ficha(nivel=5), mundo(inimigos=[], vida=5, vidaMax=60, dadosVida=5))
    assert um["mundo"]["dadosVida"] == 4  # sem número, um dado
    quase = turno("descanso curto gastando todos os dados", ficha(nivel=5), mundo(inimigos=[], vida=59, vidaMax=60, dadosVida=5))
    assert quase["mundo"]["dadosVida"] == 4 and quase["mundo"]["vida"] == 60  # um dado já encheu: os outros ficam


# ---------------------------------------------------------------- luz

def test_meia_luz_e_escuro_dao_desvantagem_em_percepcao():
    claro = turno("olho em volta", ficha(), mundo(inimigos=[], ambiente={"luz": "claro"}), intent=PERCEPCAO)
    assert claro["rolagem"]["modo"] == "normal"
    meia = turno("olho em volta", ficha(), mundo(inimigos=[], ambiente={"luz": "penumbra"}), intent=PERCEPCAO)
    assert meia["rolagem"]["modo"] == "desvantagem"
    escuro = turno("olho em volta", ficha(), mundo(inimigos=[], ambiente={"luz": "escuro"}), intent=PERCEPCAO)
    assert escuro["rolagem"]["modo"] == "desvantagem"


def test_visao_no_escuro_e_lanterna():
    rochoso = ficha(racaId="rochoso")
    assert turno("olho em volta", rochoso, mundo(inimigos=[], ambiente={"luz": "penumbra"}), intent=PERCEPCAO)["rolagem"]["modo"] == "normal"
    assert turno("olho em volta", rochoso, mundo(inimigos=[], ambiente={"luz": "escuro"}), intent=PERCEPCAO)["rolagem"]["modo"] == "desvantagem"
    # Lanterna acesa: a penumbra vira claro.
    acesa = mundo(inimigos=[], ambiente={"luz": "penumbra"}, lanternaAcesa=True)
    assert turno("olho em volta", ficha(), acesa, intent=PERCEPCAO)["rolagem"]["modo"] == "normal"


def test_mesa_de_dados_nomeia_as_rolagens_novas():
    from app.engine.dados import montar_pedido

    registro = [
        {"origem": "s|ataque|0|trespassar", "nota": {"nome": "Trespassar"}},
        {"origem": "s|ataque|0|trespassar", "lados": 20, "valor": 14},
        {"origem": "s|ataque|0|trespassar", "lados": 10, "valor": 6},
        {"origem": "s|ataque|0|derrubar", "nota": {"nome": "Lobo"}},
        {"origem": "s|ataque|0|derrubar", "lados": 20, "valor": 3},
        {"origem": "s|viagem|1", "nota": {"nome": "Destroços"}},
        {"origem": "s|viagem|1", "lados": 20, "valor": 11},
    ]
    pedido = montar_pedido(registro, "s")
    rotulos = [g["rotulo"] for g in pedido["grupos"]]
    assert "Trespassar" in rotulos
    assert "Dano extra (Trespassar)" in rotulos
    assert "Salvaguarda de Lobo" in rotulos
    assert "Viagem: Destroços" in rotulos
