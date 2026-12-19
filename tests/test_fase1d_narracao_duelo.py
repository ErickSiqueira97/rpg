"""Fase 1d, item 4 e adendo da Prova da Guilda: a narração do duelo passa pela conferência da missão, com o filtro
maior de termos da mesa, o golpe que errou é narrado como erro e falar na luta diz de quem foi a vez."""

from app.engine.acao_vida import format_locked
from app.engine.resolve import VEZ_SEM_ACAO
from app.memory import mecanica_na_prosa, validar
from app.pvp import conferir_narracao_do_duelo

ERROU = {"rolagem": {"tipo": "ataque", "resultado": "falha", "usado": 6, "total": 11, "cd": 15},
         "linhas": ["⚔️ Ataque: 6 + 5 = 11 vs CA 15 — errou"],
         "mundo": {"vida": 30, "inimigos": [{"id": "oponente", "nome": "Bruna", "vida": 24, "vidaMax": 24, "ativo": True}]}}
ANTES = {"vida": 30, "inimigos": [{"id": "oponente", "nome": "Bruna", "vida": 24, "vidaMax": 24, "ativo": True}]}


def test_filtro_pega_os_termos_da_mesa():
    for frase in ("O golpe é de perfurantes.", "A vida dela cai para /.", "Ela fica com 12/24.", "Com INT +0, você hesita.",
                  "A lâmina vence a CA 15.", "Ela perde 7 PV.", "Você rola o d20."):
        assert mecanica_na_prosa(frase, {}), frase
    assert not mecanica_na_prosa("Você atravessa a arena de areia sob os gritos da plateia.", {})


def test_golpe_que_errou_nao_e_narrado_como_impacto():
    assert mecanica_na_prosa("Sua espada é uma ameaça certeira ao peito de Bruna.", ERROU)
    assert not mecanica_na_prosa("Sua espada passa rente ao peito de Bruna, que gira para o lado.", ERROU)
    # Na missão também: a mesma conferência.
    assert validar("Sua espada acerta em cheio o peito de Bruna.", world=ERROU["mundo"], resolved=ERROU)


def test_duelo_cai_na_reserva_com_os_numeros_do_motor():
    texto = conferir_narracao_do_duelo("Sua espada crava no peito de Bruna, e a vida dela cai para /.", ERROU, ANTES,
                                       "Ataco a Bruna.")
    assert "erra" in texto and "crava" not in texto and "/" not in texto
    boa = "Sua espada corta o ar; Bruna recua um passo e sorri."
    assert conferir_narracao_do_duelo(boa, ERROU, ANTES, "Ataco a Bruna.") == boa


def test_pv_do_alvo_vao_nos_numeros_travados():
    assert '"alvos": [{"nome": "Bruna", "vida": 24, "vidaMax": 24}]' in format_locked(ERROU)


def test_falar_na_luta_diz_de_quem_foi_a_vez():
    """O Boneco "atacou duas vezes": falar gastava a vez em silêncio e o ataque dele vinha logo depois do anterior."""
    import json

    from app.catalog import ensure_level_one_marks
    from app.engine import prova
    from app.engine.resolve import parse_intent, resolve_action
    from app.engine.sheet import apply_sheet_traits, blank_sheet
    from app.missions import STARTER
    from app.story import Character, initial_world

    attrs = {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 12}
    heroi = Character("c", "u", "R", "P", "espadachim", "", attrs,
                      ensure_level_one_marks(apply_sheet_traits(blank_sheet("espadachim", attrs, level=5), attrs)),
                      {"inventario": [], "equipados": {}})
    mundo = prova.preparar(initial_world(heroi, STARTER), heroi.sheet)
    res = resolve_action(character=heroi, world=mundo, action="Ataco o boneco.", seed="a0", mode="missao",
                         intent=parse_intent(json.dumps({"intencao": "atacar", "teste": {"tipo": "ataque"}})),
                         profile="normal", abertura=False, now=0)
    res = resolve_action(character=heroi, world=res["mundo"], action="Grito para o boneco parar.", seed="a1",
                         intent=parse_intent(json.dumps({"intencao": "falar"})), mode="missao", profile="normal",
                         abertura=False, now=0)
    assert res["linhas"][0] == VEZ_SEM_ACAO
    assert sum("Boneco de Aferição ataca" in linha for linha in res["linhas"]) == 1  # um ataque só por vez
