"""Torre Infinita, PR 01: o catálogo do lote piloto carrega, valida contra os dados reais do jogo e é versionado.

A escada é a do lote piloto APROVADO pelo Erick (21/12/2026, 22:39). Os testes de reprovação montam catálogos
quebrados a partir do piloto (dataclasses.replace), sem tocar no catálogo publicado."""

from dataclasses import replace

import pytest

from app import bestiario, torre_catalogo as tc
from app.torre_catalogo import Andar, Catalogo, Marco

# A escada aprovada, andar a andar: (id do chefe, nome no jogo, PV, CA) — a tabela do lote piloto.
ESCADA_APROVADA = (
    ("srd_arminho_gigante", "Arminho Gigante", 6, 13),
    ("srd_lobo_cinzento", "Lobo", 7, 12),
    ("srd_pantera_da_mata", "Pantera", 8, 13),
    ("srd_urso_negro", "Urso Negro", 9, 11),
    ("caranguejo_rei", "Caranguejo-Rei do Corvo-Marinho", 12, 13),
    ("srd_escorpiao_gigante", "Escorpião Gigante", 15, 15),
    ("ladrao_minutos", "Ladrão de Minutos", 16, 13),
    ("lebre_borrao", "Lebre Borrão", 18, 12),
    ("vasco_ferrolho", "Vasco Ferrolho, o Contrabandista", 22, 12),
    ("juiz_mor", "Juiz-Mor Salústio Pena", 22, 13),
    ("carcereiro_ferro", "Carcereiro de Ferro", 24, 14),
    ("srd_elefante", "Elefante", 26, 12),
    ("sentinela_pedra_relento", "Sentinela de Pedra do Relento", 34, 14),
    ("duplo_barao", "Duplo do Barão Ponteiro", 36, 14),
    ("automato_lances", "Autômato dos Lances", 40, 15),
    ("srd_triceratops", "Tricerátops", 45, 14),
    ("ulisses_brasao", "Ulisses Brasão, o Colecionador", 48, 15),
    ("senhora_sono_fundo", "Senhora do Sono Fundo", 50, 15),
    ("mercador_desbotado", "Ossian Verniz, o Mercador Desbotado", 52, 17),
    ("guardiao_primeiro_sono", "Guardião do Primeiro Sono", 58, 16),
)


def _sem_impressao(cat: Catalogo) -> list[str]:
    """Os problemas além da impressão digital (um catálogo editado nos testes nunca bate com a publicada)."""
    return [p for p in tc.validar(cat) if "mudou depois de publicada" not in p]


def _troca_andar(cat: Catalogo, numero: int, **campos) -> Catalogo:
    andares = tuple(replace(a, **campos) if a.numero == numero else a for a in cat.andares)
    return replace(cat, andares=andares)


# ----- o piloto carrega e valida contra o jogo -----

def test_piloto_carrega_e_valida_contra_o_jogo():
    cat = tc.exigir_valido("piloto-1")
    assert cat is tc.PILOTO_1
    assert tc.validar(cat) == []
    # Cartão 336: a versão atual é a Torre infinita, com a mesma escada e os mesmos marcos.
    assert tc.exigir_valido() is tc.INFINITA_1 and tc.validar(tc.INFINITA_1) == []


def test_escada_e_a_do_lote_aprovado_com_os_numeros_reais():
    cat = tc.catalogo()
    assert cat.topo == 20
    for andar, (cid, nome, pv, ca) in zip(cat.andares, ESCADA_APROVADA, strict=True):
        ficha = tc.ficha_do_andar(andar.numero)
        assert andar.chefe == cid
        assert (ficha["nome"], ficha["pv"], ficha["ca"]) == (nome, pv, ca), andar.numero


def test_ficha_do_andar_traz_atributos_e_afinidades_do_bestiario():
    ficha = tc.ficha_do_andar(10, "piloto-1")
    real = bestiario.criatura_do_inimigo({"id": "juiz_mor"}).ficha()
    assert {k: ficha[k] for k in real} == real
    assert ficha["invocador"] is True and ficha["marco"]["runas"] == 50 and ficha["versao"] == "piloto-1"
    assert tc.ficha_do_andar(3, "piloto-1")["marco"] is None
    assert tc.ficha_do_andar(0, "piloto-1") is None and tc.ficha_do_andar(21, "piloto-1") is None


def test_marcos_e_runas_do_lote_piloto():
    cat = tc.catalogo()
    assert [(m.andar, m.runas) for m in cat.marcos] == [(5, 25), (10, 50), (15, 75), (20, 100)]
    assert "Vigia do 10º Andar" in cat.marco(10).extra
    assert "Troféu" in cat.marco(20).extra
    assert sum(m.runas for m in cat.marcos) == 250  # "chegar ao 20 uma vez por temporada = 250 Runas"


def test_invocadores_do_lote_conferem_com_o_roteiro():
    invocadores = {a.numero for a in tc.catalogo().andares if a.invocador}
    assert invocadores == {10, 14, 18, 19}  # Juiz-Mor, Duplo do Barão, Senhora do Sono Fundo, Ossian Verniz


def test_so_o_chefe_final_entra_sem_escolta_r16():
    """Cada andar é o inimigo final do roteiro, nunca um inimigo de frente (capanga ou escolta) da noite."""
    from app.grupo_historias import HISTORIAS

    de_frente = {e["id"] for h in HISTORIAS.values() for a in h.atos for e in a.inimigos_frente}
    assert not {a.chefe for a in tc.catalogo().andares} & de_frente


# ----- reprovações -----

def test_chefe_inexistente_reprova():
    cat = _troca_andar(tc.PILOTO_1, 7, chefe="ladrao_que_nao_existe")
    problemas = _sem_impressao(cat)
    assert any("andar 7" in p and "não existe no bestiário" in p for p in problemas)
    assert any("andar 7" in p and "chefe final" in p for p in problemas)


def test_roteiro_inexistente_reprova():
    for numero, campos in ((9, {"roteiro": "travessia-que-nao-existe"}), (1, {"roteiro": "bicho_nenhum"}),
                           (5, {"noite": 9}), (11, {"roteiro": "grupo-nenhum"})):
        problemas = _sem_impressao(_troca_andar(tc.PILOTO_1, numero, **campos))
        assert any(f"andar {numero} " in p and "não existe na fonte" in p for p in problemas), numero


def test_chefe_que_existe_mas_nao_e_o_do_roteiro_reprova():
    """O id existe no bestiário, mas o roteiro citado monta outro chefe."""
    cat = _troca_andar(tc.PILOTO_1, 11, noite=2)  # a noite 2 do Resgate da Ré é a do Juiz-Mor
    assert any("andar 11" in p and "'juiz_mor'" in p for p in _sem_impressao(cat))


def test_chefe_duplicado_reprova():
    cat = _troca_andar(tc.PILOTO_1, 4, chefe="srd_pantera_da_mata", roteiro="pantera_da_mata")
    assert any("chefe repetido: srd_pantera_da_mata nos andares 3 e 4" in p for p in _sem_impressao(cat))


def test_chefe_duplicado_por_outro_id_do_mesmo_bicho_reprova():
    """As espécies da rotina têm um id por rank; dois ids do mesmo bicho são o mesmo chefe."""
    base = tc.PILOTO_1
    a1 = Andar(1, "rotina_praga_aquarela_e", "missao", "rotina-praga-aquarela-e")
    a2 = Andar(2, "rotina_praga_aquarela_d", "missao", "rotina-praga-aquarela-d")
    cat = replace(base, andares=(a1, a2), marcos=())
    assert any("chefe repetido" in p for p in _sem_impressao(cat))


def test_ordem_quebrada_reprova():
    andares = list(tc.PILOTO_1.andares)
    andares[2], andares[3] = andares[3], andares[2]  # numeração 1, 2, 4, 3
    assert any("fora de ordem" in p for p in _sem_impressao(replace(tc.PILOTO_1, andares=tuple(andares))))
    sem_o_8 = tuple(a for a in tc.PILOTO_1.andares if a.numero != 8)
    assert any("buraco" in p for p in _sem_impressao(replace(tc.PILOTO_1, andares=sem_o_8)))


def test_escada_que_desce_de_dificuldade_reprova():
    """Andares renumerados certinho, mas o Tricerátops (45 PV) antes do Lobo (7 PV)."""
    a = list(tc.PILOTO_1.andares)
    a[1], a[15] = a[15], a[1]
    renumerados = tuple(replace(x, numero=i) for i, x in enumerate(a, 1))
    problemas = _sem_impressao(replace(tc.PILOTO_1, andares=renumerados))
    assert any("a vida cai do andar 2 (45)" in p for p in problemas)


def test_invocador_divergente_do_roteiro_reprova():
    assert any("andar 10" in p and "invocador" in p for p in _sem_impressao(_troca_andar(tc.PILOTO_1, 10, invocador=False)))
    assert any("andar 6" in p and "invocador" in p for p in _sem_impressao(_troca_andar(tc.PILOTO_1, 6, invocador=True)))


def test_marcos_incoerentes_reprovam():
    base = tc.PILOTO_1
    casos = {
        "falta o marco do 15": (Marco(5, 25), Marco(10, 50), Marco(20, 100)),
        "marco fora do intervalo": (Marco(5, 25), Marco(10, 50), Marco(15, 75), Marco(19, 100)),
        "marco além do topo": (*base.marcos, Marco(25, 150)),
        "Runas que não crescem": (Marco(5, 25), Marco(10, 50), Marco(15, 50), Marco(20, 100)),
    }
    for caso, marcos in casos.items():
        assert any("marco" in p.lower() for p in _sem_impressao(replace(base, marcos=marcos))), caso
    # Guardião de marco é chefe de campanha ou invocador: o Elefante (SRD) no andar 5 reprova.
    a = list(base.andares)
    a[4], a[11] = replace(a[11], numero=5), replace(a[4], numero=12)
    assert any("guardião de marco" in p for p in tc.validar(replace(base, andares=tuple(a))))


def test_fonte_desconhecida_reprova():
    assert any("fonte desconhecida" in p for p in _sem_impressao(_troca_andar(tc.PILOTO_1, 1, fonte="saga")))


def test_exigir_valido_levanta_com_os_problemas(monkeypatch):
    quebrado = _troca_andar(tc.PILOTO_1, 7, chefe="nenhum")
    monkeypatch.setitem(tc._CATALOGOS, "piloto-1", quebrado)
    with pytest.raises(tc.CatalogoInvalido, match="andar 7"):
        tc.exigir_valido("piloto-1")


# ----- versionamento (R14) -----

def test_versao_exposta():
    r = tc.resumo("piloto-1")
    assert r == {"versao": "piloto-1", "impressao": tc.PILOTO_1.impressao(), "atual": False, "andares": 20,
                 "infinita": False, "intervaloMarco": 5, "marcos": [{"andar": 5, "runas": 25, "extra": ""},
                                                 {"andar": 10, "runas": 50, "extra": "Título «Vigia do 10º Andar»"},
                                                 {"andar": 15, "runas": 75, "extra": ""},
                                                 {"andar": 20, "runas": 100, "extra": "Troféu de andar para a casa"}]}
    # Cartão 336: a atual é a Torre infinita; o piloto-1 segue publicado para as subidas que começaram nele.
    assert tc.VERSAO_ATUAL == "infinita-1" and {"piloto-1", "infinita-1"} <= set(tc.versoes())
    infinita = tc.resumo()
    assert (infinita["versao"], infinita["atual"], infinita["infinita"]) == ("infinita-1", True, True)
    assert infinita["marcos"] == r["marcos"] and infinita["andares"] == 20


def test_toda_versao_registrada_esta_publicada_e_valida():
    assert set(tc.versoes()) == set(tc.PUBLICADAS)
    for versao in tc.versoes():
        assert tc.validar(tc.catalogo(versao)) == [], versao


def test_versao_publicada_e_imutavel():
    """Editar o piloto-1 sem publicar uma versão nova reprova: a subida ativa nunca vê a escada mudar por baixo."""
    editado = _troca_andar(tc.PILOTO_1, 20, chefe="srd_elefante", fonte="cacada", roteiro="elefante")
    assert editado.impressao() != tc.PILOTO_1.impressao()
    assert any("mudou depois de publicada" in p for p in tc.validar(editado))
    assert any("mudou depois de publicada" in p for p in tc.validar(replace(tc.PILOTO_1, marcos=tc.PILOTO_1.marcos[:3])))


def test_versao_nova_nao_muda_a_da_subida_ativa(monkeypatch):
    """Uma versão nova vira a atual; quem começou no piloto-1 continua lendo o piloto-1, intacto."""
    novo = replace(tc.PILOTO_1, versao="piloto-2", marcos=tc.PILOTO_1.marcos[:-1] + (Marco(20, 120),))
    monkeypatch.setitem(tc._CATALOGOS, "piloto-2", novo)
    monkeypatch.setitem(tc.PUBLICADAS, "piloto-2", novo.impressao())
    monkeypatch.setattr(tc, "VERSAO_ATUAL", "piloto-2")
    assert tc.catalogo().versao == "piloto-2" and tc.catalogo().marco(20).runas == 120
    assert tc.catalogo("piloto-1").marco(20).runas == 100
    assert tc.resumo("piloto-1")["atual"] is False
    assert tc.validar(tc.catalogo("piloto-1")) == [] and tc.validar(novo) == []


def test_versao_desconhecida_e_erro_nunca_cai_na_atual():
    with pytest.raises(KeyError):
        tc.catalogo("piloto-9")
    sem_versao = replace(tc.PILOTO_1, versao="")
    assert "catálogo sem versão" in tc.validar(sem_versao)
    assert any("não está em PUBLICADAS" in p for p in tc.validar(replace(tc.PILOTO_1, versao="rascunho")))
