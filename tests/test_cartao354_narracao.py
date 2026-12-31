"""A memória do ato e a furtividade de cada jogador continuam na rodada seguinte."""
import sqlite3

from app.grupo_comum import _devolver, _sem_falas_inventadas, _sem_repeticao, _visao
from app.grupo_narracao import NarracaoDaMesa
from app.mesa_contexto import linha_do_heroi


def test_abertura_continua_depois_de_seis_rodadas_e_preserva_a_frase_nova():
    abertura = "A maré recua na enseada e deixa à mostra as tábuas partidas do casco do navio."
    banco = sqlite3.connect(":memory:")
    banco.row_factory = sqlite3.Row
    try:
        banco.execute("CREATE TABLE grupo_mensagens (id INTEGER PRIMARY KEY, grupo_id, role, round, content)")
        for i in range(10):
            banco.execute("INSERT INTO grupo_mensagens VALUES (?, 'g', 'narrador', ?, ?)", (i, i, abertura if i == 2 else str(i)))
        mesa = NarracaoDaMesa()
        mesa._rows = lambda sql, params: banco.execute(sql, params).fetchall()
        anteriores = mesa._narracoes_do_ato("g", 2)
        assert anteriores == [abertura, "4", "5", "6", "7", "8", "9"]
        assert _sem_repeticao(abertura + " A vela cai.", anteriores) == "A vela cai."
        assert mesa._narracoes_do_ato("g", 4) == anteriores[1:]
    finally:
        banco.close()


def test_fala_do_jogador_nao_passa_para_o_aliado_e_o_npc_pode_falar():
    acoes = [("Ana (na frente cais)", "Digo: Voltem!", ""), ("Bia", "Eu me escondo.", "")]
    texto = 'Ana diz: “Voltem!”\nBia grita: "Voltem!" A porta se fecha.\nO guarda diz: “Parem!”'
    assert _sem_falas_inventadas(texto, acoes) == 'Ana diz: “Voltem!”\nA porta se fecha.\nO guarda diz: “Parem!”'


def test_aliado_visivel_nao_tira_a_furtividade_do_primeiro():
    herois = {"a": {"vida": 10}, "b": {"vida": 12}}
    mesa = {"grupo": {"herois": herois}, "furtivo": {"escondido": True}}
    assert "furtivo" not in _visao(mesa, herois["b"])
    _devolver(mesa, "a", {"vida": 10, "furtivo": {"escondido": True}}, "")
    _devolver(mesa, "b", {"vida": 12, "furtivo": {"escondido": False}}, "")
    assert _visao(mesa, herois["a"])["furtivo"]["escondido"]
    assert "fora da vista" in linha_do_heroi("Ana", herois["a"])
    assert "fora da vista" not in linha_do_heroi("Bia", herois["b"])
    assert "furtivo" not in mesa
