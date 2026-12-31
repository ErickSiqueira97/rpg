"""Cartão 163 (auditoria 141, defeito A3): o marco da missão só avança com o teste vencido.

Na jogada da auditoria, Intuição 10 contra CD 12 (falha) registrou "Ladrão identificado" no Livro-caixa, e duas
falhas de Intuição registraram o destinatário verdadeiro na Feira. Dois caminhos do motor gravavam o marco sem olhar
o dado: o grau "parcial" (falha por pouco) liberava a pista que fechava a identidade, e a insistência do narrador
contava turnos em que o teste tinha falhado. A travessia da galeria (Contrapeso) é o fail-forward desenhado nos dados
da missão e continua marcando na falha. Motor puro, sem rede e sem IA.
"""

import json

from app.catalog import ensure_level_one_marks
from app.contratos import FEIRA
from app.engine import npcs
from app.engine.resolve import parse_intent, resolve_action
from app.engine.sheet import blank_sheet
from app.missions import SAL
from app.story import Character, apply_engine_updates, initial_world, validate_narrator_patch
from tests.test_contratos_contrapeso import achar as achar_contrapeso
from tests.test_contratos_contrapeso import automato, falhou, feito, galeria
from tests.test_contratos_contrapeso import pedido as pedido_contrapeso

ATTRS = {"forca": 10, "agilidade": 16, "vigor": 12, "percepcao": 12, "intelecto": 14, "essencia": 10}


def heroi():
    return Character("c", "u", "Lia", "Porto", "sombra", "", dict(ATTRS), ensure_level_one_marks(blank_sheet("sombra", ATTRS)))


def livro_caixa():
    """Livro-caixa no armazém, com o lacre (peso 2 de 3) já achado: a próxima pista fecha a identidade."""
    world = initial_world(heroi(), SAL)
    world["local"] = "armazém alagado do cais"
    npcs.liberar_pista(world, "homem_capa", "lacre")
    assert world["progressoConclusao"]["ladraoIdentificado"] is False
    return world


def feira():
    world = initial_world(heroi(), FEIRA)
    world["local"] = "barracas da feira"
    return world


def ator(world):
    return npcs.atores(world)[0]


def intuicao(world, texto, *, natural, margem):
    """Um teste de Intuição resolvido pelo motor de NPCs, com o dado escolhido pelo teste."""
    folded = npcs._fold(texto)
    intent = {"tipo": "pericia", "pericia": "intuicao"}
    contexto = npcs.contexto_do_teste(world, intent, folded)
    roll = {"tipo": "teste", "pericia": "intuicao", "usado": natural, "margem": margem,
            "resultado": "sucesso" if margem >= 0 else "falha"}
    res = npcs.depois_da_acao(world, intent=intent, folded=folded, roll=roll, contexto=contexto,
                              tipo_acao="pericia", seed="c163")
    return contexto, res


# --------------------------------------------------------------- Livro-caixa: a reprodução da auditoria


def test_livro_caixa_intuicao_10_contra_cd_12_nao_identifica_o_ladrao():
    world = livro_caixa()
    contexto, res = intuicao(world, "observo o homem de capa encerada", natural=8, margem=-2)
    assert contexto["cd"] == 12 and res["grau"] == "parcial"  # 10 contra 12: falha por pouco
    assert world["progressoConclusao"]["ladraoIdentificado"] is False
    assert ator(world)["revelado"] is False
    assert not next(p for p in ator(world)["pistas"] if p["id"] == "olhares")["revelada"]
    assert not any(linha.startswith("🧩") for linha in res["linhas"])
    assert any("Falha por pouco" in nota for nota in res["narrador"])


def test_livro_caixa_intuicao_vencida_identifica_o_ladrao():
    world = livro_caixa()
    _contexto, res = intuicao(world, "observo o homem de capa encerada", natural=12, margem=0)
    assert world["progressoConclusao"]["ladraoIdentificado"] is True
    assert ator(world)["revelado"] is True
    assert any(linha.startswith("🧩") for linha in res["linhas"])


def test_livro_caixa_falha_comum_tambem_nao_identifica():
    world = livro_caixa()
    intuicao(world, "observo o homem de capa encerada", natural=5, margem=-7)
    assert world["progressoConclusao"]["ladraoIdentificado"] is False


def test_parcial_que_nao_fecha_a_identidade_continua_dando_a_pista():
    """O grau parcial segue entregando parte do objetivo, com complicação: só a pista que fecharia o marco espera."""
    world = initial_world(heroi(), SAL)
    world["local"] = "armazém alagado do cais"
    intuicao(world, "observo o homem de capa encerada", natural=8, margem=-2)
    assert next(p for p in ator(world)["pistas"] if p["id"] == "olhares")["revelada"] is True
    assert world["progressoConclusao"]["ladraoIdentificado"] is False


def test_livro_caixa_turno_inteiro_com_falha_por_pouco_nao_marca():
    """O mesmo pelo turno completo do motor (resolve_action), com o dado de verdade."""
    world = livro_caixa()
    intent = parse_intent(json.dumps({"intencao": "teste", "teste": {"tipo": "pericia", "pericia": "intuicao"}}))
    for n in range(600):
        res = resolve_action(character=heroi(), world=json.loads(json.dumps(world)), action="observo o homem de capa encerada",
                             intent=intent, seed=f"c163-{n}", mode="missao", profile="normal", abertura=False, now=0)
        if (res.get("rolagem") or {}).get("grau") == "parcial":
            break
    else:
        raise AssertionError("nenhuma semente deu falha por pouco")
    assert res["rolagem"]["resultado"] == "falha"
    assert res["mundo"]["progressoConclusao"]["ladraoIdentificado"] is False
    assert ator(res["mundo"])["revelado"] is False


# --------------------------------------------------------------- Feira: falhas repetidas e o narrador


def test_feira_falha_por_pouco_nao_desmascara_o_homem_de_luvas():
    world = feira()
    npcs.liberar_pista(world, "homem_luvas", "lacre")  # peso 2 de 3
    intuicao(world, "observo o homem de luvas cinza", natural=8, margem=-2)
    assert world["progressoConclusao"]["destinatarioCerto"] is False
    assert ator(world)["revelado"] is False


def test_feira_narrador_insistindo_em_dois_turnos_de_falha_nao_marca():
    world = feira()
    falha = {"testes": [], "inimigoCaiu": False, "falhou": True}
    for _ in range(2):
        _patch, updates = validate_narrator_patch(world, {"marcos": {"destinatarioCerto": True}},
                                                  "observo o homem de luvas cinza", progresso=falha)
        apply_engine_updates(world, updates)
        assert world["progressoConclusao"]["destinatarioCerto"] is False
    assert ator(world)["revelado"] is False


def test_feira_insistencia_sem_teste_falhado_continua_destravando():
    """A válvula contra a história em loop (story._insistencia_do_narrador) segue valendo quando o dado não negou."""
    world = feira()
    for esperado in (False, True):
        _patch, updates = validate_narrator_patch(world, {"marcos": {"destinatarioCerto": True}},
                                                  "pergunto aos dois o apelido do relógio",
                                                  progresso={"testes": [], "inimigoCaiu": False})
        apply_engine_updates(world, updates)
        assert world["progressoConclusao"]["destinatarioCerto"] is esperado


# --------------------------------------------------------------- caminho alternativo desenhado


def test_travessia_desenhada_continua_marcando_na_falha():
    """Contrapeso: atravessar a galeria percebido é o caminho de falha declarado na missão (travessia.percebida)."""
    res = achar_contrapeso(galeria(), "atravesso a galeria em silêncio, nas sombras", pedido_contrapeso("furtividade"),
                           falhou)
    assert res["rolagem"]["resultado"] == "falha"
    assert feito(res["mundo"], "galeriaAtravessada")
    assert automato(res["mundo"])["travessia"]["resultado"] == "percebida"
