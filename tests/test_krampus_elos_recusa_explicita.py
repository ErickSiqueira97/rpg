"""Krampus — Elos do Egoísmo só em recusa explícita (reteste do Bambu, 22/12 19:07–19:19).

docs/fases/fase-krampus-elos-recusa-explicita.md. Omissão nunca é egoísmo: ajudar outro morador, mobilizar os
colegas, agir em outra frente ou deixar a rodada passar não forja elo. Só a recusa declarada ao morador do pedido
aberto forja, em nome de quem recusou, com o motivo daquele pedido.
"""

from __future__ import annotations

from app import mesa_couraca as mc
from app.grupo_krampus import COURACA
from tests.test_grupo_krampus import ATO, NOMES, _acao, _mundo
from tests.test_krampus_elos_egoismo import AJUDA, RECUSA, _ao_circulo, _jogar, _rodada, _vila

PEDIDOS = {p["id"]: p for p in COURACA["pedidos"]}


def _abrir_ate(mundo, dados, pid, rodada=1):
    """Avança a vila ajudando cada pedido até ``pid`` estar aberto; devolve a rodada corrente."""
    est = mc.estado(dados)
    _rodada(mundo, dados, rodada)
    while est["pedidoAberto"] != pid:
        rodada += 1
        _acao(mundo, dados, "u3", AJUDA[est["pedidoAberto"]], rodada=rodada)
        _rodada(mundo, dados, rodada)
    return rodada


# --------------------------------------------------------------------------- os 4 casos do Bambu


def test_caso1_recusar_outro_morador_nao_forja_o_elo_do_pedido_aberto():
    """A 2ª recusa foi à Ermelinda e nasceu o 'Elo da Roda Atolada' do Tobias (pedido da rodada)."""
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "carroca_tobias") + 1
    linhas = _acao(mundo, dados, "u1", "Digo para a Dona Ermelinda que não posso ajudar agora, desculpa", rodada=r)
    _acao(mundo, dados, "u3", "Falo com o Tobias e olho a carroça atolada", rodada=r)
    _rodada(mundo, dados, r)
    assert not mc.egoismo(est)
    assert not any("Tobias Carreiro fica parado" in linha for linha in linhas)


def test_caso2_ajudar_outro_morador_nao_forja_o_elo_do_pedido_aberto():
    """Nina ajudou a Ermelinda na Rodada 4 e nasceu o 'Elo do Caminho Escuro' do Seu Quirino."""
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "caminho_quirino") + 1
    _acao(mundo, dados, "u1", "Ajudo a Dona Ermelinda a cobrir o neto com a minha capa", rodada=r)
    _rodada(mundo, dados, r)
    assert not mc.egoismo(est)
    assert est["pedidosFeitos"]["caminho_quirino"] == "expirou"


def test_caso3_mobilizar_os_colegas_nao_forja():
    """Gritar para Caio/Otto ajudarem a Joana contou como 'Ninguém responde' e forjou o 'Elo do Telhado Cedido'."""
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "telhado_joana") + 1
    linhas = _acao(mundo, dados, "u1", "Grito: Caio, Otto, venham ajudar a Joana com o telhado!", rodada=r)
    linhas += _rodada(mundo, dados, r)
    assert not mc.egoismo(est)
    assert not any("Ninguém responde" in linha for linha in linhas)


def test_caso4_ajudar_estando_em_outra_frente_nao_forja():
    """Ajudar o Frei Anacleto estando na Encosta contou como 'Ninguém responde' e forjou o 'Elo da Candeia Negada'."""
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "candeia_anacleto") + 1
    mundo["grupo"]["herois"]["u1"]["local"] = "encosta"
    _acao(mundo, dados, "u1", AJUDA["candeia_anacleto"], rodada=r)
    linhas = _rodada(mundo, dados, r)
    assert not mc.egoismo(est)
    assert not any("Ninguém responde" in linha for linha in linhas)


def test_recusa_explicita_forja_com_o_motivo_e_o_autor_certos():
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "carroca_tobias") + 1
    linhas = _acao(mundo, dados, "u2", "Não ajudo o Tobias, a carroça dele não é problema meu", rodada=r)
    assert any("Bia nega o pedido. Tobias Carreiro fica parado" in linha for linha in linhas)  # na hora, na crônica
    _rodada(mundo, dados, r)
    assert [(e["nome"], e["pedido"], e["autor"]) for e in mc.egoismo(est)] == [
        ("Elo da Roda Atolada", "carroca_tobias", "u2")]


def test_recusa_ao_aberto_nomeando_outro_na_mesma_frase_conta_so_a_oracao_da_recusa():
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "carroca_tobias") + 1
    _acao(mundo, dados, "u1", "Recuso a carroça do Tobias; vou ver como está a Dona Ermelinda", rodada=r)
    assert [(e["pedido"], e["autor"]) for e in mc.egoismo(est)] == [("carroca_tobias", "u1")]


# --------------------------------------------------------------------------- a rodada que passa


def test_rodada_sem_resposta_expira_sem_elo_e_o_morador_volta_uma_vez_depois():
    mundo, dados = _vila()
    est = mc.estado(dados)
    vistos, r = _jogar(mundo, dados, ["segue"] + ["ajuda"] * (len(PEDIDOS) - 1))
    assert not mc.egoismo(est) and mc.total_elos(COURACA, est) == 5
    assert est["pedidosFeitos"]["pao_ermelinda"] == "expirou"
    assert est["pedidoAberto"] == "pao_ermelinda"  # volta no fim da fila, sem punição
    r += 1
    _acao(mundo, dados, "u1", OUTRA_FRENTE, rodada=r)
    linhas = _rodada(mundo, dados, r)
    assert est["pedidosFeitos"]["pao_ermelinda"] == "esquecido" and not est["pedidoAberto"]
    assert not mc.egoismo(est) and not any("Ninguém responde" in linha for linha in linhas)


OUTRA_FRENTE = "Subo na torre e vigio a estrada da encosta"


def test_ninguem_na_vila_nada_acontece():
    mundo, dados = _mundo(("encosta", "encosta", "circulo")), {}
    for r in range(1, 6):
        _rodada(mundo, dados, r)
    assert not mc.egoismo(mc.estado(dados))


# --------------------------------------------------------------------------- o que já estava certo


def test_duas_recusas_ao_mesmo_morador_seguem_dois_elos_e_ajudar_depois_nao_remove():
    mundo, dados = _vila()
    _jogar(mundo, dados, ["recusa", "ajuda", "ajuda", "recusa"])
    est = mc.estado(dados)
    da_ermelinda = [e for e in mc.egoismo(est) if e["pedido"].endswith("_ermelinda")]
    assert len(da_ermelinda) == 2 and all(e["autor"] == "u1" for e in da_ermelinda)
    _acao(mundo, dados, "u1", "Volto e dou todo o meu pão para a Dona Ermelinda", rodada=20)
    assert len(mc._egoismo_inteiros(est)) == 2


def test_recap_lista_cada_elo_com_o_motivo_real_e_quem_recusou():
    mundo, dados = _vila()
    est = mc.estado(dados)
    r = _abrir_ate(mundo, dados, "carroca_tobias") + 1
    _acao(mundo, dados, "u2", RECUSA["carroca_tobias"], rodada=r)
    _rodada(mundo, dados, r)  # abre o do Quirino
    r += 1
    _acao(mundo, dados, "u1", "Ajudo a Dona Ermelinda com o neto", rodada=r)  # ajuda a outra: Quirino expira
    _rodada(mundo, dados, r)
    assert [e["pedido"] for e in mc.egoismo(est)] == ["carroca_tobias"]
    texto = "\n".join(_ao_circulo(mundo, dados, 20))
    assert "Um vocês mesmos forjaram" in texto
    assert "a roda que vocês deixaram atolada, com a filha de Tobias no frio, e foi tu, Bia, quem negou" in texto
    assert "Quirino" not in texto and "vocês passaram reto" not in texto
    assert "Ana" not in texto  # a anfitriã não leva o ato de outra
    contexto = mc.contexto(ATO, dados, NOMES, 20)
    assert "Elo da Roda Atolada (a roda que vocês deixaram atolada, com a filha de Tobias no frio, Bia)" in contexto
    assert "Caminho Escuro" not in contexto
