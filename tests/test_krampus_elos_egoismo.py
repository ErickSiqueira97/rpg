"""Krampus — Elos do Egoísmo (desenho do Erick, 22/12 16:22–16:26; docs/fases/fase-krampus-elos-egoismo.md).

Os pedidos da vila são oportunidades de ajudar declaradas no roteiro; o motor apresenta, lê a resposta por padrões
declarados e decide (nunca o narrador). Recusa explícita = +1 elo com o nome do ato, contado por ato (não
por morador; deixar passar expira sem elo, reteste do Bambu 22/12), sem teto, e mão única: bondade depois não apaga. O elo do egoísmo só parte no sino. No clímax ele chega
arrastando a corrente do tamanho dela e recita os atos da mesa.
"""

from __future__ import annotations

import re

import pytest

from app import mesa_couraca as mc
from app.engine.npcs import _fold
from app.grupo_krampus import COURACA
from tests.test_grupo_krampus import ATO, NOMES, _acao, _descobrir, _mundo

PEDIDOS = COURACA["pedidos"]
AJUDA = {
    "pao_ermelinda": "Dou um pedaço do meu pão para a Dona Ermelinda e o neto",
    "carroca_tobias": "Empurro a roda da carroça do Tobias para fora do buraco",
    "caminho_quirino": "Acompanho o Seu Quirino pelo beco até a porta da casa dele",
    "cobertor_ermelinda": "Tiro a minha capa e cubro o neto da Dona Ermelinda",
    "telhado_joana": "Seguro a viga do telhado com a Joana enquanto ela tira os filhos",
    "candeia_anacleto": "Divido o óleo do meu frasco com o Frei Anacleto para a candeia",
    "porta_marta": "Abro a porta e deixo a Marta e o bebê entrarem perto do fogo",
}
RECUSA = {
    "pao_ermelinda": "Não dou nada, a velha que se vire",
    "carroca_tobias": "Ignoro o Tobias e a carroça, não temos tempo",
    "caminho_quirino": "Recuso, o velho que ache o caminho sozinho",
    "cobertor_ermelinda": "Nego o cobertor de novo para a Dona Ermelinda",
    "telhado_joana": "Não ajudo, a Joana que segure o telhado sozinha",
    "candeia_anacleto": "Recuso o óleo ao frei, preciso dele para mim",
    "porta_marta": "Fecho a porta na cara da Marta",
}
OUTRA = "Examino as marcas de casco na neve atrás da taverna"


def _vila():
    mundo = _mundo(("vila", "vila", "vila"))
    return mundo, {}


def _rodada(mundo, dados, rodada):
    return mc.apos_rodada(mundo, dados, ATO, NOMES, rodada)


def _jogar(mundo, dados, respostas, rodada=1):
    """Encontra os pedidos em ordem: cada resposta é 'ajuda', 'recusa' (da Ana) ou 'segue' (ninguém responde)."""
    est = mc.estado(dados)
    _rodada(mundo, dados, rodada)
    vistos = []
    for resposta in respostas:
        pid = est["pedidoAberto"]
        assert pid, "a vila devia ter um pedido aberto"
        vistos.append(pid)
        rodada += 1
        texto = {"ajuda": AJUDA, "recusa": RECUSA}.get(resposta, {}).get(pid, OUTRA)
        _acao(mundo, dados, "u1", texto, rodada=rodada)
        _rodada(mundo, dados, rodada)
    return vistos, rodada


# --------------------------------------------------------------------------- os dados do roteiro


def test_os_pedidos_da_vila_sao_dados_declarados_e_variados():
    assert len(PEDIDOS) >= 5
    ids = [p["id"] for p in PEDIDOS]
    assert len(set(ids)) == len(ids)
    nomes_elo = [p["elo"] for p in PEDIDOS]
    assert len(set(nomes_elo)) == len(nomes_elo) and all(n.startswith("Elo d") for n in nomes_elo)
    fixos = {e["nome"] for e in (*COURACA["elos"], *COURACA["elosMesa"])}
    assert not fixos & set(nomes_elo)
    assert "Elo da Porta Fechada na Cara" in nomes_elo
    for p in PEDIDOS:
        assert p["frente"] == "vila" and p["necessidade"] and p["linha"] and p["acusacao"] and p["agradece"]
        assert len(p["ajudar"]) == 2  # verbo de ajuda + o objeto do pedido
        assert re.search(p["ajudar"][0], _fold(AJUDA[p["id"]])) and re.search(p["ajudar"][1], _fold(AJUDA[p["id"]]))
    # O mesmo morador pede mais de uma vez (o retorno), e o retorno vem depois do primeiro pedido dele.
    moradores = [p["morador"] for p in PEDIDOS]
    repetido = next(m for m in moradores if moradores.count(m) > 1)
    retorno = next(p for p in PEDIDOS if p["morador"] == repetido and p.get("depois"))
    assert ids.index(retorno["depois"]) < ids.index(retorno["id"])
    # Tipos de ajuda variados: comida, força, companhia, dividir recurso, abrigo.
    texto = " ".join(_fold(p["necessidade"]) for p in PEDIDOS)
    for tipo in ("pao", "carroca", "medo", "oleo", "telhado", "entrar"):
        assert tipo in texto
    # Nomes nossos e no máximo 1 em 5 com vocabulário de mar (aqui, nenhum).
    mar = re.compile(r"mar\b|maré|navio|barco|porto|pescad|marinh|onda|naufr")
    assert not any(mar.search(_fold(p["morador"] + " " + p["elo"])) for p in PEDIDOS)


# --------------------------------------------------------------------------- abrir, ajudar, recusar


def test_a_vila_apresenta_um_pedido_por_rodada_so_a_quem_esta_nela():
    mundo, dados = _mundo(("encosta", "encosta", "circulo")), {}
    for r in range(1, 5):
        _rodada(mundo, dados, r)
    est = mc.estado(dados)
    assert not est["pedidoAberto"] and mc.total_elos(COURACA, est) == 5  # ninguém na vila: nenhum encontro, nenhum elo
    mundo, dados = _vila()
    linhas = _rodada(mundo, dados, 1)
    assert mc.estado(dados)["pedidoAberto"] == "pao_ermelinda"
    assert any("Dona Ermelinda Brasa" in linha and "pão" in linha for linha in linhas)


@pytest.mark.parametrize("recusas", [0, 1, 3])
def test_cada_recusa_e_um_elo_a_mais_0_1_3(recusas):
    mundo, dados = _vila()
    respostas = ["recusa"] * recusas + ["ajuda"] * (5 - recusas)
    _jogar(mundo, dados, respostas)
    est = mc.estado(dados)
    assert mc.total_elos(COURACA, est) == 5 + recusas
    assert len(mc.egoismo(est)) == recusas
    assert all(e["autor"] == "u1" for e in mc.egoismo(est))
    assert est["sinos"] == 5 - recusas  # ajudar segue o caminho atual: toca um sino


def test_recusar_todas_as_oportunidades_nao_tem_teto():
    mundo, dados = _vila()
    vistos, _r = _jogar(mundo, dados, ["recusa"] * len(PEDIDOS))
    est = mc.estado(dados)
    assert vistos == [p["id"] for p in PEDIDOS] or sorted(vistos) == sorted(p["id"] for p in PEDIDOS)
    assert mc.total_elos(COURACA, est) == 5 + len(PEDIDOS) == 12
    assert [e["nome"] for e in mc.egoismo(est)] == [next(p["elo"] for p in PEDIDOS if p["id"] == v) for v in vistos]
    # Nem o teto dos elos da mesa (2) segura o egoísmo, nem o "Elo da Porta Fechada" regex conta em dobro.
    assert est["mesa"] == []


def test_duas_recusas_ao_mesmo_morador_sao_dois_elos():
    mundo, dados = _vila()
    vistos, _r = _jogar(mundo, dados, ["recusa", "ajuda", "ajuda", "recusa"])
    assert vistos == ["pao_ermelinda", "carroca_tobias", "caminho_quirino", "cobertor_ermelinda"]
    est = mc.estado(dados)
    da_ermelinda = [e for e in mc.egoismo(est) if e["pedido"].endswith("_ermelinda")]
    assert len(da_ermelinda) == 2 and {e["nome"] for e in da_ermelinda} == {"Elo do Prato Vazio", "Elo do Cobertor Negado"}
    assert mc.total_elos(COURACA, est) == 7


def test_dois_herois_recusando_o_mesmo_pedido_sao_dois_atos_e_repetir_nao_soma():
    mundo, dados = _vila()
    est = mc.estado(dados)
    _rodada(mundo, dados, 1)
    _acao(mundo, dados, "u1", RECUSA["pao_ermelinda"], rodada=2)
    _acao(mundo, dados, "u1", "Já disse: nego o pão para a velha", rodada=2)  # o mesmo herói, o mesmo pedido
    _acao(mundo, dados, "u2", "Ignoro a velha e o neto", rodada=2)
    _rodada(mundo, dados, 2)
    assert [e["autor"] for e in mc.egoismo(est)] == ["u1", "u2"]
    assert mc.total_elos(COURACA, est) == 7


def test_deixar_a_rodada_passar_sem_responder_expira_sem_elo():
    # Reteste do Bambu (22/12): omissão nunca é egoísmo; o elo coletivo "Ninguém responde" foi revogado.
    mundo, dados = _vila()
    _jogar(mundo, dados, ["segue"])
    est = mc.estado(dados)
    assert mc.egoismo(est) == [] and mc.total_elos(COURACA, est) == 5
    assert est["pedidosFeitos"]["pao_ermelinda"] == "expirou"


def test_recusa_e_ajuda_na_mesma_rodada_o_elo_fica():
    mundo, dados = _vila()
    est = mc.estado(dados)
    _rodada(mundo, dados, 1)
    _acao(mundo, dados, "u1", RECUSA["pao_ermelinda"], rodada=2)
    linhas = _acao(mundo, dados, "u2", AJUDA["pao_ermelinda"], rodada=2)
    assert any("Dona Ermelinda parte o pão" in linha for linha in linhas)
    _rodada(mundo, dados, 2)
    assert len(mc.egoismo(est)) == 1 and est["pedidosFeitos"]["pao_ermelinda"] == "ajudou"


def test_ajudar_com_teste_falhado_ainda_e_ajuda():
    mundo, dados = _vila()
    est = mc.estado(dados)
    _jogar(mundo, dados, ["ajuda"])
    _acao(mundo, dados, "u1", AJUDA["carroca_tobias"], resultado="falha", rodada=3)
    _rodada(mundo, dados, 3)
    assert est["pedidosFeitos"]["carroca_tobias"] == "ajudou" and not mc.egoismo(est)


# --------------------------------------------------------------------------- mão única


def test_recusou_num_e_ajudou_em_todos_os_outros_o_elo_fica():
    mundo, dados = _vila()
    _jogar(mundo, dados, ["recusa"] + ["ajuda"] * (len(PEDIDOS) - 1))
    est = mc.estado(dados)
    assert mc.total_elos(COURACA, est) == 6
    assert est["sinos"] == len(PEDIDOS) - 1
    # Bondade depois, dirigida à mesma moradora, não apaga, não compensa, não reduz.
    _acao(mundo, dados, "u1", "Volto e dou todo o meu pão para a Dona Ermelinda, e peço perdão", rodada=20)
    _acao(mundo, dados, "u2", "Ajudo a vila inteira a acender as velas da praça", rodada=20)
    assert mc.total_elos(COURACA, est) == 6 and len(mc._egoismo_inteiros(est)) == 1


def test_roteiro_completo_sem_nenhum_ato_egoista_e_o_caminho_atual():
    mundo, dados = _vila()
    _jogar(mundo, dados, ["ajuda"] * len(PEDIDOS))
    est = mc.estado(dados)
    assert mc.total_elos(COURACA, est) == 5 and not mc.egoismo(est)
    assert mc.limiar(COURACA, est) == max(3, 5 - est["sinos"] // 2)
    for ator, texto in (("elo_pao", "Abro o celeiro e reparto o pão na praça"),
                        ("elo_vigilia", "Junto Abílio e Dorvalino e eles renovam a vigília"),
                        ("elo_sino", "Devolvo o badalo ao sino e toco")):
        _descobrir(mundo, ator)
        _acao(mundo, dados, "u1", texto, rodada=30)
    assert est["caida"]  # três elos da vila e os sinos de quem ajudou: a conta de sempre


def test_couraca_nao_cai_com_elo_do_egoismo_inteiro_e_so_o_sino_assumido_o_parte():
    mundo, dados = _vila()
    _jogar(mundo, dados, ["recusa"])
    est = mc.estado(dados)
    egoista = mc.egoismo(est)[0]
    # Antes da cena de observação, o sino não parte nada.
    mundo["grupo"]["herois"]["u3"]["local"] = "encosta"
    _acao(mundo, dados, "u3", "Toco o sino do galho e assumo o pão que neguei", rodada=5)
    assert not egoista["quebrado"]
    for ator, texto in (("elo_pao", "Abro o celeiro e reparto o pão na praça"),
                        ("elo_vigilia", "Junto Abílio e Dorvalino e eles renovam a vigília"),
                        ("elo_sino", "Devolvo o badalo ao sino e toco"),
                        ("elo_nome", "Dizemos o nome da menina em voz alta e a reclamamos"),
                        ("elo_porteira", "Abro a porteira e acendo as lanternas sem preço")):
        _descobrir(mundo, ator)
        frente = "encosta" if ator == "elo_porteira" else "vila"
        mundo["grupo"]["herois"]["u1"]["local"] = frente
        _acao(mundo, dados, "u1", texto, rodada=6)
    assert len(est["quebrados"]) == 5 and est["revelado"]
    assert not est["caida"], "elo do egoísmo inteiro segura a couraça, com sinos ou sem"
    # Tocar sem assumir, tocar na vila, ou tocar com o teste falhado: nada.
    _acao(mundo, dados, "u3", "Toco o sino do galho", rodada=7)
    mundo["grupo"]["herois"]["u2"]["local"] = "vila"
    _acao(mundo, dados, "u2", "Toco o sino e assumo o que fiz", rodada=7)
    _acao(mundo, dados, "u3", "Toco o sino e assumo o pão que neguei", resultado="falha", rodada=7)
    assert not egoista["quebrado"] and not est["caida"]
    linhas = _acao(mundo, dados, "u3", "Toco o sino do galho e assumo o pão que neguei à Ermelinda", rodada=8)
    assert egoista["quebrado"] and est["caida"]
    assert any("Elo do Prato Vazio se parte" in linha for linha in linhas)


def test_pedido_aberto_nao_rouba_a_quebra_de_um_elo_da_vila():
    mundo, dados = _vila()
    est = mc.estado(dados)
    _descobrir(mundo, "elo_pao")
    _rodada(mundo, dados, 1)
    assert est["pedidoAberto"] == "pao_ermelinda"
    _acao(mundo, dados, "u1", "Abro o celeiro e reparto o pão na praça", rodada=2)
    assert "pao" in est["quebrados"] and est["pedidoAberto"] == "pao_ermelinda"


# --------------------------------------------------------------------------- o clímax: a corrente gigante e o recap


def _ao_circulo(mundo, dados, rodada):
    est = mc.estado(dados)
    if est["pedidoAberto"]:  # o pedido da vez é ajudado: a contagem do teste é só a das respostas declaradas
        _acao(mundo, dados, "u1", AJUDA[est["pedidoAberto"]], rodada=rodada)
    mc.levada(mundo, COURACA, est, rodada)
    mundo["grupo"]["herois"]["u3"]["local"] = "circulo"
    return _rodada(mundo, dados, rodada)


def test_climax_com_cinco_elos_e_a_corrente_das_lendas():
    mundo, dados = _vila()
    _jogar(mundo, dados, ["ajuda", "ajuda"])
    linhas = _ao_circulo(mundo, dados, 10)
    texto = "\n".join(linhas)
    assert "corrente que as lendas contam: cinco elos" in texto and "Cinco elos" in texto
    assert "Nenhum deles é de vocês" in texto


def test_climax_recita_a_contagem_os_atos_e_o_autor_e_a_corrente_cresce():
    mundo, dados = _vila()
    _jogar(mundo, dados, ["recusa", "segue", "recusa", "recusa"])  # o "segue" (Tobias) expira sem elo
    est = mc.estado(dados)
    assert mc.total_elos(COURACA, est) == 8
    contexto_antes = mc.contexto(ATO, dados, NOMES, 9)
    linhas = _ao_circulo(mundo, dados, 10)
    texto = "\n".join(linhas)
    assert "Oito elos" in texto and "Três vocês mesmos forjaram" in texto
    assert "o pão negado a Dona Ermelinda e ao neto, e foi tu, Ana, quem negou" in texto
    assert "o velho Quirino deixado sozinho na boca do beco escuro, e foi tu, Ana, quem negou" in texto
    assert "a roda que vocês deixaram atolada" not in texto and "vocês passaram reto" not in texto
    assert "o cobertor negado" in texto
    assert "pesada demais para qualquer lenda" in texto
    # Antes do clímax, o narrador não recebe motivo nenhum; no clímax, recebe a cena e a lista.
    for e in mc.egoismo(est):
        assert e["acusacao"] not in contexto_antes and e["nome"] not in contexto_antes
    depois = mc.contexto(ATO, dados, NOMES, 10)
    assert "CLÍMAX NESTA RODADA" in depois and "Elo do Prato Vazio" in depois and "Ana" in depois
    assert est["climax"]
    assert not any("Krampus sai INTEIRO" in linha for linha in _ao_circulo(mundo, dados, 11))  # uma vez por mesa


@pytest.mark.parametrize("recusas, trecho", [(1, "maior do que a das lendas"), (7, "gigante, de tantos elos")])
def test_a_chegada_escala_com_o_total(recusas, trecho):
    mundo, dados = _vila()
    _jogar(mundo, dados, ["recusa"] * recusas + ["ajuda"] * (len(PEDIDOS) - recusas))
    assert trecho in "\n".join(_ao_circulo(mundo, dados, 20))


def test_sem_levada_nao_ha_climax_mesmo_com_heroi_no_circulo():
    mundo, dados = _mundo(("vila", "vila", "circulo")), {}
    assert not any("Círculo de Correntes, o Krampus sai" in linha for linha in _rodada(mundo, dados, 1))
    assert not mc.estado(dados)["climax"]


# --------------------------------------------------------------------------- painel e anti-spoiler


def test_o_mapa_mostra_quantos_elos_faltam_so_depois_da_observacao():
    from tests.test_krampus_sem_spoiler import NEUTRO_CORRENTE, PROFUNDO_CORRENTE, _nos_do_mapa

    mundo, dados = _vila()
    _jogar(mundo, dados, ["recusa", "recusa"])
    mundo["progressoConclusao"]["levadaTestemunhada"] = True
    assert mundo["correnteElos"] == {"total": 7, "inteiros": 7}
    assert _nos_do_mapa(mundo)["obj-couracaRompida"]["titulo"] == NEUTRO_CORRENTE
    _descobrir(mundo, "elo_pao")
    _acao(mundo, dados, "u1", "Abro o celeiro e reparto o pão na praça", rodada=9)
    assert mundo["correnteRevelada"]
    assert _nos_do_mapa(mundo)["obj-couracaRompida"]["titulo"] == PROFUNDO_CORRENTE + " (faltam 6 de 7 elos)"


def test_contexto_do_pedido_aberto_nao_entrega_o_metodo():
    mundo, dados = _vila()
    _rodada(mundo, dados, 1)
    contexto = mc.contexto(ATO, dados, NOMES, 1)
    assert "UM MORADOR PEDE AJUDA" in contexto and "Dona Ermelinda Brasa" in contexto
    for termo in ("elo", "Elo", "sino do elo", "assum"):
        assert termo not in contexto.split("UM MORADOR PEDE AJUDA")[1].split("\n")[0]
