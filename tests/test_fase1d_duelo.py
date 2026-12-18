"""Fase 1d+1e, Frente A (duelo): o lutador vem da ficha equipada, cada golpe tem a sua rolagem e o ranqueado pareia
por nível real, abrindo a janela com a espera (decisão 3, opção a)."""

from app.engine.duel import profile_from_character
from app.engine.dados import montar_pedido, resumo_mecanico
from app.pvp import LEVEL_WINDOWS, fighter_snapshot, level_window
from app.story import Character

ATTRS = {"forca": 16, "agilidade": 12, "vigor": 14, "percepcao": 10, "intelecto": 8, "essencia": 10}


def _heroi(nivel=5, vida=47, arma="espada_longa", escudo="broquel"):
    sheet = {"classeId": "espadachim", "racaId": "humano", "nivel": nivel, "vidaMax": vida}
    satchel = {"inventario": [], "equipados": {k: v for k, v in (("arma", arma), ("escudo", escudo)) if v}}
    return Character("c1", "u1", "Bruna", "Porto", "Errante", "", dict(ATTRS), sheet, satchel)


def test_treino_e_duelo_leem_pv_arma_e_armadura_da_ficha():
    perfil = profile_from_character(_heroi())
    assert perfil["vidaMax"] == 47 and perfil["vida"] == 47  # PV da ficha, não da fórmula da classe
    assert profile_from_character(_heroi(arma="adaga"))["dado"] == 4  # a adaga que ela usa, não a arma da classe
    assert profile_from_character(_heroi(arma="machado_grande", escudo=""))["dado"] == 12
    sem_escudo = profile_from_character(_heroi(escudo=""))
    assert perfil["ca"] > sem_escudo["ca"]  # o escudo equipado entra na CA
    snap = fighter_snapshot(_heroi(arma="adaga"), 5)
    assert snap["vidaMax"] == 47 and snap["dado"] == 4


def test_ataque_extra_aparece_como_segundo_ataque_com_a_propria_rolagem():
    golpes = [
        {"tipo": "ataque", "rotulo": "1º ataque", "dados": [14], "usado": 14, "mod": 6, "total": 20, "cd": 15,
         "resultado": "sucesso", "dano": 9, "critico": False},
        {"tipo": "ataque", "rotulo": "2º ataque", "dados": [3], "usado": 3, "mod": 6, "total": 9, "cd": 15,
         "resultado": "falha", "dano": 0, "critico": False},
    ]
    rolagem = {**golpes[-1], "dano": 9, "resultado": "sucesso", "rotulo": "2 ataques", "golpes": golpes}
    resumo = resumo_mecanico(rolagem)
    assert [(g["rotulo"], g["natural"], g["total"], g["resultado"], g.get("dano")) for g in resumo["golpes"]] == [
        ("1º ataque", 14, 20, "sucesso", 9), ("2º ataque", 3, 9, "falha", None)]
    registro = [{"origem": "s|ataque", "lados": 20, "valor": 14}, {"origem": "s|ataque", "lados": 12, "valor": 3},
                {"origem": "s|ataque|1", "lados": 20, "valor": 3}]
    pedido = montar_pedido(registro, "s", rolagem)
    assert [g["rotulo"] for g in pedido["grupos"]] == ["Seu 1º ataque", "Seu dano (1º ataque)", "Seu 2º ataque"]


def test_ranqueado_comeca_com_um_nivel_e_abre_com_a_espera():
    assert level_window(0) == 1
    assert level_window(59) == 1 and level_window(60) == 2
    assert level_window(600) >= 16  # depois de 10 min, a faixa inteira
    assert LEVEL_WINDOWS[0] == (0, 1)



_FICHA_AURA = {"classeId": "guerreiro", "nivel": 3, "viaId": "aura", "reserva": "marcial", "deck": ["aura_pele_ferro"]}


def test_tecnica_citada_pelo_nome_vence_salvaguarda_do_arbitro():
    """Pele de Ferro no duelo: o árbitro leu "salvaguarda" e a técnica não saiu. Citar pelo nome uma técnica do
    deck é pedir a técnica."""
    from app.engine.acao_fontes import _sanity_intent

    saida = _sanity_intent({"tipo": "salvaguarda", "intencao": "teste", "atributo": "vigor"}, "uso pele de ferro.", dict(_FICHA_AURA))
    assert saida["tipo"] == "tecnica"


def test_duelo_lista_as_tecnicas_do_deck_com_nome_e_custo():
    from app.pvp import _tecnicas_do_duelo

    (t,) = _tecnicas_do_duelo(dict(_FICHA_AURA))
    assert t == {"id": "aura_pele_ferro", "nome": "Pele de Ferro", "modo": "vigor", "contraAlvo": False, "custoPe": 1}


def test_mais_um_de_ataque_do_duelo_tem_origem_e_bate_com_o_motor():
    """O "+1 de ataque" do duelo: o perfil somava o atributo da classe (Caçador: Agilidade +2) e o golpe, pelo motor,
    o da arma (Força +3). Agora o perfil usa o mesmo atributo do motor e declara cada parcela no cartão."""
    attrs = {"forca": 16, "agilidade": 14, "vigor": 14, "percepcao": 12, "intelecto": 10, "essencia": 12}
    cacador = Character("c2", "u2", "Rizzo", "Porto", "Caçador", "", attrs,
                        {"classeId": "cacador", "racaId": "humano", "nivel": 1}, {"inventario": [], "equipados": {}})
    perfil = profile_from_character(cacador)
    assert perfil["ataque"] == 3 + 2  # Força +3 da arma, proficiência +2
    assert perfil["ataqueOrigem"] == "Força +3 · proficiência +2"
    snap = fighter_snapshot(cacador, 1)
    assert snap["ataque"] == 5 and snap["ataqueOrigem"] == perfil["ataqueOrigem"]
    from pathlib import Path

    tela = (Path(__file__).resolve().parent.parent / "static" / "duelo-tela.js").read_text(encoding="utf-8")
    assert "f.ataqueOrigem" in tela  # o cartão do placar mostra a origem
